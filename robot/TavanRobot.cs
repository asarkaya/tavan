// TavanRobot: Matriks IQ AlgoTrader icin SANAL emirli canli tavan robotu. EMIR GONDERMEZ.
// Surum: asagidaki Surum sabiti; surum gecmisi robot/tartisma/DEGISIKLIK_GUNLUGU.md.
// Kurallar: robot/KURALLAR.md (asarkaya/tavan). Kod icinde emir gonderen hicbir cagri yoktur.
//
// Her islem gunu:
//  - C:\TavanData\robot\hazirlik_<tarih>.csv ve model_degme/model_yak1_<tarih>.csv dosyalarini okur
//    (bulut her aksam koyar: 41 ozellik + iki LightGBM modelinin dugum tablosu).
//  - 09:55-10:00 acilis seansi fiyatlarini toplar, 10:00'da eksik 5 ozelligi (acilis, acilis_mesafe,
//    tavanda acanlarin orani, XU100/XUTUM acilisi) doldurup puan_degme ve puan_yak1'i kendisi hesaplar.
//  - Adaylar: acilis > %2, tavanda acmamis, kuyruk icin puan_degme >= 0,75, erken icin puan_yak1 >= 0,60.
//  - Erken giris: tavana <= %1, son 30 sn'de >= %0,3 yukselis, tavana kadar satis duvari <= 5 milyon TL ve
//    (uyum kurali) duvar >= 2 x emir tutari. Sanal emir satis kademelerini supurur, kalani kuyruga girer.
//  - Kuyruk girisi: ilk kilitte (satis tarafi bos, en iyi alis tavanda) tavandan kuyrugun sonuna.
//    Derinlik kopyasi alinamaz ya da tutarsizsa (v1.3) o tur "defter okunamadi" sayilir; kilit/dolum karari verilmez.
//  - Kuyruk dolumu: kilitliyken gecen islem adedi once ondeki lotu eritir; iptaller orantili; kilit
//    bozulursa kalan emir dolmus sayilir (aksam simulatoruyle ayni mantik).
//  - Cikis: 18:00'de kilitli degilse kapanis seansinda; kilitliyse geceye kalir. D+1 tavanda acarsa tut
//    (D+1 tavanda kapanirsa D+2 acilista, kapanmazsa D+1 kapanista sat); acmazsa likitte 10:30'da, az likitte
//    acilista sat.
//  - Risk: pozisyon 50.000 TL, gunde en fazla 8 yeni, ayni anda en fazla 12 acik (bekleyen emirler dahil).
//  - Erken giris acilisin ilk 30 sn'sinde yapilmaz (ErkenAcilisSaniye = 30, v1.19; Ali'nin karari).
//  - Golge parametreler (v1.3+, varsayilan eski davranis; acmak Ali'nin karari): OnayTur, RiskModu
//    (FelaketStopYuzde, GunlukZararLimitTL, ToplamMaruziyetMaksTL, GeceMaruziyetMaksTL), KapanisTavanKontrol,
//    AyniHisseAcikkenGiris; oturum 02 (v1.21-v1.29): ErimeCikisModu, IptalModu, GirisFreniModu, MinKilitSn,
//    KuyrukAcilisSaniye; v1.31: KuyrukErkenAltModu; v1.32: UyumEmirAniModu (hepsi 0 = kapali). Tetiklenselerdi ne olacagi olaylar.txt'de "GOLGE ..." satirlariyla yazilir.
//  - Saglamlik (v1.24-v1.27): veri akisi nabzi, tek ornek kilidi (robot\calisiyor.lock; ikinci ornek pasif), parametre
//    satiri ve aralik kontrolu, pozisyon dosyasinda satir duzeyi okuma + robot\son_durum.txt sureklilik kontrolu.
//  - C:\TavanData\robot\DUR dosyasi varsa yeni sanal giris yok; robot\yarim_gunler.txt yarim gun seans bitisini verir.
//  - Oturum 02 (v1.20+): acik pozisyonlu hissede kuyruk izi ("IZ ..." satirlari: %50 erime, kuyruk bitti, kilit yeniden);
//    golge kurallarin tetik/sonuc satirlari <tarih>\golge.csv'de (id ile pozisyonlar.csv'ye baglanir; robot\golge_degerlendir.py).
// Cikti: C:\TavanData\robot\<tarih>\olaylar.txt, sanal_emirler.csv, puanlar.csv, giris_defter.csv (v1.5), golge.csv (v1.20) ve
// robot\pozisyonlar.csv, robot\kuyruk_durumu.csv (v1.4).
// Kurulum: IQ Algo'da "TavanRobot" adli yeni strateji acin, editorun TAMAMINI bu dosyayla degistirin,
// derleyin; Symbol = THYAO, diger alanlar varsayilan. TavanKayit ile birlikte calisir.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using Matriks.Data.Symbol;
using Matriks.Engines;
using Matriks.Indicators;
using Matriks.Symbols;
using Matriks.AlgoTrader;
using Matriks.Trader.Core;
using Matriks.Trader.Core.Fields;
using Matriks.Trader.Core.TraderModels;
using Matriks.Lean.Algotrader.AlgoBase;
using Matriks.Lean.Algotrader.Models;
using Matriks.Lean.Algotrader.Trading;
using Matriks.Data.Tick;
using Matriks.Enumeration;

namespace Matriks.Lean.Algotrader
{
    public class TavanRobot : MatriksAlgo
    {
        [Parameter("C:\\TavanData")]
        public string KlasorYolu;

        // Pozisyon basi tutar (TL). Lot = tutar / tavan (asagi yuvarlanir).
        [Parameter(50000)]
        public int PozisyonTL;

        [Parameter(8)]
        public int GunlukMaks;

        [Parameter(12)]
        public int AcikMaks;

        // Puan esikleri yuzde olarak: 75 = 0,75
        [Parameter(75)]
        public int PuanKuyrukYuzde;

        [Parameter(60)]
        public int PuanErkenYuzde;

        // Gun ici acilis / baz - 1 en az (binde): 20 = %2
        [Parameter(20)]
        public int MinAcilisBinde;

        // Erken giris: tavana en fazla (binde) uzaklik, son N sn'de en az (binde) yukselis
        [Parameter(10)]
        public int ErkenUzaklikBinde;

        [Parameter(3)]
        public int ErkenHizBinde;

        [Parameter(30)]
        public int ErkenSaniye;

        // v1.5: erken sinyalde "onceki fiyat" en erken 10:00:00 + bu kadar saniyede alinmis olmali. 0 = v1.4 davranisi
        // (ilk 30 sn'de onceki fiyat acilis seansi fiyati olabilir; simulator bu bolgeyi goremez).
        // v1.19: Ali hakem onerisini kabul etti (2026-12-10), varsayilan 30: erken sinyal en erken 10:01:00'de.
        [Parameter(30)]
        public int ErkenAcilisSaniye;

        // Tavana kadar satis duvari en fazla (bin TL): 5000 = 5 milyon TL
        [Parameter(5000)]
        public int DuvarMaksBinTL;

        // Uyum kurali: duvar en az emir tutarinin bu kati olmali (emrimiz tavani tek basina kilitlemesin). 0 = kapali
        // (KURALLAR 2 ve 4'te tanimli, v1.13; kagit robot ve aksam simulatorunde yok)
        [Parameter(2)]
        public int DuvarMinKat;

        // D+1 satisi: 20 gunluk ort. hacim bu degerin (milyon TL) ustundeyse 10:30'da, altindaysa acilista
        [Parameter(30)]
        public int LikiditeMilyonTL;

        // v1.3: kilit (kuyruk girisi) ve kilit bozulmasi (kalan emrin dolmus sayilmasi) icin gereken ardisik tutarli
        // derinlik goruntusu sayisi. 1 = v1.2 davranisi (tek goruntu yeter). 2 olursa tek turluk okuma hatasi karar uretmez.
        // 1 iken "GOLGE OnayTur" satirlari 2 olsaydi neyin degisecegini olaylar.txt'ye yazar. (Ali'nin karari)
        [Parameter(1)]
        public int OnayTur;

        // v1.7 risk katmani (KURALLAR 4, kanit degil tercih). RiskModu 0 = golge: sinirlar yalniz "GOLGE ..." satiri yazar,
        // sonuc degismez (varsayilan). 1 = uygula: felaket stopu sanal satar, gunluk zarar / toplam maruziyet yeni girisi durdurur.
        // Gece maruziyeti her iki modda yalniz kaydedilir. 0 olan sinir kapali. (Ali'nin karari)
        [Parameter(0)]
        public int RiskModu;

        // Ortalama maliyetin bu yuzde altina inen pozisyon (seans icinde)
        [Parameter(7)]
        public int FelaketStopYuzde;

        // Bugun kapanan + acik pozisyonlarin maliyete gore toplam zarari bu TL'yi gecince yeni giris yok
        [Parameter(6000)]
        public int GunlukZararLimitTL;

        // Acik pozisyonlar + bekleyen emirler + yeni emir toplami (TL)
        [Parameter(300000)]
        public int ToplamMaruziyetMaksTL;

        // 18:00'de geceye kalan pozisyon tutari (TL), yalniz kayit
        [Parameter(300000)]
        public int GeceMaruziyetMaksTL;

        // v1.8: 18:08:30'da geceye kalan pozisyonun kapanis fiyati tavanin altindaysa 1 = kapanis fiyatindan sanal sat
        // (18:08-18:10 kapanis fiyatindan islem; karsi taraf garanti degil), 0 = yalniz "GOLGE KapanisTavan" kaydi. (Ali'nin karari)
        [Parameter(0)]
        public int KapanisTavanKontrol;

        // v1.9: onceki gunlerden elde pozisyon varken ayni hisseye yeni giris. 1 = izin (v1.8 davranisi), 0 = girilmez.
        // 1 iken "GOLGE AyniHisse" satiri yazilir. (Ali'nin karari; KURALLAR 2'de acik kural yok)
        [Parameter(1)]
        public int AyniHisseAcikkenGiris;

        // v1.21 (K2.2, oturum 02): erime/baski cikisi. 0 = yalniz golge ("GOLGE ErimeCikis" + golge.csv), 1 = sanal satis (tavandan;
        // yalniz yetisir ve kuyruk >= 2 x dolan iken). Acma olcutu kararlar.md bolum 4. (Ali'nin karari)
        [Parameter(0)]
        public int ErimeCikisModu;

        // Baski esigi (yuzde): son 30 sn satis / tavandaki kuyruk >= 0,30 (pencere en az 10 sn). 0 = bu tetik kapali. K2.3 de kullanir.
        [Parameter(30)]
        public int ErimeBaskiYuzde;

        // Kilit ici zirveden erime esigi (yuzde; zirve >= 2 x dolan). 0 = kapali. Hakem: mod 1 acilirsa 0 yapilsin (simulatorde zararli).
        [Parameter(30)]
        public int ErimeYuzde;

        // v1.22 (K2.3, oturum 02): kalan kuyruk emri iptali. 0 = yalniz golge ("GOLGE KuyrukIptal" + golge.csv), 1 = sanal iptal
        // (yalniz yetisir iken). Baski tetigi ErimeBaskiYuzde'yi kullanir. (Ali'nin karari)
        [Parameter(0)]
        public int IptalModu;

        // Butun tavan kuyrugunun tahmini bitisi (kuyruk / son 5 sn azalma hizi) bu kadar saniyenin altina inerse tetik. 0 = kapali.
        [Parameter(10)]
        public int IptalBitisSn;

        // v1.28 (K2.9, oturum 02): yalniz yeni giris freni (cikis yaptirmaz; RiskModu'ndan bagimsiz). 0 = golge ("GOLGE GirisFreni"
        // + golge.csv, id ile), 1 = uygula. Nedenler: gunluk zarar (GunlukZararLimitTL), toplam maruziyet (ToplamMaruziyetMaksTL),
        // XU100'un onceki kapanisa gore dususu (EndeksFrenBinde). Hakem: Faz 2'ye gecerken 1 yapilmasi onerilir. (Ali'nin karari)
        [Parameter(0)]
        public int GirisFreniModu;

        // XU100 onceki kapanisa gore en az bu kadar (binde) dusmusse fren: 25 = -%2,5. 0 = endeks freni kapali.
        [Parameter(25)]
        public int EndeksFrenBinde;

        // v1.29 (K2.10, oturum 02): kuyruk girisi icin kilit bu kadar saniye kesintisiz surmeli. 0 = bugunku davranis (golge
        // referansi 60 sn: "GOLGE MinKilit" + golge.csv MIN_KILIT). OnayTur karariyla birlikte verilmeli. (Ali'nin karari)
        [Parameter(0)]
        public int MinKilitSn;

        // 10:00:00 + N sn'den once kuyruk sinyali yok. 0 = bugunku davranis (golge referansi 30 sn: KUYRUK_ACILIS).
        [Parameter(0)]
        public int KuyrukAcilisSaniye;

        // v1.31 (13 Ara, Ali): yalniz erken aday olan (puan_degme kuyruk esiginin altinda, puan_yak1 >= erken esigi) hisse
        // puan_degme >= KuyrukErkenAltYuzde ise ve erken sinyal olusmadan kilitlenirse kuyruga girilsin mi? 0 = hayir (bugunku
        // davranis), yalniz "GOLGE KuyrukErkenAlt" + golge.csv KUYRUK_ALT yazilir. 1 = kuyruk adayi sayilir. (Ali'nin karari)
        [Parameter(0)]
        public int KuyrukErkenAltModu;

        [Parameter(70)]
        public int KuyrukErkenAltYuzde;

        // v1.32 (25 Ara): erken giriste emir aninda (sinyalden bir tur sonra) uyum/uzaklik yeniden kontrolu. 0 = yalniz golge
        // ("GOLGE UyumEmirAni" + golge.csv UYUM_EMIR_ANI, v1.27 davranisi), 1 = fiyat tavandan ErkenUzaklikBinde'den fazla uzaklasmissa,
        // duvar DuvarMinKat x emrin altina erimisse ya da emrimiz duvarin tamamini alacaksa girilmez (gercek emirde zaten gonderilemezdi);
        // sonraki sinyaller beklenir. 14-24 Ara: 4 tetik, 4'u de zararli (IZFAS, POLHO, SDTTR, LYDHO). (Ali'nin karari)
        [Parameter(0)]
        public int UyumEmirAniModu;

        // v1.32: Faz 2 yer tutucusu. Bu surumde gercek emir kodu YOK; 0 disindaki deger parametre hatasidir (yeni giris durur).
        // Gercek emir yalniz Ali'nin acik onayiyla, ayri bir surumde eklenecek.
        [Parameter(0)]
        public int GercekEmirModu;

        [SymbolParameter("THYAO")]
        public string Symbol;

        [Parameter(SymbolPeriod.Day)]
        public SymbolPeriod SymbolPeriod;

        private const string Surum = "TavanRobot v1.32";

        // v1.20 (K2.1): kalan emri iptal etme / tavandan satma yarisi icin kaba gecikme varsayimi (tur + veri + Matriks -> kurum
        // -> borsa). Tum tavan kuyrugunun tahmini bitisi bundan kisaysa golge satirinda yetisir = 0. Faz 2 paralel denemesinde olculecek.
        private const double YetismeMs = 1500;

        // v1.29 (K2.10): MinKilitSn / KuyrukAcilisSaniye kapaliyken golge referanslari
        private const int GolgeMinKilitSn = 60, GolgeKuyrukAcilisSn = 30;

        private const string TumListe =
            "A1CAP A1YEN AAGYO ACSEL ADEL ADESE ADGYO AEFES AFYON AGESA AGHOL AGROT AGYO AHGAZ AHSGY AKBNK AKCNS " +
            "AKENR AKFGY AKFIS AKFYE AKGRT AKHAN AKMGY AKSA AKSEN AKSGY AKSUE AKYHO ALARK ALBRK ALBTN ALCAR " +
            "ALCTL ALFAS ALGYO ALKA ALKIM ALKLC ALTNY ALVES ANELE ANGEN ANHYT ANSGR ARASE ARCLK ARDYZ ARENA " +
            "ARFYE ARMGD ARSAN ARTMS ARZUM ASELS ASGYO ASTOR ASUZU ATAGY ATAKP ATATP ATATR ATEKS ATLAS ATSYH " +
            "AVGYO AVHOL AVOD AVPGY AVTUR AYCES AYDEM AYEN AYES AYGAZ AZTEK BAGFS BAHKM BAKAB BALAT BALSU BANVT " +
            "BARMA BASCM BASGZ BAYRK BEGYO BERA BESLR BESTE BETAE BEYAZ BFREN BIENY BIGCH BIGEN BIGTK BIMAS " +
            "BINBN BINHO BIOEN BIZIM BJKAS BKRGY BLCYT BLUME BMSCH BMSTL BNTAS BOBET BORLS BORSK BOSSA BRISA " +
            "BRKO BRKSN BRKVY BRLSM BRMEN BRSAN BRYAT BSOKE BTCIM BUCIM BULGS BURCE BURVA BVSAN BYDNR CANTE CASA " +
            "CATES CCOLA CELHA CEMAS CEMTS CEMZY CEOEM CGCAM CIMSA CITAS CLEBI CMBTN CMENT CONSE COSMO CRDFA " +
            "CRFSA CUSAN CVKMD CWENE DAGI DAPGM DARDL DCTTR DENGE DERHL DERIM DESA DESPC DEVA DGATE DGGYO DGNMO " +
            "DIRIT DITAS DMRGD DMSAS DNISI DOAS DOCO DOFER DOFRB DOGUB DOHOL DOKTA DSTKF DUNYH DURDO DURKN DYOBY " +
            "DZGYO EBEBK ECILC ECOGR ECZYT EDATA EDIP EFOR EGEEN EGEGY EGEPO EGGUB EGPRO EGSER EKDMR EKGYO EKIM " +
            "EKIZ EKOS EKSUN ELITE EMKEL EMNIS EMPAE ENDAE ENERY ENJSA ENKAI ENPRA ENSRI ENTRA EPLAS ERBOS ERCB " +
            "EREGL ERSU ESCAR ESCOM ESEN ETILR ETYAT EUHOL EUKYO EUPWR EUREN EUYO EYGYO FADE FENER FLAP FMIZP " +
            "FONET FORMT FORTE FRIGO FRMPL FROTO FZLGY GARAN GARFA GATEG GEDIK GEDZA GENIL GENKM GENTS GEREL " +
            "GESAN GIPTA GLBMD GLCVY GLRMK GLRYH GLYHO GMTAS GOKNR GOLDA GOLTS GOODY GOZDE GRNYO GRSEL GRTHO " +
            "GSDDE GSDHO GSRAY GUBRF GUNDG GWIND GZNMI HALKB HATEK HATSN HDFGS HEDEF HEKTS HKTM HLGYO HOROZ " +
            "HRKET HTTBT HUBVC HUNER HURGZ ICBCT ICUGS IDGYO IEYHO IHAAS IHEVA IHGZT IHLAS IHLGM IHYAY IMASM " +
            "INDES INFO INGRM INTEK INTEM INTET INVEO INVES ISATR ISBIR ISBTR ISCTR ISDMR ISFIN ISGSY ISGYO " +
            "ISKPL ISKUR ISMEN ISSEN ISVEA ISYAT IZENR IZFAS IZINV IZMDC JANTS KAPLM KARCL KAREL KARSN KARTN " +
            "KATMR KAYSE KBORU KCAER KCHOL KENT KERVN KFEIN KGYO KIMMR KLGYO KLKIM KLMSN KLNMA KLRHO KLSER KLSYN " +
            "KLYPV KMPUR KNFRT KOCMT KONKA KONTR KONYA KOPOL KORDS KOTON KPEKS KRDMA KRDMB KRDMD KRGYO KRONT " +
            "KRPLS KRSTL KRTEK KRVGD KSTUR KTLEV KTSKR KUTPO KUVVA KUYAS KZBGY KZGYO LIDER LIDFA LILAK LINK " +
            "LKMNH LMKDC LOGO LRSHO LUKSK LXGYO LYDHO LYDYE MAALT MACKO MAGEN MAKIM MAKTK MANAS MARBL MARMR " +
            "MARTI MASFN MAVI MCARD MEDTR MEGAP MEGMT MEKAG MEPET MERCN MERIT MERKO METEN METRO MEYSU MGROS " +
            "MHRGY MIATK MMCAS MNDRS MNDTR MOBTL MOGAN MOPAS MPARK MRGYO MRSHL MSGYO MTRKS MTRYO MZHLD NATEN " +
            "NETAS NETCD NETGL NIBAS NTGAZ NTHOL NUGYO NUHCM OBAMS OBASE ODAS ODINE OFSYM ONCSM ONRYT ORCAY ORGE " +
            "ORMA ORZAX OSMEN OSTIM OTKAR OTTO OYAKC OYAYO OYLUM OYYAT OZATD OZGYO OZKGY OZRDN OZSUB OZYSR PAGYO " +
            "PAHOL PAMEL PAPIL PARSN PASEU PATEK PCILT PEKGY PENGD PENTA PETKM PETUN PGSUS PINSU PKART PKENT " +
            "PLTUR PNLSN PNSUT POLHO POLTK PRDGS PRKAB PRKME PRZMA PSDTC PSGYO QNBFK QNBTR QUAGR QUICK RALYH " +
            "RAYSG REEDR RGYAS RNPOL RODRG RTALB RUBNS RUZYE RYGYO RYSAS SAFKR SAHOL SAMAT SANEL SANFM SANKO " +
            "SARAE SARKY SASA SAYAS SDTTR SEGMN SEGYO SEKFK SEKUR SELEC SELVA SERNT SEYKM SILVR SISE SKBNK SKTAS " +
            "SKYLP SKYMD SMART SMRTG SMRVA SNGYO SNICA SNPAM SODSN SOHOE SOKE SOKM SONME SRVGY SSAAT SUMAS SUNTK " +
            "SURGY SUWEN SVGYO TABGD TARKM TATEN TATGD TAVHL TBORG TCELL TCKRC TDGYO TEHOL TEKTU TEZOL TGSAS " +
            "THYAO TKFEN TKNKA TKNSA TLMAN TMPOL TMSN TNZTP TOASO TRALT TRCAS TRENJ TRGYO TRHOL TRILC TRMET " +
            "TSGYO TSKB TSPOR TTKOM TTRAK TUCLK TUKAS TUPRS TUREX TURGG TURSG UCAYM UFUK ULAS ULKER ULUFA ULUSE " +
            "ULUUN UNLU USAK USHOL VAKBN VAKFA VAKFN VAKKO VANGD VBTYZ VERTU VERUS VESBE VESTL VEYAS VKFYO VKGYO " +
            "VKING VRGYO VSNMD YAPRK YATAS YAYLA YBTAS YEOTK YESIL YGGYO YIGIT YKBNK YKSLN YONGA YUNSA YYAPI " +
            "YYLGD ZEDUR ZERGY ZGYO ZOREN ZRGYO ";

        private static readonly string[] Endeksler = { "XU100", "XUTUM" };

        // ------------------------------------------------------------------ veri yapilari

        private class Agac
        {
            public int[] Oz; public double[] Esik; public bool[] VarsSol; public int[] Eksik;
            public int[] Sol; public int[] Sag; public double[] Deger;
        }

        private class Hazir
        {
            public string Sembol; public double OncekiKapanis, Baz, Tavan, AdvTL; public double[] X;
        }

        private class FiyatAn { public DateTime T; public double P; }

        // v1.20 (K2.1): kilitli turlarda tavandaki alis lotu ve toplam islem adedi (kuyruk izi; yalniz bellekte)
        private class KuyrukAn { public DateTime T; public double Lot, Top; }

        // v1.20 (K2.1): pozisyon basina golge kural kaydi (yalniz bellekte; gun asiri sonuc id ile robot disinda birlestirilir)
        private class GolgeKayit
        {
            public string Kural; public DateTime Zaman; public double Fiyat = double.NaN; public int Lot, Kalan;
            public bool Yetisir = true; public double KuyrukSonra, BozulmaSonra;
            public bool AraYazildi;
            public DateTime KilitBas = DateTime.MinValue, Sinir = DateTime.MinValue;   // v1.29: giris golgeleri (MIN_KILIT, KUYRUK_ACILIS)
            public bool Cozuldu, Girilmezdi;
        }

        private class Hisse
        {
            public string Sembol;
            public Hazir H;
            public double Baz, Tavan, Acilis = double.NaN, PuanDegme = double.NaN, PuanYak1 = double.NaN;
            public bool AcilisVar, TavandaActi, Erken, Kuyruk, Aday, BugunGirdi, AcilisSeansindaIslem, Puanlandi, UyumLog;
            public bool TabanVar; public double TabanSon = double.NaN, TabanToplam = double.NaN;   // 09:50 (eslesmeden once)
            public double AuctionSon, AuctionToplam;
            public double OncekiToplam = -1, OncekiAlisLot; public bool OncekiKilit, OncekiAlisTavanda;
            public bool Kilit, DefterOk; public double AlisFiyat, AlisLot, Duvar, Son;
            public int Bekleyen;   // 0 yok, 1 erken (supur), 2 kuyruk
            public double SinyalUz, SinyalHiz, SinyalDuvar, SinyalOnce = double.NaN;
            public DateTime SinyalOnceT = DateTime.MinValue;
            public bool SinyalAcilisBolgesi, SinyalKapsamDisi;     // v1.5 golge: onceki fiyat acilis seansindan / tavanin %5'inden uzak
            public DateTime SonGecerliZaman = DateTime.MinValue;   // v1.8: son tutarli derinlik goruntusunun zamani
            public bool GolgeGecAday;                              // v1.17: 10:15 sonrasi acildi, kesim olmasaydi aday olurdu
            public bool KuyrukAlt, KuyrukAltLog;                   // v1.31: yalniz erken aday, puan_degme >= KuyrukErkenAltYuzde (golge)
            public List<FiyatAn> Gecmis = new List<FiyatAn>();
            public List<double> SatisF, SatisL;          // son tutarli goruntunun satis kademeleri (bos satirlar atilmis)
            public int KilitSayac, BozukSayac;           // ardisik tutarli goruntu: kilitli / en iyi alis tavanda degil
            public bool GolgeKilit, GolgeBozuk;          // OnayTur golge kontrolu (bir sonraki goruntude bakilir)
            // v1.20 (K2.1) kuyruk izi: kilit donemi (KilitBas kilit bozulunca korunur, bir sonraki kilitte yenilenir)
            public List<KuyrukAn> KIz = new List<KuyrukAn>();
            public bool KilitAktif, Iz50Log, IzSinirLog;
            public DateTime KilitBas = DateTime.MinValue, KilitBitis = DateTime.MinValue;
            public double ZirveLot, KilitSure = double.NaN, SonDv;
            public int IzSatir;
            public DateTime SonIslemZaman = DateTime.MinValue;   // TotalSize'in son arttigi tutarli tur
            public double Toplam1800 = double.NaN;                // v1.23: 18:00'de toplam adet (acik pozisyonlu hisse)
            public DateTime SonDegisim = DateTime.MinValue;       // v1.24: alis lotu ya da toplam adedin son degistigi tutarli tur
            public DateTime BosBas = DateTime.MinValue;           // v1.24: bos defter baslangici (tutarli okumada sifirlanir)
            public bool BosLog; public int CaprazSay;             // v1.24
            public bool TavanFarkLog;                             // v1.27
            public List<KuyrukAn> IptalIz = new List<KuyrukAn>(); // v1.29: son 10 sn iptal (Lot = iptal)
            public int GirisTakip;                                // v1.29: takip edilen giris golgesi sayisi
        }

        private class Poz
        {
            public string Id, Tarih, Bacak, Sembol, GirisSaat, Durum, DurumTarihi, CikisTarih, CikisSaat, CikisNeden, Not;
            public int Lot, Dolan, EmirKalan; public double Tutar, Tavan, AdvTL, Onumuzde, CikisFiyat = double.NaN;
            public bool Kilitledik;
            public bool GolgeStop;   // v1.7: felaket stopu golge kaydi yapildi (dosyaya yazilmaz)
            public int EmirKalanK; public double OnumuzdeK, IptalToplam;   // v1.10: kotumser kuyruk modeli (golge), iyimser modelde iptalle dusulen
            public double OndeGiris = double.NaN;                          // v1.20: giris anindaki onde lot (dosyaya yazilmaz)
            public List<GolgeKayit> Golge = new List<GolgeKayit>();        // v1.20: golge kural kayitlari (dosyaya yazilmaz)
            public bool TopluIptalLog;                                     // v1.29
        }

        // ------------------------------------------------------------------ durum

        private int _calisiyor;
        private readonly object _kilit = new object();
        private List<string> _liste = new List<string>();
        private string _gun = "";
        private List<string> _ozellik = new List<string>();
        private List<Agac> _mDegme, _mYak1;
        private readonly Dictionary<string, Hazir> _hazir = new Dictionary<string, Hazir>();
        private readonly Dictionary<string, Hisse> _hisse = new Dictionary<string, Hisse>();
        private readonly List<Poz> _poz = new List<Poz>();
        private double _xu100Onceki = double.NaN, _xutumOnceki = double.NaN;
        private readonly Dictionary<string, double> _endeksAcilis = new Dictionary<string, double>();
        private bool _hazirlikVar, _puanlandi, _seansSonuIslendi, _kapanisOkundu, _satis1030Islendi, _hazirlikYokLog;
        private bool _tabanAlindi, _acilisToplandi, _piyasaAcik, _piyasaKapaliLog;
        private bool _gecBaslatma;            // v1.4: acilis seansi izlenemedi (gun ici yeniden baslatma)
        private string _egitimSonu = "";      // v1.4: hazirlik egitim sonu = onceki islem gunu (D+1 bayatlik kontrolu)
        private double _mAcilisTavan = double.NaN, _xu100Acilis = double.NaN, _xutumAcilis = double.NaN;
        private readonly StringBuilder _puanSatir = new StringBuilder();
        private int _gunlukGiris, _tik, _nabizDk = -1;
        private int _kopyaHata, _defterHata, _supheliKilit;   // son nabizdan beri (v1.3)
        private bool _zararDur, _golgeZararLog, _durLog;      // v1.7 risk
        private int _istisna;                                  // v1.11: son nabizdan beri yakalanan istisna
        private readonly Dictionary<string, int> _istisnaSay = new Dictionary<string, int>();   // yer basina bugun
        private TimeSpan _surekliBitis = new TimeSpan(18, 0, 0);   // v1.14: surekli seans bitisi (yarim gunde erken)
        private DateTime _bosDefterBas = DateTime.MinValue; private bool _bosDefterLog;
        private int _atlananTur, _turSay, _yavasTur; private long _enUzunMs, _turToplamMs;   // v1.15: son nabizdan beri
        private string _initMesaj = "";                                                      // v1.15: gun klasorune de yazilir
        private DateTime _sonHazirlikDeneme = DateTime.MinValue;
        private SymbolUpdateField _fBaz, _fPClose; private bool _fBazVar, _fPCloseVar;
        private SymbolUpdateField _fTaban; private bool _fTabanVar;   // v1.23: LimitDown (yalniz Enum.TryParse ile)
        // v1.24 (K2.5): global veri akisi nabzi ve capraz defter sayaci
        private double _akisXu = double.NaN, _akisThy = double.NaN, _donukToplamSn;
        private DateTime _akisSonDegisim = DateTime.MinValue;
        private bool _veriDonuk;
        private int _caprazDefter;
        // v1.25 (K2.6): tek ornek kilidi ve parametre kontrolu
        private string _ornek = "", _makine = "", _baslangic = "", _kilitSahip = "", _kilitSonNabiz = "";
        private int _pid, _kilitHata;
        private bool _pasif, _kilitBizde, _paramHata;
        private volatile bool _durduruldu;   // v1.30: OnStopped calisti; gec gelen OnTimer kilit dosyasini yeniden olusturmasin
        private string _paramHataMetin = "";
        private DateTime _sonKilitBakis = DateTime.MinValue, _sonPasifLog = DateTime.MinValue;
        private readonly List<string> _initUyari = new List<string>();
        private bool _veriKaybi;   // v1.26 (K2.7): son_durum.txt'deki kimlik pozisyonlar.csv'de yok -> yeni giris yok
        // v1.27 (K2.8): hazirlik dogrulama sonuclari (golge hazirlik freni) ve tavan farki sayaci
        private int _hzEksik, _hzNan50, _tavanFarkSay;
        private string _hzEksikAd = "";
        private string _frenNeden = ""; private bool _endeksFrenYokLog;   // v1.28 (K2.9): gunun geri kalaninda giris freni nedeni

        // ------------------------------------------------------------------ Matriks olaylari

        public override void OnInit()
        {
            _liste = TumListe.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries).Distinct().ToList();
            Directory.CreateDirectory(Path.Combine(KlasorYolu, "robot"));
            AddSymbol(Symbol, SymbolPeriod);
            int ok = 0, okDer = 0;
            foreach (var s in _liste)
            {
                try { AddSymbolMarketData(s); ok++; } catch (Exception e) { Olay("AddSymbolMarketData hata " + s + ": " + e.Message); }
                try { AddSymbolMarketDepth(s); okDer++; } catch (Exception e) { Olay("AddSymbolMarketDepth hata " + s + ": " + e.Message); }
            }
            foreach (var s in Endeksler)
            {
                try { AddSymbolMarketData(s); } catch (Exception e) { Olay("Endeks aboneligi hata " + s + ": " + e.Message); }
            }
            _fBazVar = Enum.TryParse("BazFiyat", true, out _fBaz);
            _fPCloseVar = Enum.TryParse("PClose", true, out _fPClose);
            _fTabanVar = Enum.TryParse("LimitDown", true, out _fTaban);
            _ornek = Guid.NewGuid().ToString("N");   // v1.25
            // v1.30: Matriks ayni nesneyi yeniden baslatirsa onceki calismanin kilit durumu tasinmasin
            _durduruldu = false; _kilitBizde = false; _pasif = false; _kilitHata = 0;
            _sonKilitBakis = DateTime.MinValue; _sonPasifLog = DateTime.MinValue;
            try { _pid = System.Diagnostics.Process.GetCurrentProcess().Id; } catch (Exception) { _pid = 0; }
            try { _makine = Environment.MachineName; } catch (Exception) { _makine = "?"; }
            _baslangic = TrSimdi().ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture);
            _initMesaj = Surum + " basladi. Abonelik: piyasa " + ok + ", derinlik " + okDer + " / " + _liste.Count
                 + ". BazFiyat alani " + (_fBazVar ? "var" : "yok") + ", PClose " + (_fPCloseVar ? "var" : "yok") + ", LimitDown " + (_fTabanVar ? "var" : "yok")
                 + ". EMIR GONDERMEZ (sanal). Ornek " + _ornek + ", pid " + _pid + ", " + _makine + ".";
            ParametreKontrol();   // v1.25 (K2.6)
            Olay(_initMesaj);
            foreach (var u in _initUyari) { Olay(u); Debug(u); }
            if (_paramHata) Debug("!!! PARAMETRE HATASI: " + _paramHataMetin + " -> yeni sanal giris yapilmayacak. Parametreleri duzeltip yeniden baslatin. !!!");
            SetTimerIntervalMS(500);
            WorkWithPermanentSignal(false);
            Debug(Surum + " basladi (sanal emir, gercek emir yok). Klasor: " + KlasorYolu);
            Debug("Tek ornek kilidi: " + Path.Combine(KlasorYolu, "robot", "calisiyor.lock") + " (ikinci ornek pasif kalir).");
        }

        public override void OnTimer()
        {
            // Matriks OnTimer'i ust uste cagirabiliyor: onceki tur bitmeden yenisine girme
            if (System.Threading.Interlocked.CompareExchange(ref _calisiyor, 1, 0) != 0) { System.Threading.Interlocked.Increment(ref _atlananTur); return; }
            var sw = System.Diagnostics.Stopwatch.StartNew();   // v1.15: tur suresi
            try
            {
                var tr = TrSimdi();
                // v1.25 (K2.6): tek ornek kilidi GunKontrol'den once; pasif ornek hicbir adimi calistirmaz, pozisyon/gun dosyasina yazmaz
                bool aktif = true;
                try { aktif = OrnekKilidi(tr); } catch (Exception e) { Olay("Ornek kilidi hata: " + e.Message); }
                if (!aktif) return;
                GunKontrol(tr);
                _tik++;
                var t = tr.TimeOfDay;
                Nabiz(tr);
                if (tr.DayOfWeek == System.DayOfWeek.Saturday || tr.DayOfWeek == System.DayOfWeek.Sunday) return;
                // v1.11: her adim kendi try blogunda; bir adimin (ya da bir hissenin) istisnasi digerlerini atlatmaz
                // v1.4: hazirlik saatten bagimsiz yuklenir (gun ici yeniden baslatmada da islem gunu ve egitim sonu bilinsin)
                if (!_hazirlikVar && (tr - _sonHazirlikDeneme).TotalSeconds > 60) { try { HazirlikYukle(tr); } catch (Exception e) { IstisnaYaz("HazirlikYukle", e); } }
                if (t >= new TimeSpan(9, 50, 0) && t < new TimeSpan(9, 54, 0) && !_tabanAlindi) { try { TabanAl(); } catch (Exception e) { IstisnaYaz("TabanAl", e); } }
                if (t >= new TimeSpan(9, 55, 30) && t < new TimeSpan(10, 0, 0) && _tik % 2 == 0) { try { AcilisSeansiTopla(); } catch (Exception e) { IstisnaYaz("AcilisSeansiTopla", e); } }
                // v1.4: 10:15'ten sonra baslatilan robot da acilis dalina girer (gec baslatma: pozisyonlar izlenir)
                if (t >= new TimeSpan(10, 0, 0) && (t < new TimeSpan(10, 15, 0) || !_puanlandi)) { try { AcilislariBelirle(tr); } catch (Exception e) { IstisnaYaz("AcilislariBelirle", e); } }
                if (_gecBaslatma && !_piyasaAcik && _hazirlikVar)
                {
                    _piyasaAcik = true;
                    Olay("Gec baslatma: hazirlik yuklendi, bugun islem gunu sayildi; acik pozisyonlar izleniyor.");
                }
                if (!_piyasaAcik) return;
                // v1.14: seans sonu saatleri sabit degil (yarim gun: robot\yarim_gunler.txt)
                if (t >= new TimeSpan(10, 0, 0) && t < _surekliBitis) { try { SeansIci(tr); } catch (Exception e) { IstisnaYaz("SeansIci", e); } }
                if (_puanlandi && !_gecBaslatma && t >= new TimeSpan(10, 15, 0) && t < new TimeSpan(17, 30, 0) && _tik % 20 == 0)
                { try { GecAcilisGolge(tr); } catch (Exception e) { IstisnaYaz("GecAcilisGolge", e); } }
                if (t >= new TimeSpan(10, 30, 0) && !_satis1030Islendi) { try { Satis1030(tr); } catch (Exception e) { IstisnaYaz("Satis1030", e); } }
                if (t >= _surekliBitis && !_seansSonuIslendi) { try { SeansSonu(tr); } catch (Exception e) { IstisnaYaz("SeansSonu", e); } }
                if (t >= _surekliBitis.Add(new TimeSpan(0, 8, 30)) && !_kapanisOkundu) { try { KapanisOku(tr); } catch (Exception e) { IstisnaYaz("KapanisOku", e); } }
            }
            catch (Exception e) { Olay("OnTimer hata: " + e.Message + " " + e.StackTrace); }
            finally
            {
                long ms = sw.ElapsedMilliseconds;
                _turSay++; _turToplamMs += ms;
                if (ms > _enUzunMs) _enUzunMs = ms;
                if (ms > 500) _yavasTur++;
                System.Threading.Interlocked.Exchange(ref _calisiyor, 0);
            }
        }

        public override void OnStopped()
        {
            _durduruldu = true;   // v1.30: bundan sonra gelen OnTimer kilit dosyasini yeniden olusturmaz
            // v1.16: suren OnTimer turunun bitmesini bekle (en fazla ~5 sn); _poz turda kilitsiz degisiyor
            bool aldim = false;
            for (int i = 0; i < 100; i++)
            {
                if (System.Threading.Interlocked.CompareExchange(ref _calisiyor, 1, 0) == 0) { aldim = true; break; }
                System.Threading.Thread.Sleep(50);
            }
            // v1.25 (K2.6): pasif (ikinci) ornek ya da pozisyonlari henuz okumamis ornek dosyayi ezmez.
            // v1.30: _kilitBizde sarti kaldirildi (kilit adimi istisna verse de calisan aktif ornek pozisyonlari yazar)
            bool yaz = !_pasif && !string.IsNullOrEmpty(_gun);
            try { if (yaz) { lock (_kilit) { PozisyonlariYaz(); } SonDurumYaz(); } }
            catch (Exception e) { Olay("OnStopped yazma hata: " + e.Message); }
            finally { if (aldim) System.Threading.Interlocked.Exchange(ref _calisiyor, 0); }
            if (!aldim) Olay("UYARI: OnStopped suren turu 5 sn bekledi, yine de " + (yaz ? "yazdi." : "devam etti."));
            if (_kilitBizde && !_pasif) KilitBirak();
            if (yaz) Olay("Durduruldu. Acik pozisyonlar dosyada; yeniden baslatinca kaldigi yerden devam eder.");
            else Olay("Durduruldu (" + (_pasif ? "pasif ikinci ornek" : "pozisyonlar henuz okunmamisti") + "): pozisyon dosyalari yazilmadi.");
        }

        // ------------------------------------------------------------------ tek ornek kilidi ve parametre kontrolu (v1.25, K2.6)

        private string KilitYolu() { return Path.Combine(KlasorYolu, "robot", "calisiyor.lock"); }

        // OnTimer'dan (Matriks Debug'i timer'da kullanilmamisti): ekran yazisi hicbir zaman turu bozmasin
        private void EkranaYaz(string m)
        {
            try { Debug(m); } catch (Exception) { }
        }

        // C:\TavanData\robot\calisiyor.lock: "ornek;pid;makine;baslangic;son_nabiz". Dosya kisa sureli FileShare.None ile acilip
        // okunur ve ayni acilista yazilir (iki ornek ayni anda baslasa da kontrol + yazma tek adim). Donus: 1 = kilit bizde
        // (yazildi), 2 = baska ornegin taze kilidi (son nabiz <= 120 sn), 0 = dosya acilamadi (mesgul / hata).
        private int KilitDene(DateTime tr, out string sahip, out string sonNabiz)
        {
            sahip = ""; sonNabiz = "";
            try
            {
                using (var fs = new FileStream(KilitYolu(), FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None))
                {
                    string icerik = "";
                    if (fs.Length > 0 && fs.Length < 4096)
                    {
                        var buf = new byte[(int)fs.Length];
                        int n = 0;
                        while (n < buf.Length)
                        {
                            int k = fs.Read(buf, n, buf.Length - n);
                            if (k <= 0) break;
                            n += k;
                        }
                        icerik = new UTF8Encoding(false).GetString(buf, 0, n).Trim();
                    }
                    var c = icerik.Split(';');
                    if (c.Length >= 5 && c[0] != _ornek)
                    {
                        sahip = c[0] + " (pid " + c[1] + ", " + c[2] + ", baslangic " + c[3] + ")";
                        sonNabiz = c[4].Trim();
                        DateTime sn;
                        if (DateTime.TryParseExact(sonNabiz, "yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture, DateTimeStyles.None, out sn)
                            && (tr - sn).TotalSeconds <= 120 && (sn - tr).TotalSeconds <= 120)
                        {
                            // v1.30: kilidi yazan surec (ayni makinede, baska pid) artik yoksa (Matriks coktu / kapandi) 120 sn beklenmez
                            if (!SurecYok(c[2], c[1])) return 2;
                            sahip += " [sureci kapanmis]";
                        }
                    }
                    var yaz = new UTF8Encoding(false).GetBytes(_ornek + ";" + _pid + ";" + _makine + ";" + _baslangic + ";"
                                                     + tr.ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture) + "\r\n");
                    fs.SetLength(0);
                    fs.Seek(0, SeekOrigin.Begin);
                    fs.Write(yaz, 0, yaz.Length);
                    fs.Flush(true);
                    return 1;
                }
            }
            catch (Exception) { return 0; }
        }

        // Ilk turda (GunKontrol'den once) ve sonra 30 sn'de bir. Aktif ornek son_nabiz'i gunceller (seans disinda ve hafta sonu da).
        // Pasif ornek GunKontrol'u ve butun adimlari atlar; dakikada bir "IKINCI ORNEK" yazar; kilit 120 sn'den eskiyse devralir.
        private bool OrnekKilidi(DateTime tr)
        {
            string sahip, sonNabiz;
            // v1.30: OnStopped'tan sonra gelen tur kilit dosyasini yeniden olusturmaz (yoksa bir sonraki baslatma 2 dk pasif beklerdi)
            if (_durduruldu) return !_pasif;
            if (_kilitBizde)
            {
                if ((tr - _sonKilitBakis).TotalSeconds < 30) return true;
                _sonKilitBakis = tr;
                int r0 = KilitDene(tr, out sahip, out sonNabiz);
                if (r0 != 2) return true;   // 1: nabiz yazildi; 0: dosya mesgul, 30 sn sonra yeniden
                // baska bir ornek kilidi (bizim nabzimiz 120 sn eskimisken) aldi: ikimiz birden yazmayalim
                _kilitBizde = false; _pasif = true; _kilitSahip = sahip; _kilitSonNabiz = sonNabiz;
                string m0 = "IKINCI ORNEK: kilit baska ornege gecti (" + sahip + ", son nabiz " + sonNabiz + "); bu ornek pasif, dosyalara yazmayacak.";
                Olay(m0); EkranaYaz(m0);
                _gun = "";   // pasifken olaylar robot\olaylar.txt'ye; devralirsa gun dosyalari yeniden okunur
                _sonPasifLog = tr;
                return false;
            }
            if (_pasif && (tr - _sonKilitBakis).TotalSeconds < 30) { PasifLog(tr); return false; }
            _sonKilitBakis = tr;
            int r = KilitDene(tr, out sahip, out sonNabiz);
            if (r == 1)
            {
                bool devir = _pasif;
                _kilitBizde = true; _pasif = false; _kilitHata = 0;
                if (devir || sahip.Length > 0)
                {
                    string m1 = "Ornek kilidi: kilit devralindi (onceki " + (sahip.Length > 0 ? sahip + ", son nabiz " + sonNabiz : "ornek")
                                + (sahip.EndsWith("[sureci kapanmis]", StringComparison.Ordinal) ? ")." : " 120 sn'den eski).");
                    Olay(m1); EkranaYaz(m1);
                }
                if (devir) _gun = "";   // gun dosyalari (pozisyonlar) yeniden okunsun
                return true;
            }
            if (r == 2)
            {
                if (!_pasif) _sonPasifLog = DateTime.MinValue;
                _pasif = true; _kilitSahip = sahip; _kilitSonNabiz = sonNabiz;
                PasifLog(tr);
                return false;
            }
            // dosya acilamadi: ilk 20 denemede (~10 sn) bekle; surerse kilitsiz devam (robot hic calismamaktan iyidir), uyar
            _kilitHata++;
            if (_pasif) { PasifLog(tr); return false; }
            if (_kilitHata < 20) { _sonKilitBakis = DateTime.MinValue; return false; }
            _kilitBizde = true;
            string m2 = "UYARI ornek kilidi dosyasi acilamiyor (" + KilitYolu() + "): tek ornek kontrolu olmadan devam ediliyor; 30 sn'de bir yeniden denenecek.";
            Olay(m2); EkranaYaz(m2);
            return true;
        }

        // v1.30: kilit sahibinin sureci bu makinede artik calismiyor mu? Yalniz ayni makine ve bizden farkli pid icin; emin olunamazsa
        // (izin, hata, pid okunamadi) false: eski 120 sn kurali gecerli. Ayni Matriks surecindeki ikinci ornek ayni pid'dir, bu yolla devralinmaz.
        private bool SurecYok(string makine, string pidMetin)
        {
            try
            {
                int pid;
                if (_pid <= 0 || makine != _makine || !int.TryParse(pidMetin, NumberStyles.Integer, CultureInfo.InvariantCulture, out pid) || pid <= 0 || pid == _pid)
                    return false;
                try { using (System.Diagnostics.Process.GetProcessById(pid)) { } return false; }
                catch (ArgumentException) { return true; }   // bu pid ile calisan surec yok
            }
            catch (Exception) { return false; }
        }

        private void PasifLog(DateTime tr)
        {
            if (_sonPasifLog != DateTime.MinValue && (tr - _sonPasifLog).TotalSeconds < 60) return;
            _sonPasifLog = tr;
            string m = "IKINCI ORNEK: pasif (calisan ornek " + _kilitSahip + ", son nabiz " + _kilitSonNabiz + "); bu ornek hicbir pozisyon ya da gun dosyasina yazmiyor.";
            Olay(m); EkranaYaz(m);
        }

        // OnStopped: kilit yalniz bize aitse silinir
        private void KilitBirak()
        {
            try
            {
                bool bizim = false;
                using (var fs = new FileStream(KilitYolu(), FileMode.Open, FileAccess.Read, FileShare.None))
                using (var sr = new StreamReader(fs, new UTF8Encoding(false)))
                {
                    string l = sr.ReadLine();
                    bizim = l != null && l.Split(';')[0] == _ornek;
                }
                if (bizim) File.Delete(KilitYolu());
                _kilitBizde = false;
            }
            catch (Exception e) { Olay("Ornek kilidi birakma hata: " + e.Message); }
        }

        // Parametre satiri (gun klasorune de gider), varsayilandan farkli degerler icin UYARI, aralik disi degerde _paramHata
        // (yeni giris DUR dosyasi gibi durur; cikislar etkilenmez). min > max: aralik kontrolu yok.
        // Not: yeni eklenen her [Parameter] bu listeye de eklenmeli (varsayilan tablosu).
        private void ParametreKontrol()
        {
            var sb = new StringBuilder("Parametreler:");
            sb.Append(" KlasorYolu=").Append(KlasorYolu);
            if (KlasorYolu != "C:\\TavanData") _initUyari.Add("UYARI parametre varsayilandan farkli: KlasorYolu=" + KlasorYolu + " (varsayilan C:\\TavanData)");
            ParamEkle(sb, "PozisyonTL", PozisyonTL, 50000, 1000, 100000);
            ParamEkle(sb, "GunlukMaks", GunlukMaks, 8, 0, 12);
            ParamEkle(sb, "AcikMaks", AcikMaks, 12, 0, 20);
            ParamEkle(sb, "PuanKuyrukYuzde", PuanKuyrukYuzde, 75, 50, 99);
            ParamEkle(sb, "PuanErkenYuzde", PuanErkenYuzde, 60, 40, 99);
            ParamEkle(sb, "MinAcilisBinde", MinAcilisBinde, 20, 1, 0);
            ParamEkle(sb, "ErkenUzaklikBinde", ErkenUzaklikBinde, 10, 1, 0);
            ParamEkle(sb, "ErkenHizBinde", ErkenHizBinde, 3, 1, 0);
            ParamEkle(sb, "ErkenSaniye", ErkenSaniye, 30, 1, 0);
            ParamEkle(sb, "ErkenAcilisSaniye", ErkenAcilisSaniye, 30, 1, 0);
            ParamEkle(sb, "DuvarMaksBinTL", DuvarMaksBinTL, 5000, 1, 0);
            ParamEkle(sb, "DuvarMinKat", DuvarMinKat, 2, 1, 0);
            ParamEkle(sb, "LikiditeMilyonTL", LikiditeMilyonTL, 30, 1, 0);
            ParamEkle(sb, "OnayTur", OnayTur, 1, 1, 0);
            ParamEkle(sb, "RiskModu", RiskModu, 0, 0, 1);
            ParamEkle(sb, "FelaketStopYuzde", FelaketStopYuzde, 7, 0, 30);
            ParamEkle(sb, "GunlukZararLimitTL", GunlukZararLimitTL, 6000, 1, 0);
            ParamEkle(sb, "ToplamMaruziyetMaksTL", ToplamMaruziyetMaksTL, 300000, 1, 0);
            ParamEkle(sb, "GeceMaruziyetMaksTL", GeceMaruziyetMaksTL, 300000, 1, 0);
            ParamEkle(sb, "KapanisTavanKontrol", KapanisTavanKontrol, 0, 0, 1);
            ParamEkle(sb, "AyniHisseAcikkenGiris", AyniHisseAcikkenGiris, 1, 0, 1);
            ParamEkle(sb, "ErimeCikisModu", ErimeCikisModu, 0, 0, 1);
            ParamEkle(sb, "ErimeBaskiYuzde", ErimeBaskiYuzde, 30, 1, 0);
            ParamEkle(sb, "ErimeYuzde", ErimeYuzde, 30, 1, 0);
            ParamEkle(sb, "IptalModu", IptalModu, 0, 0, 1);
            ParamEkle(sb, "IptalBitisSn", IptalBitisSn, 10, 1, 0);
            ParamEkle(sb, "GirisFreniModu", GirisFreniModu, 0, 0, 1);
            ParamEkle(sb, "EndeksFrenBinde", EndeksFrenBinde, 25, 1, 0);
            ParamEkle(sb, "MinKilitSn", MinKilitSn, 0, 1, 0);
            ParamEkle(sb, "KuyrukAcilisSaniye", KuyrukAcilisSaniye, 0, 1, 0);
            ParamEkle(sb, "KuyrukErkenAltModu", KuyrukErkenAltModu, 0, 0, 1);
            ParamEkle(sb, "KuyrukErkenAltYuzde", KuyrukErkenAltYuzde, 70, 50, 99);
            ParamEkle(sb, "UyumEmirAniModu", UyumEmirAniModu, 0, 0, 1);
            ParamEkle(sb, "GercekEmirModu", GercekEmirModu, 0, 0, 0);   // v1.32: bu surumde gercek emir yok
            sb.Append(" Symbol=").Append(Symbol);
            _initMesaj += " " + sb.ToString() + ".";
            if (_paramHata) _initUyari.Add("UYARI PARAMETRE HATASI (" + _paramHataMetin + "): bugun yeni giris yapilmayacak (cikislar surer).");
        }

        private void ParamEkle(StringBuilder sb, string ad, int deger, int varsayilan, int min, int max)
        {
            sb.Append(' ').Append(ad).Append('=').Append(deger);
            if (deger != varsayilan) _initUyari.Add("UYARI parametre varsayilandan farkli: " + ad + "=" + deger + " (varsayilan " + varsayilan + ")");
            if (min <= max && (deger < min || deger > max))
            {
                _paramHata = true;
                _paramHataMetin += (_paramHataMetin.Length > 0 ? ", " : "") + ad + "=" + deger + " (aralik " + min + "-" + max + ")";
            }
        }

        // ------------------------------------------------------------------ gun ve dosyalar

        private static DateTime TrSimdi() { return DateTime.UtcNow.AddHours(3); }

        private string GunKlasoru() { return Path.Combine(KlasorYolu, "robot", _gun); }

        private void GunKontrol(DateTime tr)
        {
            string g = tr.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);
            if (g == _gun) return;
            _gun = g;
            Directory.CreateDirectory(GunKlasoru());
            _hisse.Clear(); _hazir.Clear(); _endeksAcilis.Clear(); _puanSatir.Clear();
            _hazirlikVar = _puanlandi = _seansSonuIslendi = _kapanisOkundu = _satis1030Islendi = _hazirlikYokLog = false;
            _tabanAlindi = _acilisToplandi = _piyasaAcik = _piyasaKapaliLog = _gecBaslatma = false;
            _egitimSonu = "";
            _mAcilisTavan = _xu100Acilis = _xutumAcilis = double.NaN;
            _gunlukGiris = 0;
            _zararDur = _golgeZararLog = _durLog = false;
            _istisnaSay.Clear();
            _bosDefterBas = DateTime.MinValue; _bosDefterLog = false;
            _akisXu = _akisThy = double.NaN; _akisSonDegisim = DateTime.MinValue; _veriDonuk = false; _donukToplamSn = 0;   // v1.24
            _hzEksik = _hzNan50 = _tavanFarkSay = 0; _hzEksikAd = "";   // v1.27
            _frenNeden = ""; _endeksFrenYokLog = false;                 // v1.28
            SeansSaatiOku();
            _sonHazirlikDeneme = DateTime.MinValue;
            lock (_kilit) { PozisyonlariOku(); }
            try { SurekliKontrol(); } catch (Exception e) { Olay("son_durum.txt kontrol hata: " + e.Message); }   // v1.26 (K2.7)
            Olay("Yeni gun: " + _gun + ", acik pozisyon " + _poz.Count(p => p.Durum != "kapandi"));
            if (_initMesaj.Length > 0) { Olay("Baslangic: " + _initMesaj); _initMesaj = ""; }   // v1.15: acilis teshisi gun klasorunde de
            foreach (var u in _initUyari) Olay(u);   // v1.25: parametre uyarilari gun klasorunde de (her gun)
            // v1.18: 09:50-09:54 arasinda baslatilan robot tabani yine alir (TabanAl 09:54'e kadar), uyari 09:54'ten sonra
            if (tr.TimeOfDay >= new TimeSpan(9, 54, 0) && tr.TimeOfDay < new TimeSpan(18, 0, 0))
                Olay("UYARI: robot 09:54'ten sonra basladi; bugunun acilis seansi izlenemedi. Bugun yeni giris ve D+1 karari yok;"
                     + " kuyruktaki emirler, 10:30 satislari ve 18:00 karari izlenecek, D+1 bekleyenler 18:00'de 'karar verilemedi' diye kapanir.");
        }

        // v1.14: yarim gunler. C:\TavanData\robot\yarim_gunler.txt satirlari "yyyy-MM-dd;HH:mm" (surekli seans bitisi).
        // Bugun listedeyse 18:00 karari, kapanis okumasi (+8,5 dk) ve son giris (-30 dk) bu saate gore kayar. Dosya yoksa 18:00.
        private void SeansSaatiOku()
        {
            _surekliBitis = new TimeSpan(18, 0, 0);
            string yol = Path.Combine(KlasorYolu, "robot", "yarim_gunler.txt");
            try
            {
                if (!File.Exists(yol)) return;
                foreach (var sat in File.ReadAllLines(yol))
                {
                    var c = sat.Split(';');
                    TimeSpan b;
                    if (c.Length >= 2 && c[0].Trim() == _gun && TimeSpan.TryParse(c[1].Trim(), CultureInfo.InvariantCulture, out b)
                        && b > new TimeSpan(10, 30, 0) && b <= new TimeSpan(18, 0, 0))
                    {
                        _surekliBitis = b;
                        Olay("Yarim gun: surekli seans " + b.ToString(@"hh\:mm", CultureInfo.InvariantCulture) + "'de biter; seans sonu karari, kapanis okumasi ve son giris buna gore.");
                    }
                }
            }
            catch (Exception e) { Olay("yarim_gunler.txt okuma hata: " + e.Message); }
        }

        private void HazirlikYukle(DateTime tr)
        {
            _sonHazirlikDeneme = tr;
            string kl = Path.Combine(KlasorYolu, "robot");
            string hz = Path.Combine(kl, "hazirlik_" + _gun + ".csv"), bi = Path.Combine(kl, "hazirlik_" + _gun + "_bilgi.txt");
            string md = Path.Combine(kl, "model_degme_" + _gun + ".csv"), my = Path.Combine(kl, "model_yak1_" + _gun + ".csv");
            if (!File.Exists(hz) || !File.Exists(bi) || !File.Exists(md) || !File.Exists(my))
            {
                if (tr.TimeOfDay > new TimeSpan(9, 0, 0) && !_hazirlikYokLog)
                {
                    _hazirlikYokLog = true;
                    Olay("Hazirlik dosyalari yok (" + _gun + "): 10:00'a kadar dakikada bir bakilacak; gelmezse bugun yeni giris olmaz.");
                    EkranaYaz("UYARI hazirlik dosyalari yok: " + hz + " (KlasorYolu dogru mu?). Gelmezse bugun yeni giris olmaz.");   // v1.25
                }
                return;
            }
            try
            {
                var bilgi = new Dictionary<string, string>();
                foreach (var sat in File.ReadAllLines(bi))
                {
                    int k = sat.IndexOf(';');
                    if (k > 0) bilgi[sat.Substring(0, k)] = sat.Substring(k + 1);
                }
                _ozellik = bilgi["ozellikler"].Split(',').ToList();
                _egitimSonu = bilgi.ContainsKey("egitim_sonu") ? bilgi["egitim_sonu"].Trim() : "";
                _xu100Onceki = Sayi(bilgi.ContainsKey("xu100_onceki_kapanis") ? bilgi["xu100_onceki_kapanis"] : "");
                _xutumOnceki = Sayi(bilgi.ContainsKey("xutum_onceki_kapanis") ? bilgi["xutum_onceki_kapanis"] : "");
                _mDegme = ModelOku(md);
                _mYak1 = ModelOku(my);
                _hazir.Clear();
                var satirlar = File.ReadAllLines(hz);
                var baslik = satirlar[0].Split(';');
                var idx = new Dictionary<string, int>();
                for (int i = 0; i < baslik.Length; i++) idx[baslik[i]] = i;
                var ozIdx = _ozellik.Select(o => idx.ContainsKey(o) ? idx[o] : -1).ToArray();
                var nanSay = new int[_ozellik.Count];   // v1.27 (K2.8): ozellik basina NaN sayisi
                int kisaSay = 0;
                for (int r = 1; r < satirlar.Length; r++)
                {
                    var c = satirlar[r].Split(';');
                    if (c.Length < baslik.Length) { kisaSay++; continue; }
                    var h = new Hazir();
                    h.Sembol = c[idx["sembol"]];
                    h.OncekiKapanis = Sayi(c[idx["onceki_kapanis"]]);
                    h.Baz = Sayi(c[idx["baz"]]);
                    h.Tavan = Sayi(c[idx["tavan"]]);
                    h.AdvTL = Sayi(c[idx["adv_tl"]]);
                    h.X = new double[_ozellik.Count];
                    for (int j = 0; j < _ozellik.Count; j++) h.X[j] = ozIdx[j] >= 0 ? Sayi(c[ozIdx[j]]) : double.NaN;
                    for (int j = 0; j < _ozellik.Count; j++) if (double.IsNaN(h.X[j])) nanSay[j]++;
                    _hazir[h.Sembol] = h;
                }
                _hazirlikVar = true;
                Olay("Hazirlik yuklendi: " + _hazir.Count + " hisse, egitim sonu " + (bilgi.ContainsKey("egitim_sonu") ? bilgi["egitim_sonu"] : "?")
                     + ", agac " + _mDegme.Count + "/" + _mYak1.Count + ", ozellik " + _ozellik.Count);
                try { HazirlikKontrol(bilgi, ozIdx, nanSay, kisaSay); } catch (Exception e) { IstisnaYaz("HazirlikKontrol", e); }   // v1.27
            }
            catch (Exception e) { Olay("Hazirlik okuma hata: " + e.Message); _hazirlikVar = false; }
        }

        private static List<Agac> ModelOku(string yol)
        {
            var dugumler = new Dictionary<int, List<string[]>>();
            var sirali = new List<int>();
            foreach (var sat in File.ReadAllLines(yol).Skip(1))
            {
                if (sat.Length == 0) continue;
                var c = sat.Split(';');
                int a = int.Parse(c[0], CultureInfo.InvariantCulture);
                List<string[]> l;
                if (!dugumler.TryGetValue(a, out l)) { l = new List<string[]>(); dugumler[a] = l; sirali.Add(a); }
                l.Add(c);
            }
            var m = new List<Agac>();
            foreach (var a in sirali)
            {
                var l = dugumler[a];
                int n = l.Count;
                var g = new Agac { Oz = new int[n], Esik = new double[n], VarsSol = new bool[n], Eksik = new int[n], Sol = new int[n], Sag = new int[n], Deger = new double[n] };
                foreach (var c in l)
                {
                    int i = int.Parse(c[1], CultureInfo.InvariantCulture);
                    g.Oz[i] = int.Parse(c[2], CultureInfo.InvariantCulture);
                    g.Esik[i] = double.Parse(c[3], NumberStyles.Float, CultureInfo.InvariantCulture);
                    g.VarsSol[i] = c[4] == "1";
                    g.Eksik[i] = int.Parse(c[5], CultureInfo.InvariantCulture);
                    g.Sol[i] = int.Parse(c[6], CultureInfo.InvariantCulture);
                    g.Sag[i] = int.Parse(c[7], CultureInfo.InvariantCulture);
                    g.Deger[i] = double.Parse(c[8], NumberStyles.Float, CultureInfo.InvariantCulture);
                }
                m.Add(g);
            }
            return m;
        }

        // LightGBM NumericalDecision kurallariyla ayni (bulutta Python karsiligi LightGBM ile birebir dogrulandi)
        private static double Tahmin(List<Agac> m, double[] x)
        {
            double s = 0.0;
            foreach (var a in m)
            {
                int i = 0;
                while (a.Oz[i] >= 0)
                {
                    double v = x[a.Oz[i]];
                    if (double.IsNaN(v) && a.Eksik[i] != 2) v = 0.0;
                    if ((a.Eksik[i] == 1 && v >= -1e-35 && v <= 1e-35) || (a.Eksik[i] == 2 && double.IsNaN(v)))
                        i = a.VarsSol[i] ? a.Sol[i] : a.Sag[i];
                    else if (v <= a.Esik[i]) i = a.Sol[i];
                    else i = a.Sag[i];
                }
                s += a.Deger[i];
            }
            return 1.0 / (1.0 + Math.Exp(-s));
        }

        // ------------------------------------------------------------------ acilis ve puan

        private Hisse HisseAl(string s)
        {
            Hisse h;
            if (!_hisse.TryGetValue(s, out h)) { h = new Hisse { Sembol = s }; _hisse[s] = h; }
            return h;
        }

        // 09:50: eslesmeden onceki son fiyat ve toplam adet. Matriks bu alanlarda dunun degerini tutuyor olabilir;
        // acilis seansinda islem olup olmadigini bu tabana gore degisimden anliyoruz.
        private void TabanAl()
        {
            _tabanAlindi = true;
            foreach (var s in _liste.Concat(Endeksler))
            {
                var h = HisseAl(s);
                h.TabanSon = Veri(s, SymbolUpdateField.Last); h.TabanToplam = Veri(s, SymbolUpdateField.TotalSize); h.TabanVar = true;
            }
        }

        // 09:55-10:00: acilis seansi eslesmesinden sonraki son fiyat ve toplam adet
        private void AcilisSeansiTopla()
        {
            _acilisToplandi = true;
            foreach (var s in _liste.Concat(Endeksler))
            {
                var h = HisseAl(s);
                h.AuctionSon = Veri(s, SymbolUpdateField.Last); h.AuctionToplam = Veri(s, SymbolUpdateField.TotalSize);
            }
        }

        private static bool Degisti(double a, double b) { return Math.Abs(a - b) > 1e-9; }

        private void AcilislariBelirle(DateTime tr)
        {
            if (!_puanlandi)
            {
                _puanlandi = true;
                if (!_tabanAlindi || !_acilisToplandi)
                {
                    // gun icinde yeniden baslatildi: hazirlik dosyasi varsa bugun islem gunudur; acik pozisyonlar izlenir
                    // (kuyruk, 10:30 satisi, 18:00 ve kapanis). Hazirlik sonradan yuklenirse OnTimer piyasayi acik sayar.
                    _gecBaslatma = true;
                    _piyasaAcik = _hazirlikVar;
                    Olay("Acilis seansi izlenemedi (robot 09:50-10:00 arasinda calismiyordu): bugun yeni giris ve D+1 karari yok"
                         + (_piyasaAcik ? "; kuyruktaki emirler, 10:30 satislari ve 18:00 karari izlenecek." : "; hazirlik yuklenince pozisyonlar izlenecek."));
                    return;
                }
                int eslesen = 0;
                foreach (var s in _liste)
                {
                    var h = HisseAl(s);
                    if (h.TabanVar && h.AuctionToplam > 0 && h.AuctionSon > 0 && (Degisti(h.AuctionToplam, h.TabanToplam) || Degisti(h.AuctionSon, h.TabanSon)))
                    {
                        h.Acilis = h.AuctionSon; h.AcilisVar = true; h.AcilisSeansindaIslem = true; eslesen++;
                    }
                }
                foreach (var s in Endeksler)
                {
                    var h = HisseAl(s);
                    if (h.AuctionSon > 0 && Degisti(h.AuctionSon, h.TabanSon)) _endeksAcilis[s] = h.AuctionSon;
                }
                if (eslesen < 30)
                {
                    if (!_piyasaKapaliLog) Olay("Acilis seansinda yalniz " + eslesen + " hisse eslesti: piyasa kapali (tatil?) ya da veri yok. Bugun islem yok.");
                    _piyasaKapaliLog = true;
                    return;
                }
                _piyasaAcik = true;
                foreach (var h in _hisse.Values.Where(z => z.AcilisVar).ToList()) AcilisSonrasi(h, tr);
                PuanGenel();
                return;
            }
            if (!_piyasaAcik || _tik % 4 != 0) return;
            // acilis seansinda islem gormeyenler: ilk surekli islem acilis sayilir (Yahoo da oyle)
            foreach (var s in _liste)
            {
                var h = HisseAl(s);
                if (h.AcilisVar || !h.TabanVar) continue;
                double top = Veri(s, SymbolUpdateField.TotalSize), son = Veri(s, SymbolUpdateField.Last);
                if (top > 0 && son > 0 && Degisti(top, h.TabanToplam))
                {
                    h.Acilis = son; h.AcilisVar = true;
                    AcilisSonrasi(h, tr);
                    PuanHisse(h);
                }
            }
        }

        // Acilisi belli olan hisse: tavan/baz ve acik pozisyonlarin D+1/D+2 islemleri
        private void AcilisSonrasi(Hisse h, DateTime tr)
        {
            TavanBazBelirle(h);
            var acikPoz = _poz.Where(x => x.Sembol == h.Sembol && x.Durum != "kapandi").ToList();
            if (acikPoz.Count == 0) return;   // v1.18: pozisyonu olmayan hisse icin dosya yazma (10:00'da ~600 x 2 dosya degisimi)
            foreach (var p in acikPoz)
            {
                bool bayat = p.DurumTarihi != _gun && (p.Durum == "kuyrukta" || p.Durum == "acik" || p.Durum == "10:30 satilacak"
                             || p.Durum == "D+1 tavanda acti" || p.Durum == "kapanista satilacak");
                if (bayat)
                    Kapat(p, tr, h.Acilis, "robot onceki gun seans sonunda calismiyordu -> acilista satildi (aksam kontrol edilecek)");
                else if (p.Durum == "D+2 acilista sat")
                    Kapat(p, tr, h.Acilis, OncekiGunMu(p.DurumTarihi) ? "D+1 tavanda acip kapandi -> D+2 acilis"
                          : "D+2 acilisi kacirildi (robot " + p.DurumTarihi + " sonrasi islem gununde calismiyordu) -> bugun acilista satildi (aksam kontrol edilecek)");
                else if (p.Durum == "D+1 bekliyor" && !OncekiGunMu(p.DurumTarihi))
                    // v1.4: D+1 gunu robot calismadiysa bugun D+2'dir; D+1 karari gibi islenmez
                    Kapat(p, tr, h.Acilis, "D+1 gunu kacirildi (robot " + p.DurumTarihi + " sonrasi islem gununde calismiyordu) -> bugun acilista satildi (aksam kontrol edilecek)");
                else if (p.Durum == "D+1 bekliyor")
                {
                    if (h.TavandaActi) { DurumYap(p, "D+1 tavanda acti"); Olay(p.Sembol + " (" + p.Tarih + ") D+1 tavanda acti: tutuluyor"); }
                    else if (p.AdvTL >= LikiditeMilyonTL * 1e6) { DurumYap(p, "10:30 satilacak"); Olay(p.Sembol + " (" + p.Tarih + ") D+1 tavanda acmadi, likit: 10:30'da satilacak"); }
                    else
                    {
                        string ek = AcilisTabanEk(h);   // v1.23 (K2.4): yalniz metin
                        Kapat(p, tr, h.Acilis, "D+1 acilis seansi (az likit)" + ek);
                        if (ek.Length > 0) SatilamazKaydet(p, h.Acilis, ek);
                    }
                }
            }
            PozisyonlariYaz();
        }

        // Tavan, baz ve tavanda acti bilgisi (v1.17: AcilisSonrasi'ndan ayrildi; gec acilis golgesi de kullanir)
        private void TavanBazBelirle(Hisse h)
        {
            h.Tavan = Veri(h.Sembol, SymbolUpdateField.LimitUp);
            Hazir hz;
            _hazir.TryGetValue(h.Sembol, out hz);
            h.H = hz;
            double baz = _fBazVar ? Veri(h.Sembol, _fBaz) : 0;
            if (baz <= 0 && hz != null) baz = hz.Baz;
            if (baz <= 0 && _fPCloseVar) baz = Veri(h.Sembol, _fPClose);
            h.Baz = baz;
            // v1.27 (K2.8): Matriks tavani ile hazirlik tavani farkliysa hisse basina bir kez UYARI (kullanilan deger degismez: LimitUp)
            if (h.Tavan > 0 && hz != null && hz.Tavan > 0 && Math.Abs(h.Tavan - hz.Tavan) > Adim(h.Tavan) / 2 && !h.TavanFarkLog)
            {
                h.TavanFarkLog = true; _tavanFarkSay++;
                if (_tavanFarkSay <= 20) Olay("UYARI tavan farki " + h.Sembol + ": Matriks " + F(h.Tavan) + ", hazirlik " + F(hz.Tavan) + (_tavanFarkSay == 20 ? " (bugun baska tavan farki satiri yazilmayacak; sayi Puan dagilimi satirinda)" : ""));
            }
            if (h.Tavan <= 0 && hz != null) h.Tavan = hz.Tavan;
            if (h.Tavan > 0) h.TavandaActi = h.Acilis >= h.Tavan - 0.5 * Adim(h.Tavan);
        }

        // v1.17: 10:15'ten sonra ilk islemini yapan hisseler (gec acilis). Kural 10:15'e kadar acilanlari isler; sonrakiler
        // yalniz golgede puanlanir ve "GOLGE GecAcilis" satiri yazilir (aday olmaz, D+1 karari verilmez).
        private void GecAcilisGolge(DateTime tr)
        {
            foreach (var s in _liste)
            {
                Hisse h;
                if (!_hisse.TryGetValue(s, out h) || h.AcilisVar || !h.TabanVar) continue;
                double top = Veri(s, SymbolUpdateField.TotalSize), son = Veri(s, SymbolUpdateField.Last);
                if (!(top > 0 && son > 0 && Degisti(top, h.TabanToplam))) continue;
                h.Acilis = son; h.AcilisVar = true;
                TavanBazBelirle(h);
                PuanHisse(h, false);
                bool pozVar = _poz.Any(x => x.Sembol == s && x.Durum != "kapandi");
                if (h.Puanlandi && (h.GolgeGecAday || pozVar))
                    Olay("GOLGE GecAcilis: " + s + " ilk islemini " + tr.ToString("HH:mm", CultureInfo.InvariantCulture) + "'de yapti (acilis " + F(h.Acilis)
                         + ", puan_degme " + F(Math.Round(h.PuanDegme, 3)) + ", puan_yak1 " + F(Math.Round(h.PuanYak1, 3)) + ")"
                         + (h.GolgeGecAday ? "; 10:15 kesimi olmasaydi aday olurdu" : "") + (pozVar ? "; acik pozisyonu var, D+1 karari verilmedi" : "") + ".");
            }
        }

        // v1.4: durum tarihi onceki islem gunu mu (hazirlik egitim sonu). Egitim sonu bilinmiyorsa eski davranis: evet.
        // v1.18: yalniz egitim sonu durum tarihinden SONRAYSA (arada robotun calismadigi bir islem gunu var) "hayir".
        // Egitim sonu durum tarihinden onceyse aksam verisi eksik demektir (robot kacirmadi): eski davranis, evet.
        private bool OncekiGunMu(string durumTarihi)
        {
            return string.IsNullOrEmpty(_egitimSonu) || string.CompareOrdinal(durumTarihi ?? "", _egitimSonu) >= 0;
        }

        // 10:00: acilisa bagli piyasa geneli ozellikler ve acilis seansinda islem goren hisselerin puani
        private void PuanGenel()
        {
            if (!_hazirlikVar) { Olay("Puan yok: hazirlik dosyasi yuklenmedi. Bugun yeni giris yok."); return; }
            int tavandaAcan = 0;
            foreach (var hz in _hazir.Values)
            {
                Hisse h;
                // v1.17: Python (ozellikler.py) tanimi: acilisi olan ve tavanda acan herkes (acilis seansi sarti yok)
                if (_hisse.TryGetValue(hz.Sembol, out h) && h.AcilisVar && h.TavandaActi) tavandaAcan++;
            }
            _mAcilisTavan = _hazir.Count > 0 ? (double)tavandaAcan / _hazir.Count : double.NaN;
            _xu100Acilis = _endeksAcilis.ContainsKey("XU100") && _xu100Onceki > 0 ? Math.Log(_endeksAcilis["XU100"] / _xu100Onceki) : double.NaN;
            _xutumAcilis = _endeksAcilis.ContainsKey("XUTUM") && _xutumOnceki > 0 ? Math.Log(_endeksAcilis["XUTUM"] / _xutumOnceki) : double.NaN;
            _puanSatir.Append("sembol;baz;tavan;acilis;acilis_yuzde;tavanda_acti;acilis_seansi;puan_degme;puan_yak1;kuyruk_aday;erken_aday\n");
            foreach (var h in _hisse.Values.Where(z => z.AcilisVar).ToList()) PuanHisse(h);
            PuanYaz();
            // v1.17: acilis tespiti teshisi (eslesme bayragi ve acilis = baz sayisi, birkac ornek hissenin 09:50 / 09:59 degerleri)
            int eslesenS = _hisse.Values.Count(q => q.AcilisSeansindaIslem), bazda = _hisse.Values.Count(q => q.AcilisSeansindaIslem && q.Baz > 0 && Math.Abs(q.Acilis - q.Baz) < 1e-9);
            var ornek = new StringBuilder();
            foreach (var ornS in new[] { "THYAO", "GARAN", "ASELS", "XU100" })
            {
                Hisse ho;
                if (_hisse.TryGetValue(ornS, out ho))
                    ornek.Append(' ').Append(ornS).Append(" 09:50 ").Append(F(ho.TabanSon)).Append('/').Append(F(ho.TabanToplam)).Append(" -> 09:59 ")
                         .Append(F(ho.AuctionSon)).Append('/').Append(F(ho.AuctionToplam)).Append(';');
            }
            Olay("Acilis teshis: acilis seansinda eslesti sayilan " + eslesenS + ", bunlardan acilisi baza esit " + bazda + ". Son/toplam adet:" + ornek);
            // v1.6: canli_karsilastir.py referans puani robotun modeliyle bu degerlerden yeniden hesaplar (tam hassasiyet)
            Olay("Puan genel: m_acilis_tavan=" + F(_mAcilisTavan) + "; m_xu100_acilis=" + F(_xu100Acilis) + "; m_xutum_acilis=" + F(_xutumAcilis));
            Olay("Puanlandi: tavanda acan " + tavandaAcan + "/" + _hazir.Count + ", XU100 acilis "
                 + (double.IsNaN(_xu100Acilis) ? "yok" : F(Math.Round(_xu100Acilis * 100, 2)) + "%") + ", XUTUM "
                 + (double.IsNaN(_xutumAcilis) ? "yok" : F(Math.Round(_xutumAcilis * 100, 2)) + "%")
                 + ". Aday: " + string.Join(" ", _hisse.Values.Where(z => z.Aday).Select(z => z.Sembol + (z.Erken ? "(E" + F(Math.Round(z.PuanYak1, 2)) + ")" : "")
                 + (z.Kuyruk ? "(K" + F(Math.Round(z.PuanDegme, 2)) + ")" : ""))));
            try { PuanDagilimi(); } catch (Exception e) { IstisnaYaz("PuanDagilimi", e); }   // v1.27 (K2.8)
        }

        // ------------------------------------------------------------------ girdi ve emir ani dogrulama (v1.27, K2.8; yalniz log)

        // Hazirlik: bulunmayan ozellik, kisa satir, NaN orani > %20 olan ozellikler. Acilisa bagli 5 ozellik (bilgi dosyasinda
        // "acilisa_bagli"; 10:00'da robot doldurur, hazirlikta her zaman bos) haric.
        private void HazirlikKontrol(Dictionary<string, string> bilgi, int[] ozIdx, int[] nanSay, int kisaSay)
        {
            var acilisOz = new HashSet<string>((bilgi.ContainsKey("acilisa_bagli") ? bilgi["acilisa_bagli"]
                                                : "acilis,acilis_mesafe,m_acilis_tavan,m_xu100_acilis,m_xutum_acilis").Split(','));
            var eksik = new List<string>();
            var nan20 = new List<string>();
            int nan50 = 0, n = Math.Max(1, _hazir.Count);
            for (int j = 0; j < _ozellik.Count; j++)
            {
                if (acilisOz.Contains(_ozellik[j])) continue;
                if (ozIdx[j] < 0) { eksik.Add(_ozellik[j]); continue; }
                double oran = (double)nanSay[j] / n;
                if (oran > 0.2) nan20.Add(_ozellik[j] + " %" + F(Math.Round(oran * 100)));
                if (oran > 0.5) nan50++;
            }
            _hzEksik = eksik.Count; _hzNan50 = nan50; _hzEksikAd = string.Join(",", eksik.ToArray());
            bool sorun = eksik.Count > 0 || kisaSay > 0 || nan20.Count > 0;
            string m = (sorun ? "UYARI " : "") + "Hazirlik kontrol: " + _hazir.Count + " hisse, eksik ozellik " + eksik.Count
                       + (eksik.Count > 0 ? " (" + _hzEksikAd + ")" : "") + ", kisa satir " + kisaSay + ", NaN > %20: "
                       + (nan20.Count > 0 ? string.Join(" ", nan20.ToArray()) : "yok") + " (acilisa bagli ozellikler haric)";
            Olay(m);
            if (sorun) EkranaYaz(m);
        }

        // 10:00 puan dagilimi ve golge hazirlik freni (gunde bir kez; davranis degismez)
        private void PuanDagilimi()
        {
            var pl = _hisse.Values.Where(z => z.Puanlandi && !double.IsNaN(z.PuanDegme)).ToList();
            int aday = _hisse.Values.Count(z => z.Aday), kuy = _hisse.Values.Count(z => z.Kuyruk), erk = _hisse.Values.Count(z => z.Erken);
            Olay("Puan dagilimi: aday " + aday + " (kuyruk " + kuy + ", erken " + erk + "), puanlanan " + pl.Count + ", puan_degme ort "
                 + (pl.Count > 0 ? F(Math.Round(pl.Average(z => z.PuanDegme), 4)) + ", en buyuk " + F(Math.Round(pl.Max(z => z.PuanDegme), 4)) : "-")
                 + ", tavan farki " + _tavanFarkSay + " hisse");
            var neden = new List<string>();
            if (_hzEksik > 0) neden.Add("eksik ozellik " + _hzEksik + " (" + _hzEksikAd + ")");
            if (_hzNan50 > 2) neden.Add("NaN orani %50'yi asan ozellik " + _hzNan50);
            if (aday > 35) neden.Add("aday sayisi " + aday + " > 35");
            if (neden.Count == 0) return;
            string a = string.Join("; ", neden.ToArray());
            Olay("GOLGE HazirlikKontrol: bugun giris olmazdi (" + a + ")");
            GolgeYaz(null, null, "HAZIRLIK", "TETIK", double.NaN, -1, double.NaN, double.NaN, a);
        }

        // Erken emir aninda (supurmeden once) bu turun duvari ve uzakligi: sinyal ile emir arasinda duvar eridiyse ya da fiyat
        // uzaklastiysa gercek emirde gonderilmezdi (Faz 2: emirden hemen once duvar kontrolu, F8)
        private string UyumEmirAni(Hisse h, int lot)
        {
            double emirTL = lot * h.Tavan;
            var l = new List<string>();
            if (DuvarMinKat > 0 && h.Duvar < DuvarMinKat * emirTL)
                l.Add("duvar tur arasinda eridi (" + TL(h.Duvar) + " < " + DuvarMinKat + " x emir " + TL(emirTL) + ", sinyalde " + TL(h.SinyalDuvar) + ")");
            if (h.Son > 0)
            {
                double uz = (h.Tavan - h.Son) / h.Tavan * 1000;
                if (uz > ErkenUzaklikBinde) l.Add("uzaklik %" + F(Math.Round(uz / 10, 2)) + " > %" + F(ErkenUzaklikBinde / 10.0));
            }
            return string.Join(" / ", l.ToArray());
        }

        private void PuanHisse(Hisse h) { PuanHisse(h, true); }

        // adayOlabilir = false (v1.17 gec acilis golgesi): puan hesaplanir ve yazilir ama hisse aday olmaz
        private void PuanHisse(Hisse h, bool adayOlabilir)
        {
            if (!_hazirlikVar || h.Puanlandi || h.H == null || h.Baz <= 0 || h.Tavan <= 0 || !h.AcilisVar) return;
            if (_puanSatir.Length == 0) return;   // genel ozellikler henuz hesaplanmadi
            h.Puanlandi = true;
            var hz = h.H;
            var x = (double[])hz.X.Clone();
            Ata(x, "acilis", Math.Log(h.Acilis / h.Baz));
            Ata(x, "acilis_mesafe", Math.Log(h.Tavan / h.Acilis));
            Ata(x, "m_acilis_tavan", _mAcilisTavan);
            Ata(x, "m_xu100_acilis", _xu100Acilis);
            Ata(x, "m_xutum_acilis", _xutumAcilis);
            if (Math.Abs(h.Baz - hz.Baz) > 1e-6) Ata(x, "fiyat", Math.Log(h.Baz));
            if (hz.OncekiKapanis > 0 && h.Baz < hz.OncekiKapanis * 0.9995) Ata(x, "temettu_gunu", 1);
            h.PuanDegme = Tahmin(_mDegme, x);
            h.PuanYak1 = Tahmin(_mYak1, x);
            double acg = h.Acilis / h.Baz - 1;
            bool temel = !h.TavandaActi && acg > MinAcilisBinde / 1000.0;
            h.Kuyruk = temel && h.PuanDegme >= PuanKuyrukYuzde / 100.0;
            h.Erken = temel && h.PuanYak1 >= PuanErkenYuzde / 100.0;
            // v1.31: yalniz erken aday + puan_degme alt esigin ustunde -> golge (mod 1: kuyruk adayi)
            h.KuyrukAlt = h.Erken && !h.Kuyruk && h.PuanDegme >= KuyrukErkenAltYuzde / 100.0;
            if (h.KuyrukAlt && KuyrukErkenAltModu == 1) h.Kuyruk = true;
            if (!adayOlabilir) { h.GolgeGecAday = h.Kuyruk || h.Erken; h.Kuyruk = h.Erken = false; }
            h.Aday = h.Kuyruk || h.Erken;
            _puanSatir.Append(h.Sembol).Append(';').Append(F(h.Baz)).Append(';').Append(F(h.Tavan)).Append(';').Append(F(h.Acilis))
                .Append(';').Append(F(Math.Round(acg * 100, 3))).Append(';').Append(h.TavandaActi ? 1 : 0).Append(';').Append(h.AcilisSeansindaIslem ? 1 : 0)
                .Append(';').Append(F(Math.Round(h.PuanDegme, 4))).Append(';').Append(F(Math.Round(h.PuanYak1, 4)))
                .Append(';').Append(h.Kuyruk ? 1 : 0).Append(';').Append(h.Erken ? 1 : 0).Append('\n');
            if (!h.AcilisSeansindaIslem)
            {
                PuanYaz();
                if (h.Aday) Olay("Gec acilan aday: " + h.Sembol + " puan_degme " + F(Math.Round(h.PuanDegme, 3)) + ", puan_yak1 " + F(Math.Round(h.PuanYak1, 3)));
            }
        }

        private void Ata(double[] x, string ad, double v)
        {
            int i = _ozellik.IndexOf(ad);
            if (i >= 0) x[i] = v;
        }

        private void PuanYaz()
        {
            try { File.WriteAllText(Path.Combine(GunKlasoru(), "puanlar.csv"), _puanSatir.ToString(), new UTF8Encoding(false)); }
            catch (Exception e) { Olay("puanlar.csv yazma hata: " + e.Message); }
        }

        // ------------------------------------------------------------------ seans ici

        private void SeansIci(DateTime tr)
        {
            try { AkisNabzi(tr); } catch (Exception e) { IstisnaYaz("AkisNabzi", e); }   // v1.24
            var izle = new HashSet<string>();
            foreach (var h in _hisse.Values) if (h.Aday && h.AcilisVar) izle.Add(h.Sembol);
            foreach (var p in _poz) if (p.Durum != "kapandi") izle.Add(p.Sembol);
            int okunan = 0, okunamayan = 0;
            foreach (var s in izle)
            {
                try
                {
                    var h = HisseAl(s);
                    if (h.Tavan <= 0) { h.Tavan = Veri(s, SymbolUpdateField.LimitUp); if (h.Tavan <= 0) continue; }
                    DefterOku(h);
                    if (h.DefterOk) okunan++; else okunamayan++;
                    if (!h.DefterOk) continue;   // derinlik okunamadi: kilit/dolum karari verme
                    GolgeOnayBak(h);
                    KuyrukIlerlet(h, tr);
                    // v1.20: kuyruk izi ve golge kurallar yalniz kayit yazar; istisnalari asagidaki karar adimlarini atlatmasin
                    try { KuyrukIzi(h, tr); } catch (Exception e) { IstisnaYaz("KuyrukIzi " + s, e); }
                    try { ErimeCikisBak(h, tr); } catch (Exception e) { IstisnaYaz("ErimeCikisBak " + s, e); }
                    try { KuyrukIptalGolge(h, tr); } catch (Exception e) { IstisnaYaz("KuyrukIptalGolge " + s, e); }
                    FelaketStopBak(h, tr);
                    if (h.Bekleyen != 0) BekleyeniUygula(h, tr);
                    else if (h.Aday && !h.BugunGirdi && tr.TimeOfDay < _surekliBitis.Subtract(new TimeSpan(0, 30, 0))) SinyalBak(h, tr);
                    h.OncekiKilit = h.Kilit; h.OncekiAlisTavanda = Math.Abs(h.AlisFiyat - h.Tavan) < 1e-9; h.OncekiAlisLot = h.AlisLot;
                }
                catch (Exception e) { IstisnaYaz("SeansIci " + s, e); }
            }
            // v1.14: izlenen hicbir hissenin derinligi 5 dk okunamazsa uyar (seans beklenenden erken bitmis olabilir)
            if (okunan == 0 && okunamayan > 0)
            {
                if (_bosDefterBas == DateTime.MinValue) _bosDefterBas = tr;
                else if (!_bosDefterLog && (tr - _bosDefterBas).TotalMinutes >= 5)
                {
                    _bosDefterLog = true;
                    Olay("UYARI: " + _bosDefterBas.ToString("HH:mm", CultureInfo.InvariantCulture) + "'dan beri izlenen " + okunamayan
                         + " hissenin hicbirinin derinligi okunamiyor: seans erken bitmis olabilir (yarim gun? robot\\yarim_gunler.txt) ya da veri kesintisi.");
                }
            }
            else if (okunan > 0) _bosDefterBas = DateTime.MinValue;
            if (okunan > 0) { try { BosDefterBak(izle, tr); } catch (Exception e) { IstisnaYaz("BosDefterBak", e); } }   // v1.24
            if (_tik % 20 == 0) { try { GunlukZararBak(); } catch (Exception e) { IstisnaYaz("GunlukZararBak", e); } }
            if (_tik % 20 == 0) { try { GirisFreniBak(); } catch (Exception e) { IstisnaYaz("GirisFreniBak", e); } }   // v1.28
        }

        // ------------------------------------------------------------------ risk (v1.7)

        private string DurYolu() { return Path.Combine(KlasorYolu, "robot", "DUR"); }

        // Acik pozisyonlarin tutari + bekleyen emirlerin tavandan tutari
        private double AcikMaruziyet()
        {
            double t = 0;
            foreach (var p in _poz) if (p.Durum != "kapandi") t += p.Tutar + p.EmirKalan * p.Tavan;
            return t;
        }

        // Bugun kapanan pozisyonlarin ve acik pozisyonlarin (son fiyatla) maliyete gore kar/zarari, maliyetsiz
        private double GunKZ()
        {
            double kz = 0;
            foreach (var p in _poz)
            {
                if (p.Dolan <= 0) continue;
                if (p.Durum == "kapandi")
                {
                    if (p.CikisTarih == _gun && !double.IsNaN(p.CikisFiyat)) kz += p.CikisFiyat * p.Dolan - p.Tutar;
                }
                else
                {
                    double son = Veri(p.Sembol, SymbolUpdateField.Last);
                    if (son > 0) kz += son * p.Dolan - p.Tutar;
                }
            }
            return kz;
        }

        private void GunlukZararBak()
        {
            if (GunlukZararLimitTL <= 0 || _golgeZararLog) return;
            double kz = GunKZ();
            if (kz > -GunlukZararLimitTL) return;
            _golgeZararLog = true;
            if (RiskModu == 1) { _zararDur = true; Olay("RISK: gunluk zarar " + TL(kz) + " <= -" + TL(GunlukZararLimitTL) + ": bugun yeni giris yok."); }
            else Olay("GOLGE GunlukZarar: gunluk zarar " + TL(kz) + " <= -" + TL(GunlukZararLimitTL) + "; RiskModu=1 olsaydi bugun bundan sonra yeni giris olmazdi.");
        }

        // v1.28 (K2.9): 20 turda bir. Gunluk zarar ya da XU100 dususu gunun geri kalaninda freni kurar (ilk tetikte bir satir).
        private void GirisFreniBak()
        {
            if (_frenNeden.Length > 0) return;
            string neden = "";
            if (GunlukZararLimitTL > 0)
            {
                double kz = GunKZ();
                if (kz <= -GunlukZararLimitTL) neden = "gunluk zarar " + TL(kz) + " <= -" + TL(GunlukZararLimitTL);
            }
            double xu = Veri("XU100", SymbolUpdateField.Last), deg = double.NaN;
            if (xu > 0 && _xu100Onceki > 0) deg = xu / _xu100Onceki - 1;
            if (EndeksFrenBinde > 0)
            {
                if (double.IsNaN(_xu100Onceki) || _xu100Onceki <= 0)
                {
                    if (!_endeksFrenYokLog) { _endeksFrenYokLog = true; Olay("Giris freni: endeks freni kullanilamiyor (hazirlikta xu100_onceki_kapanis yok)"); }
                }
                else if (!double.IsNaN(deg) && deg <= -EndeksFrenBinde / 1000.0)
                    neden += (neden.Length > 0 ? ", " : "") + "XU100 %" + F(Math.Round(deg * 100, 2)) + " <= -%" + F(EndeksFrenBinde / 10.0);
            }
            if (neden.Length == 0) return;
            _frenNeden = neden;
            Olay((GirisFreniModu == 1 ? "RISK GirisFreni basladi: " : "GOLGE GirisFreni basladi: ") + "neden " + neden + ", XU100 "
                 + (double.IsNaN(deg) ? "?" : "%" + F(Math.Round(deg * 100, 2)))
                 + (GirisFreniModu == 1 ? "; bugun bundan sonra yeni giris yok." : "; GirisFreniModu=1 olsaydi bugun bundan sonra yeni giris olmazdi."));
        }

        private void FelaketStopBak(Hisse h, DateTime tr)
        {
            if (FelaketStopYuzde <= 0 || h.Son <= 0) return;
            foreach (var p in _poz.Where(x => x.Sembol == h.Sembol && x.Durum != "kapandi" && x.Dolan > 0).ToList())
            {
                double ort = p.Tutar / p.Dolan;
                if (h.Son > ort * (1 - FelaketStopYuzde / 100.0)) continue;
                double fiyat = h.AlisFiyat > 0 ? h.AlisFiyat : h.Son;   // satis en iyi alistan
                string m = p.Sembol + " (" + p.Id + ", " + p.Durum + ") son " + F(h.Son) + " ort. maliyetin %" + F(Math.Round((1 - h.Son / ort) * 100, 2))
                           + " altinda (sinir %" + FelaketStopYuzde + "), en iyi alis " + F(h.AlisFiyat);
                if (RiskModu == 1)
                {
                    if (p.EmirKalan > 0) { SanalEmirYaz(p, "IPTAL", "felaket stopu: dolmayan " + p.EmirKalan + " lot iptal", p.Tavan, p.EmirKalan); p.EmirKalan = 0; }
                    Olay("RISK felaket stopu: " + m);
                    Kapat(p, tr, fiyat, "felaket stopu %" + FelaketStopYuzde + " (en iyi alistan)");
                    PozisyonlariYaz();
                }
                else if (!p.GolgeStop)
                {
                    p.GolgeStop = true;
                    Olay("GOLGE FelaketStop: " + m + "; RiskModu=1 olsaydi " + F(fiyat) + "'den satilirdi, en iyi alista " + (long)h.AlisLot
                         + " lot (pozisyon " + p.Dolan + " lot).");
                }
            }
        }

        // v1.3: OnayTur=1 iken tek goruntuyle verilen kararin bir sonraki tutarli goruntude dogrulanip dogrulanmadigi
        private void GolgeOnayBak(Hisse h)
        {
            if (h.GolgeKilit)
            {
                h.GolgeKilit = false;
                Olay("GOLGE OnayTur: " + h.Sembol + " kuyruk girisi tek kilit goruntusuyle yapildi; sonraki goruntude kilit "
                     + (h.Kilit ? "devam ediyor" : "YOK (OnayTur=2 olsaydi o turda girilmezdi)"));
            }
            if (h.GolgeBozuk)
            {
                h.GolgeBozuk = false;
                bool tavanda = h.AlisFiyat > 0 && Math.Abs(h.AlisFiyat - h.Tavan) < 1e-9;
                Olay("GOLGE OnayTur: " + h.Sembol + " kalan kuyruk emri tek bozulma goruntusuyle dolmus sayildi; sonraki goruntude en iyi alis "
                     + (tavanda ? "YENIDEN TAVANDA (OnayTur=2 olsaydi o turda dolmus sayilmazdi)" : "tavanin altinda (bozulma teyitli)"));
            }
        }

        private void DefterOku(Hisse h)
        {
            h.DefterOk = false;
            MarketDepth d = null;
            try { d = GetMarketDepth(h.Sembol); } catch { }
            if (d == null) return;
            // Veri akisi derinlik listelerini ayni anda degistirebiliyor: once kopyala, kopyayi gez.
            // v1.3: kopya alinamazsa ya da tutarsizsa (null satir, sirasiz fiyat, fiyat <= 0) defter okunamadi sayilir;
            // satis tarafi okunamadi diye defter kilitli sayilmaz.
            var alislar = Kopya(d.BidRows);
            var satislar = Kopya(d.AskRows);
            if (alislar == null || satislar == null) { _kopyaHata++; return; }
            List<double> aF, aL, sF, sL;
            if (!KademeDogrula(alislar, true, out aF, out aL) || !KademeDogrula(satislar, false, out sF, out sL)) { _defterHata++; return; }
            if (aF.Count == 0 && sF.Count == 0)   // bos defter (seans arasi/durdurma): bu turu atla
            {
                if (h.BosBas == DateTime.MinValue) h.BosBas = TrSimdi();   // v1.24
                return;
            }
            // v1.24 (K2.5): capraz defter (en iyi alis >= en iyi satis: toplama ya da yirtik goruntu) yalniz sayilir; DefterOk degismez
            if (aF.Count > 0 && sF.Count > 0 && aF[0] >= sF[0])
            {
                _caprazDefter++; h.CaprazSay++;
                if (h.CaprazSay <= 3) Olay("GOLGE CaprazDefter: " + h.Sembol + " alis " + F(aF[0]) + " >= satis " + F(sF[0]) + " (toplama ya da yirtik goruntu)");
            }
            double son = Veri(h.Sembol, SymbolUpdateField.Last);
            double alisF = aF.Count > 0 ? aF[0] : 0, alisL = aF.Count > 0 ? aL[0] : 0, duvar = 0;
            for (int i = 0; i < sF.Count; i++) if (sF[i] <= h.Tavan + 1e-9) duvar += sF[i] * sL[i];
            bool satisBos = sF.Count == 0;
            h.DefterOk = true;
            h.BosBas = DateTime.MinValue; h.BosLog = false;   // v1.24
            h.SonGecerliZaman = TrSimdi();
            h.Son = son; h.AlisFiyat = alisF; h.AlisLot = alisL; h.Duvar = duvar;
            h.SatisF = sF; h.SatisL = sL;
            h.Kilit = satisBos && alisF >= h.Tavan - 1e-9;
            if (h.Kilit && son > 0 && son < h.Tavan - 0.5 * Adim(h.Tavan)) _supheliKilit++;   // kilitli gorunuyor ama son islem tavanin altinda
            h.KilitSayac = h.Kilit ? h.KilitSayac + 1 : 0;
            h.BozukSayac = (alisF > 0 && Math.Abs(alisF - h.Tavan) < 1e-9) ? 0 : h.BozukSayac + 1;
            if (son > 0)
            {
                var simdi = TrSimdi();
                h.Gecmis.Add(new FiyatAn { T = simdi, P = son });
                var sinir = simdi.AddSeconds(-(ErkenSaniye + 15));
                int k = 0;
                while (k < h.Gecmis.Count && h.Gecmis[k].T < sinir) k++;
                if (k > 0) h.Gecmis.RemoveRange(0, k);
            }
        }

        // v1.3: derinlik kopyasini dogrular ve fiyat/lotu satir basina bir kez okur. Null satir, fiyat <= 0, negatif lot ya da
        // sira bozuklugu (alista artan, satista azalan fiyat) varsa goruntu yirtik sayilir. Bos (0/0) satirlar atlanir.
        private static bool KademeDogrula(MarketDepthRow[] satirlar, bool alis, out List<double> fiyat, out List<double> lot)
        {
            fiyat = new List<double>(); lot = new List<double>();
            foreach (var r in satirlar)
            {
                if (r == null) return false;
                double p = (double)r.Price, z = (double)r.Size;
                if (p == 0 && z == 0) continue;
                if (p <= 0 || z < 0) return false;
                if (fiyat.Count > 0)
                {
                    double onceki = fiyat[fiyat.Count - 1];
                    if (alis ? p > onceki + 1e-9 : p < onceki - 1e-9) return false;
                }
                fiyat.Add(p); lot.Add(z);
            }
            return true;
        }

        private void SinyalBak(Hisse h, DateTime tr)
        {
            // v1.31 golge: yalniz erken aday hisse erken sinyal olusmadan kilitlendi (mod 0'da kuyruga girilmez, yalniz kayit)
            if (h.KuyrukAlt && KuyrukErkenAltModu == 0 && h.Kilit && !h.KuyrukAltLog && h.KilitSayac >= OnayTur)
            {
                h.KuyrukAltLog = true;
                try
                {
                    int glot = h.Tavan > 0 ? (int)Math.Floor(PozisyonTL / h.Tavan) : 0;
                    Olay("GOLGE KuyrukErkenAlt: " + h.Sembol + " erken sinyal olusmadan kilitlendi (puan_degme " + F(Math.Round(h.PuanDegme, 3))
                         + ", puan_yak1 " + F(Math.Round(h.PuanYak1, 3)) + ", tavanda alis " + (long)h.AlisLot + " lot); KuyrukErkenAltModu=1 olsaydi "
                         + glot + " lot ile kuyruga girerdik.");
                    GolgeYaz(null, h, "KUYRUK_ALT", "TETIK", h.Tavan, glot, double.NaN, double.NaN, "onde " + (long)h.AlisLot + " lot");
                }
                catch (Exception e) { IstisnaYaz("KuyrukAltGolge " + h.Sembol, e); }
            }
            if (h.Kuyruk && h.Kilit)
            {
                if (h.KilitSayac < OnayTur) return;   // v1.3: kilit OnayTur ardisik goruntuyle onaylanir
                // v1.29 (K2.10): en az kilit suresi ve acilis bolgesi (ikisi de 0 = bugunku davranis)
                if (MinKilitSn > 0 && (!h.KilitAktif || h.KilitBas == DateTime.MinValue || (tr - h.KilitBas).TotalSeconds < MinKilitSn)) return;
                if (KuyrukAcilisSaniye > 0 && tr < tr.Date.Add(new TimeSpan(10, 0, 0)).AddSeconds(KuyrukAcilisSaniye)) return;
                if (h.KilitSayac == 1) h.GolgeKilit = true;
                h.Bekleyen = 2;
                GirisDefterYaz(h, "", "kuyruk", "SINYAL", double.NaN, DateTime.MinValue);
                return;
            }
            if (!h.Erken || h.Kilit || h.Son <= 0) return;
            double once = double.NaN;
            DateTime onceT = DateTime.MinValue;
            var esik = tr.AddSeconds(-ErkenSaniye);
            foreach (var a in h.Gecmis) { if (a.T <= esik) { once = a.P; onceT = a.T; } else break; }
            if (double.IsNaN(once)) return;
            if (ErkenAcilisSaniye > 0 && onceT < tr.Date.Add(new TimeSpan(10, 0, 0)).AddSeconds(ErkenAcilisSaniye)) return;   // v1.5
            double uz = (h.Tavan - h.Son) / h.Tavan * 1000, hiz = (h.Son - once) / h.Tavan * 1000;
            if (uz > ErkenUzaklikBinde || hiz < ErkenHizBinde || h.Duvar > DuvarMaksBinTL * 1000.0) return;
            double emirTL = Math.Floor(PozisyonTL / h.Tavan) * h.Tavan;
            if (DuvarMinKat > 0 && h.Duvar < DuvarMinKat * emirTL)
            {
                if (!h.UyumLog)
                    Olay(h.Sembol + " erken sinyal uyum kurali yuzunden atlandi: duvar " + TL(h.Duvar) + " < " + DuvarMinKat + " x emir " + TL(emirTL)
                         + " (emrimiz tavani tek basina kilitleyebilirdi). Sonraki sinyaller beklenecek.");
                h.UyumLog = true;
                return;
            }
            h.Bekleyen = 1; h.SinyalUz = uz / 10; h.SinyalHiz = hiz / 10; h.SinyalDuvar = h.Duvar;
            // v1.5 golge: onceki fiyat surekli seansin ilk 5 sn'sinden (acilis seansi fiyati) ya da tavanin %5'inden uzak
            // (TavanKayit o an kaydetmiyordu, aksam simulatoru bu sinyali uretemez)
            h.SinyalOnce = once; h.SinyalOnceT = onceT;
            h.SinyalAcilisBolgesi = onceT < tr.Date.Add(new TimeSpan(10, 0, 5));
            h.SinyalKapsamDisi = once < h.Tavan * 0.95;
            if (h.SinyalAcilisBolgesi)
                Olay("GOLGE ErkenAcilis: " + h.Sembol + " erken sinyalinde onceki fiyat (" + F(once) + ", " + onceT.ToString("HH:mm:ss.fff", CultureInfo.InvariantCulture)
                     + ") acilis seansi fiyati; ErkenAcilisSaniye > 0 olsaydi bu sinyal olmazdi.");
            if (h.SinyalKapsamDisi)
                Olay("GOLGE Kapsam: " + h.Sembol + " " + ErkenSaniye + " sn once fiyat tavanin %5'inden uzakti (" + F(once) + " < " + F(Math.Round(h.Tavan * 0.95, 4))
                     + "): TavanKayit kaydi yok, aksam simulatoru bu sinyali uretemez.");
            GirisDefterYaz(h, "", "erken", "SINYAL", once, onceT);
        }

        // Sinyalden bir tur (~0,5 sn) sonra sanal emri o anki defterle isler (simulatordeki gecikme)
        private void BekleyeniUygula(Hisse h, DateTime tr)
        {
            int tur = h.Bekleyen;
            h.Bekleyen = 0;
            int lot = (int)Math.Floor(PozisyonTL / h.Tavan);
            if (lot <= 0) return;
            int acik = _poz.Count(p => p.Durum != "kapandi");
            if (_gunlukGiris >= GunlukMaks) { Olay(h.Sembol + " sinyal: gunluk " + GunlukMaks + " giris siniri doldu, girilmedi"); h.BugunGirdi = true; return; }
            if (acik >= AcikMaks) { Olay(h.Sembol + " sinyal: ayni anda " + AcikMaks + " acik siniri doldu, girilmedi"); h.BugunGirdi = true; return; }
            // v1.7: acil durdurma dosyasi (C:\TavanData\robot\DUR) ve risk sinirlari
            if (File.Exists(DurYolu()))
            {
                if (!_durLog) Olay("DUR dosyasi var: yeni sanal giris yapilmiyor (dosya silinince devam eder).");
                _durLog = true;
                Olay(h.Sembol + " sinyal: DUR dosyasi var, girilmedi"); h.BugunGirdi = true; return;
            }
            if (_zararDur) { Olay(h.Sembol + " sinyal: gunluk zarar siniri asildi, girilmedi"); h.BugunGirdi = true; return; }
            if (_paramHata) { Olay(h.Sembol + " sinyal: parametre hatasi (" + _paramHataMetin + "), girilmedi"); h.BugunGirdi = true; return; }   // v1.25
            if (_veriKaybi) { Olay(h.Sembol + " sinyal: veri kaybi (son_durum.txt kimlikleri pozisyonlar.csv'de yok), girilmedi"); h.BugunGirdi = true; return; }   // v1.26
            var eldeki = _poz.Where(x => x.Sembol == h.Sembol && x.Durum != "kapandi" && x.Tarih != _gun).ToList();
            if (eldeki.Count > 0)
            {
                string ek = string.Join(", ", eldeki.Select(x => x.Id + " " + x.Durum));
                if (AyniHisseAcikkenGiris == 0) { Olay(h.Sembol + " sinyal: ayni hissede acik pozisyon var (" + ek + "), girilmedi"); h.BugunGirdi = true; return; }
                Olay("GOLGE AyniHisse: " + h.Sembol + " elde acik pozisyon varken yeni giris (" + ek + "); AyniHisseAcikkenGiris=0 olsaydi girilmezdi.");
            }
            double maruz = AcikMaruziyet(), yeniTL = lot * h.Tavan;
            if (ToplamMaruziyetMaksTL > 0 && maruz + yeniTL > ToplamMaruziyetMaksTL)
            {
                if (RiskModu == 1) { Olay(h.Sembol + " sinyal: toplam maruziyet " + TL(maruz) + " + " + TL(yeniTL) + " > " + TL(ToplamMaruziyetMaksTL) + ", girilmedi"); h.BugunGirdi = true; return; }
                Olay("GOLGE Maruziyet: " + h.Sembol + " girisiyle toplam maruziyet " + TL(maruz + yeniTL) + " > " + TL(ToplamMaruziyetMaksTL) + "; RiskModu=1 olsaydi girilmezdi.");
            }
            // v1.28 (K2.9): yalniz yeni giris freni. (i) gunluk zarar ve (iii) endeks GirisFreniBak'ta gunun geri kalani icin kurulur,
            // (ii) maruziyet emir aninda. RiskModu=1 (i) ve (ii)'yi zaten yukarida uyguluyor (mevcut davranis).
            string fren = _frenNeden;
            if (ToplamMaruziyetMaksTL > 0 && maruz + yeniTL > ToplamMaruziyetMaksTL)
                fren += (fren.Length > 0 ? ", " : "") + "maruziyet " + TL(maruz + yeniTL) + " > " + TL(ToplamMaruziyetMaksTL);
            if (fren.Length > 0 && GirisFreniModu == 1) { Olay(h.Sembol + " sinyal: giris freni (" + fren + "), girilmedi"); h.BugunGirdi = true; return; }
            // v1.32: emir aninda uyum/uzaklik (UyumEmirAniModu = 1). Girilmez, BugunGirdi kurulmaz: sonraki sinyaller beklenir.
            if (tur == 1 && UyumEmirAniModu == 1)
            {
                string u = "";
                try { u = UyumEmirAni(h, lot); } catch (Exception) { u = ""; }
                double kal = lot; bool alinir = false;
                if (h.SatisF != null)
                    for (int i = 0; i < h.SatisF.Count; i++)
                    {
                        if (h.SatisF[i] > h.Tavan + 1e-9 || kal <= 0) break;
                        double al = Math.Min(kal, h.SatisL[i]);
                        if (al > 0) alinir = true;
                        kal -= al;
                    }
                if (kal > 0 && alinir) u += (u.Length > 0 ? " / " : "") + "emrimiz duvarin tamamini alirdi";
                if (u.Length > 0)
                {
                    Olay(h.Sembol + " erken sinyal emir aninda girilmedi (UyumEmirAniModu=1): " + u + ". Sonraki sinyaller beklenecek.");
                    return;
                }
            }
            var p2 = new Poz
            {
                Id = _gun + "-" + (_gunlukGiris + 1).ToString("00"), Tarih = _gun, Bacak = tur == 1 ? "erken" : "kuyruk",
                Sembol = h.Sembol, GirisSaat = tr.ToString("HH:mm:ss", CultureInfo.InvariantCulture), Lot = lot, Tavan = h.Tavan,
                AdvTL = h.H != null ? h.H.AdvTL : double.NaN, Durum = "kuyrukta", DurumTarihi = _gun, Not = ""
            };
            bool tavanda = Math.Abs(h.AlisFiyat - h.Tavan) < 1e-9;
            string uyumGolge = "";   // v1.27 (K2.8): emir anindaki duvar / uzaklik (yalniz golge)
            if (tur == 1)
            {
                try { uyumGolge = UyumEmirAni(h, lot); } catch (Exception) { uyumGolge = ""; }
                // satis kademelerini tavana kadar supur
                // v1.3: bu turun dogrulanmis satis goruntusu kullanilir (yeniden okuma null donerse emrin hepsi kuyruga dusuyordu)
                double kalan = lot, tutar = 0;
                if (h.SatisF != null)
                    for (int i = 0; i < h.SatisF.Count; i++)
                    {
                        double pr = h.SatisF[i];
                        if (pr > h.Tavan + 1e-9 || kalan <= 0) break;
                        double al = Math.Min(kalan, h.SatisL[i]);
                        tutar += al * pr; kalan -= al;
                    }
                p2.Dolan = lot - (int)kalan; p2.Tutar = tutar; p2.EmirKalan = (int)kalan;
                p2.Kilitledik = kalan > 0 && p2.Dolan > 0;
                p2.Onumuzde = tavanda ? h.AlisLot : 0;
                p2.Not = "uz %" + F(Math.Round(h.SinyalUz, 2)) + " hiz %" + F(Math.Round(h.SinyalHiz, 2)) + " duvar " + TL(h.SinyalDuvar)
                         + (p2.Kilitledik ? " | emrimiz duvarin tamamini aldi (gercekte girilmezdi)" : "")
                         + (h.SinyalAcilisBolgesi ? " | GOLGE acilis bolgesi" : "") + (h.SinyalKapsamDisi ? " | GOLGE simulator kapsami disi" : "");
                SanalEmirYaz(p2, "ALIS", "erken: " + p2.Dolan + " lot supuruldu, ort " + F(Math.Round(p2.Dolan > 0 ? tutar / p2.Dolan : 0, 4))
                     + (kalan > 0 ? ", " + (int)kalan + " lot kuyrukta (onde " + (int)p2.Onumuzde + ")" : ""), p2.Dolan > 0 ? tutar / p2.Dolan : h.Tavan, p2.Dolan);
            }
            else
            {
                p2.EmirKalan = lot; p2.Onumuzde = tavanda ? h.AlisLot : 0;
                SanalEmirYaz(p2, "ALIS", "kuyruk: tavandan " + lot + " lot, onde " + (int)p2.Onumuzde + " lot", h.Tavan, 0);
            }
            p2.EmirKalanK = p2.EmirKalan; p2.OnumuzdeK = p2.Onumuzde;   // v1.10
            p2.OndeGiris = p2.Onumuzde;                                  // v1.20: bozulma DOLUM aciklamasi icin
            GirisDefterYaz(h, p2.Id, p2.Bacak, "UYGULA", tur == 1 ? h.SinyalOnce : double.NaN, tur == 1 ? h.SinyalOnceT : DateTime.MinValue);
            DurumYap(p2, p2.EmirKalan > 0 ? "kuyrukta" : "acik");
            _poz.Add(p2);
            _gunlukGiris++;
            h.BugunGirdi = true;
            if (_veriDonuk)   // v1.24 (K2.5): yalniz golge
            {
                try
                {
                    Olay("GOLGE VeriDonuk: " + h.Sembol + " (" + p2.Id + ") donuk veriyle giris (son akis " + _akisSonDegisim.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + "); fren olsaydi girilmezdi");
                    GolgeYaz(p2, h, "VERI_DONUK", "TETIK", double.NaN, p2.Lot, double.NaN, double.NaN, "donuk veriyle giris");
                }
                catch (Exception e) { IstisnaYaz("GolgeVeriDonuk", e); }
            }
            if (tur == 2) { try { KuyrukGirisGolge(p2, h, tr); } catch (Exception e) { IstisnaYaz("KuyrukGirisGolge", e); } }   // v1.29 (K2.10)
            if (fren.Length > 0)   // v1.28 (K2.9): mod 0, girildi; sonucu id ile birlestirilir
            {
                try
                {
                    Olay("GOLGE GirisFreni: " + h.Sembol + " (" + p2.Id + ") girildi; GirisFreniModu=1 olsaydi girilmezdi (" + fren + ")");
                    GolgeYaz(p2, h, "GIRIS_FRENI", "TETIK", double.NaN, p2.Lot, double.NaN, double.NaN, fren);
                }
                catch (Exception e) { IstisnaYaz("GolgeGirisFreni", e); }
            }
            if (uyumGolge.Length > 0 || p2.Kilitledik)   // v1.27 (K2.8)
            {
                try
                {
                    string a = uyumGolge + (p2.Kilitledik ? (uyumGolge.Length > 0 ? " | " : "") + "emrimiz duvarin tamamini aldi (Kilitledik)" : "");
                    Olay("GOLGE UyumEmirAni: " + h.Sembol + " (" + p2.Id + ") " + a + "; gercek emirde gonderilmezdi");
                    GolgeYaz(p2, h, "UYUM_EMIR_ANI", "TETIK", double.NaN, p2.Lot, double.NaN, double.NaN, a);
                }
                catch (Exception e) { IstisnaYaz("GolgeUyumEmirAni", e); }
            }
            PozisyonlariYaz();
        }

        // Bekleyen kuyruk emirleri: kilitliyken gecen adet once ondekileri eritir; iptaller orantili;
        // en iyi alis tavanin altina inerse kalan emir dolmus sayilir.
        // v1.10: paralel kotumser model (golge): iptaller once arkamizdaki lotlardan dusulur. Sonuc yalniz loglanir ve
        // kuyruk_durumu.csv'de tutulur; pozisyon/dolum iyimser (simulatorle ayni) modelden gelir.
        private void KuyrukIlerlet(Hisse h, DateTime tr)
        {
            double top = Veri(h.Sembol, SymbolUpdateField.TotalSize);
            double dv = h.OncekiToplam >= 0 && top >= h.OncekiToplam ? top - h.OncekiToplam : 0;
            h.OncekiToplam = top;
            h.SonDv = dv;   // v1.20: kuyruk izi icin (yalniz kayit)
            bool tavanda = Math.Abs(h.AlisFiyat - h.Tavan) < 1e-9 && h.AlisFiyat > 0;
            foreach (var p in _poz.Where(x => x.Sembol == h.Sembol && x.Tarih == _gun && (x.EmirKalan > 0 || x.EmirKalanK > 0) && x.Durum != "kapandi").ToList())
            {
                if (double.IsNaN(p.Onumuzde) && tavanda)
                {
                    // v1.4: yeniden baslatmada kuyruk sirasi bilinmiyordu: o anki kuyrugun sonuna konur (iyimser olmayan secim)
                    p.Onumuzde = h.AlisLot;
                    Olay(p.Sembol + " (" + p.Id + ") kuyruk sirasi bilinmiyordu (yeniden baslatma): kuyrugun sonuna konuldu, onde " + (long)p.Onumuzde + " lot");
                }
                if (double.IsNaN(p.OnumuzdeK) && tavanda) p.OnumuzdeK = h.AlisLot;
                if (!tavanda)
                {
                    if (h.BozukSayac < OnayTur) continue;   // v1.3: bozulma OnayTur ardisik goruntuyle onaylanir
                    p.EmirKalanK = 0;                       // kilit bozulunca iki modelde de kalan emir dolar
                    if (p.EmirKalan <= 0) continue;
                    if (h.BozukSayac == 1) h.GolgeBozuk = true;
                    int al0 = p.EmirKalan;
                    p.Dolan += al0; p.Tutar += al0 * p.Tavan; p.EmirKalan = 0;
                    DurumYap(p, "acik");
                    SanalEmirYaz(p, "DOLUM", "kilit bozulurken kalan " + al0 + " lot doldu (onde kalan " + (long)Math.Max(0, Sifir(p.Onumuzde)) + ", en iyi alis " + F(h.AlisFiyat)
                                 + BozulmaEk(p, h, tr) + ")", p.Tavan, al0);
                    if (p.Golge.Count > 0) { try { IptalBozulmaSay(p, al0, tr); } catch (Exception e) { IstisnaYaz("IptalBozulmaSay", e); } }   // v1.22
                    PozisyonlariYaz();
                    continue;
                }
                if (double.IsNaN(p.Onumuzde) || double.IsNaN(p.OnumuzdeK)) continue;
                double satici = h.OncekiKilit ? dv : 0;
                if (satici > 0 && p.EmirKalan > 0)
                {
                    double ondeOnce = p.Onumuzde;
                    double tuk = Math.Min(p.Onumuzde, satici);
                    p.Onumuzde -= tuk;
                    double kalan = satici - tuk;
                    int al = (int)Math.Min(p.EmirKalan, Math.Floor(kalan));
                    if (al > 0)
                    {
                        p.Dolan += al; p.Tutar += al * p.Tavan; p.EmirKalan -= al;
                        foreach (var g in p.Golge) if (KuralMi(g, "IPTAL_")) g.KuyrukSonra += al;   // v1.22: iptal golgesinden sonra kuyruktan dolan
                        if (p.EmirKalan == 0) DurumYap(p, "acik");
                        // v1.10: dolum denetlenebilsin diye kuyruk muhasebesi
                        SanalEmirYaz(p, "DOLUM", "kuyruktan " + al + " lot doldu (onde_once " + (long)ondeOnce + ", islem " + (long)satici
                                     + ", onde_sonra " + (long)p.Onumuzde + ", iptalle dusulen toplam " + (long)p.IptalToplam + ", kotumser modelde kalan " + p.EmirKalanK + ")", p.Tavan, al);
                        PozisyonlariYaz();
                    }
                }
                else if (satici > 0) p.Onumuzde = Math.Max(0, p.Onumuzde - satici);
                if (satici > 0 && p.EmirKalanK > 0)
                {
                    double tukK = Math.Min(p.OnumuzdeK, satici);
                    p.OnumuzdeK -= tukK;
                    int alK = (int)Math.Min(p.EmirKalanK, Math.Floor(satici - tukK));
                    if (alK > 0)
                    {
                        p.EmirKalanK -= alK;
                        Olay("GOLGE KotumserDolum: " + p.Sembol + " (" + p.Id + ") kotumser modelde " + alK + " lot doldu, kalan " + p.EmirKalanK
                             + " (iyimser modelde kalan " + p.EmirKalan + ")");
                    }
                }
                else if (satici > 0) p.OnumuzdeK = Math.Max(0, p.OnumuzdeK - satici);
                if (h.OncekiAlisTavanda && h.OncekiAlisLot > 0)
                {
                    double iptal = h.OncekiAlisLot - h.AlisLot - satici;
                    if (iptal > 0)
                    {
                        double dus = iptal * Math.Min(1.0, p.Onumuzde / h.OncekiAlisLot);
                        p.IptalToplam += Math.Min(p.Onumuzde, dus);
                        p.Onumuzde = Math.Max(0, p.Onumuzde - dus);
                        // kotumser: iptaller once arkamizdaki lotlardan
                        double arkadaki = Math.Max(0, h.OncekiAlisLot - p.OnumuzdeK);
                        p.OnumuzdeK = Math.Max(0, p.OnumuzdeK - Math.Max(0, iptal - arkadaki));
                    }
                }
            }
        }

        private static double Sifir(double v) { return double.IsNaN(v) ? 0 : v; }

        // ------------------------------------------------------------------ kuyruk izi ve golge kurallar (v1.20+, oturum 02)

        // v1.20 (K2.1): kilit donemi, zirve kuyruk, 35 sn'lik kuyruk izi ve IZ satirlari. KuyrukIlerlet'ten sonra, yalniz tutarli
        // turda cagrilir. Kilit donemi kilitle baslar, en iyi alis tavanin altina inince biter; kilitli gorunmeyen ama alisi
        // tavanda kalan tur (yirtik/toplama goruntusu) donemi bitirmez. KilitBas bozulmada korunur, bir sonraki kilitte yenilenir.
        private void KuyrukIzi(Hisse h, DateTime tr)
        {
            if (h.SonDv > 0) h.SonIslemZaman = tr;
            if (h.SonDegisim == DateTime.MinValue || h.SonDv > 0 || Degisti(h.AlisLot, h.OncekiAlisLot)) h.SonDegisim = tr;   // v1.24
            bool alisTavanda = h.AlisFiyat > 0 && Math.Abs(h.AlisFiyat - h.Tavan) < 1e-9;
            if (h.Kilit && !h.KilitAktif)
            {
                if (h.KilitBitis != DateTime.MinValue && (tr - h.KilitBitis).TotalSeconds < 60 && IzPozVar(h))
                    IzYaz(h, "Kilit yeniden: " + h.Sembol + " (bitisten " + F(Math.Round((tr - h.KilitBitis).TotalSeconds, 1)) + " sn sonra), kuyruk " + (long)h.AlisLot);
                h.KilitAktif = true; h.KilitBas = tr; h.ZirveLot = h.AlisLot; h.KIz.Clear(); h.Iz50Log = false; h.IptalIz.Clear();
            }
            if (h.KilitAktif && h.Kilit)
            {
                if (h.AlisLot > h.ZirveLot) h.ZirveLot = h.AlisLot;
                h.KIz.Add(new KuyrukAn { T = tr, Lot = h.AlisLot, Top = h.OncekiToplam });
                var sinir = tr.AddSeconds(-35);
                int k = 0;
                while (k < h.KIz.Count && h.KIz[k].T < sinir) k++;
                if (k > 0) h.KIz.RemoveRange(0, k);
                TopluIptalIzi(h, tr);   // v1.29 (K2.10)
                if (!h.Iz50Log && h.ZirveLot > 0 && h.AlisLot <= 0.5 * h.ZirveLot && IzPozVar(h))
                {
                    h.Iz50Log = true;
                    double sp, pen, bas, eri, hz, bit;
                    bool ok = KuyrukOlcu(h, out sp, out pen, out bas, out eri, out hz, out bit);
                    IzYaz(h, "Kuyruk %50: " + h.Sembol + " zirve " + (long)h.ZirveLot + " -> " + (long)h.AlisLot + " (kilit "
                          + h.KilitBas.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + "'den beri, " + F(Math.Round((tr - h.KilitBas).TotalMinutes, 1)) + " dk), "
                          + (ok ? Fb(pen, 0) + " sn satis " + Fb(sp, 0) + " (baski " + Fb(bas, 2) + "), hiz " + Fb(hz, 1) + " lot/sn, bitis ~" + Fb(bit, 0) + " sn" : "olcu yok")
                          + "; pozisyon " + PozOzet(h));
                }
            }
            else if (h.KilitAktif && !alisTavanda)
            {
                h.KilitAktif = false;
                h.KilitSure = (tr - h.KilitBas).TotalSeconds;
                h.KilitBitis = tr;
                if (IzPozVar(h))
                    IzYaz(h, "Kuyruk bitti: " + h.Sembol + " " + tr.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + ", kilit suresi " + F(Math.Round(h.KilitSure / 60.0, 2))
                          + " dk, zirve " + (long)h.ZirveLot + ", son kilitli kuyruk " + (h.KIz.Count > 0 ? (long)h.KIz[h.KIz.Count - 1].Lot : 0L)
                          + ", simdi en iyi alis " + F(h.AlisFiyat) + " (lot " + (long)h.AlisLot + "), son " + F(h.Son) + "; pozisyon " + PozOzet(h));
                GolgeKilitBitti(h, tr);
            }
            if (h.GirisTakip > 0) GirisGolgeTakip(h, tr);   // v1.29 (K2.10)
        }

        // v1.20 (K2.1): ortak metrikler (kararlar.md "Ortak metrik tanimlari"). Yalniz kilit doneminde, iz en az 2 kayitsa.
        // satisP: son 30 sn'de (kilit daha kisaysa kilit basindan beri) TotalSize artisi (kilitliyken her islem tavandan, satici
        // yonlu); baski = satisP / kuyruk; erime = 1 - kuyruk / zirve; hiz5: son ~5 sn'de kuyrugun net azalma hizi (lot/sn,
        // islem + iptal - yeni alis; negatifse kuyruk buyuyor); bitis = kuyruk / hiz5 (hiz5 > 0 ise): butun tavan kuyrugunun bitisi.
        private bool KuyrukOlcu(Hisse h, out double satisP, out double pencere, out double baski, out double erime, out double hiz5, out double bitis)
        {
            satisP = pencere = baski = erime = hiz5 = bitis = double.NaN;
            if (h.KIz.Count < 2) return false;
            var son = h.KIz[h.KIz.Count - 1];
            KuyrukAn ilk = null, bes = null;
            foreach (var a in h.KIz)
            {
                if (ilk == null && a.T >= son.T.AddSeconds(-30)) ilk = a;
                if (a.T <= son.T.AddSeconds(-5)) bes = a;
            }
            if (ilk == null) ilk = son;
            if (bes == null) bes = h.KIz[0];
            pencere = (son.T - ilk.T).TotalSeconds;
            satisP = ilk.Top > 0 && son.Top > 0 ? Math.Max(0, son.Top - ilk.Top) : double.NaN;
            double kuyruk = son.Lot;
            baski = kuyruk > 0 && !double.IsNaN(satisP) ? satisP / kuyruk : double.NaN;
            erime = h.ZirveLot > 0 ? 1 - kuyruk / h.ZirveLot : double.NaN;
            double dt = (son.T - bes.T).TotalSeconds;
            hiz5 = dt >= 1 ? (bes.Lot - son.Lot) / dt : double.NaN;
            bitis = hiz5 > 0 ? kuyruk / hiz5 : double.NaN;
            return true;
        }

        // v1.21 (K2.2): golge erime/baski cikisi. Kilitli ve tutarli turda, bu hissede dolmus (Dolan > 0) acik / kuyrukta /
        // D+1 tavanda acti pozisyonlar icin. Her kural pozisyon basina gunde bir kez (ikisi ayri kaydedilir). Golge fiyat bugunku
        // tavan (kilit surerken tavandan satis kuyrugun onundeki alislarla hemen eslesir), golge lot min(dolan, kuyruk).
        // Mod 0: "GOLGE ErimeCikis" + golge.csv TETIK. Mod 1: yalniz yetisir ve kuyruk >= 2 x dolan ise once kalan emir iptal,
        // sonra tavandan sanal satis.
        private void ErimeCikisBak(Hisse h, DateTime tr)
        {
            if (!h.Kilit || !h.KilitAktif || (ErimeBaskiYuzde <= 0 && ErimeYuzde <= 0)) return;
            var liste = _poz.Where(x => x.Sembol == h.Sembol && x.Dolan > 0 && (x.Durum == "acik" || x.Durum == "kuyrukta" || x.Durum == "D+1 tavanda acti")).ToList();
            if (liste.Count == 0) return;
            double sp, pen, bas, eri, hz, bit;
            if (!KuyrukOlcu(h, out sp, out pen, out bas, out eri, out hz, out bit)) return;
            bool yetisir = YetisirMi(bit);
            double kuyruk = h.AlisLot;
            foreach (var p in liste)
            {
                for (int r = 0; r < 2; r++)
                {
                    if (p.Durum == "kapandi") break;
                    string kural = r == 0 ? "ERIME_BASKI" : "ERIME_ERIME";
                    bool tetik = r == 0
                        ? ErimeBaskiYuzde > 0 && !double.IsNaN(bas) && bas >= ErimeBaskiYuzde / 100.0 && pen >= 10
                        : ErimeYuzde > 0 && !double.IsNaN(eri) && eri >= ErimeYuzde / 100.0 && h.ZirveLot >= 2.0 * p.Dolan;
                    if (!tetik || GolgeBul(p, kural) != null) continue;
                    int glot = (int)Math.Min(p.Dolan, Math.Floor(kuyruk));
                    p.Golge.Add(new GolgeKayit { Kural = kural, Zaman = tr, Fiyat = h.Tavan, Lot = glot, Yetisir = yetisir });
                    string m = p.Sembol + " (" + p.Id + ", " + p.Durum + ") kural " + (r == 0 ? "BASKI" : "ERIME") + " baski " + Fb(bas, 2) + " (" + Fb(pen, 0)
                               + " sn satis " + Fb(sp, 0) + " / kuyruk " + (long)kuyruk + "), erime %" + Fb(eri * 100, 1) + " (zirve " + (long)h.ZirveLot
                               + "), hiz " + Fb(hz, 1) + " lot/sn, bitis ~" + Fb(bit, 0) + " sn, yetisir " + (yetisir ? "evet" : "hayir");
                    if (ErimeCikisModu == 1)
                    {
                        if (!yetisir || kuyruk < 2.0 * p.Dolan)
                        {
                            string neden = !yetisir ? "yaris" : "kuyruk yetersiz";
                            Olay("ErimeCikis uygulanamadi: " + m + "; " + neden + ".");
                            GolgeYaz(p, h, kural, "TETIK", h.Tavan, glot, double.NaN, double.NaN, "mod 1 uygulanamadi: " + neden);
                            continue;
                        }
                        GolgeYaz(p, h, kural, "TETIK", h.Tavan, glot, double.NaN, double.NaN, "mod 1 uygulandi");
                        Olay("ErimeCikis: " + m + "; " + p.Dolan + " lot tavandan (" + F(h.Tavan) + ") satiliyor.");
                        if (p.EmirKalan > 0)
                        {
                            SanalEmirYaz(p, "IPTAL", "erime cikisi: dolmayan " + p.EmirKalan + " lot iptal", p.Tavan, p.EmirKalan);
                            p.EmirKalan = 0; p.EmirKalanK = 0;
                        }
                        Kapat(p, tr, h.Tavan, "erime cikisi (" + kural + ") tavandan");
                        PozisyonlariYaz();
                        h.BugunGirdi = true;   // ayni gun ayni hisseye yeniden giris olmasin
                        continue;
                    }
                    Olay("GOLGE ErimeCikis: " + m + "; ErimeCikisModu=1 olsaydi " + glot + " lot tavandan (" + F(h.Tavan) + ") satilirdi.");
                    GolgeYaz(p, h, kural, "TETIK", h.Tavan, glot, double.NaN, double.NaN, yetisir ? "" : "yaris kaybedilebilir");
                }
            }
        }

        // v1.22 (K2.3): golge kalan kuyruk emri iptali. Kilitli ve tutarli turda bugunku EmirKalan > 0 emirler icin; kural basina emir
        // basina bir kez. IPTAL_BITIS: butun tavan kuyrugunun tahmini bitisi (kuyruk / hiz5) <= IptalBitisSn ve pencere >= 3 sn
        // (hakem duzeltmesi: Onumuzde / hiz degil; one gelmis emir icin her zaman tetiklenirdi). IPTAL_BASKI: K2.2 ile ayni baski kosulu.
        // Mod 0: "GOLGE KuyrukIptal" + golge.csv TETIK; sonra kuyruktan ve bozulmada dolan lot KuyrukIlerlet kancalarinda sayilir.
        // Mod 1: yalniz yetisir ise kalan emir sanal IPTAL (dolan 0 ise pozisyon "iptal" ile kapanir).
        private void KuyrukIptalGolge(Hisse h, DateTime tr)
        {
            if (!h.Kilit || !h.KilitAktif || (IptalBitisSn <= 0 && ErimeBaskiYuzde <= 0)) return;
            var liste = _poz.Where(x => x.Sembol == h.Sembol && x.Tarih == _gun && x.EmirKalan > 0 && x.Durum != "kapandi").ToList();
            if (liste.Count == 0) return;
            double sp, pen, bas, eri, hz, bit;
            if (!KuyrukOlcu(h, out sp, out pen, out bas, out eri, out hz, out bit)) return;
            bool yetisir = YetisirMi(bit);
            foreach (var p in liste)
            {
                for (int r = 0; r < 2; r++)
                {
                    if (p.EmirKalan <= 0 || p.Durum == "kapandi") break;
                    string kural = r == 0 ? "IPTAL_BITIS" : "IPTAL_BASKI";
                    bool tetik = r == 0
                        ? IptalBitisSn > 0 && hz > 0 && !double.IsNaN(bit) && bit <= IptalBitisSn && pen >= 3
                        : ErimeBaskiYuzde > 0 && !double.IsNaN(bas) && bas >= ErimeBaskiYuzde / 100.0 && pen >= 10;
                    if (!tetik || GolgeBul(p, kural) != null) continue;
                    int k = p.EmirKalan;
                    p.Golge.Add(new GolgeKayit { Kural = kural, Zaman = tr, Fiyat = p.Tavan, Lot = k, Kalan = k, Yetisir = yetisir });
                    string m = p.Sembol + " (" + p.Id + ") kural " + (r == 0 ? "BITIS" : "BASKI") + ", kalan " + k + " lot (dolan " + p.Dolan + "), onde "
                               + (double.IsNaN(p.Onumuzde) ? "?" : ((long)p.Onumuzde).ToString(CultureInfo.InvariantCulture)) + ", kuyruk " + (long)h.AlisLot
                               + ", hiz " + Fb(hz, 1) + " lot/sn, kuyruk bitisi ~" + Fb(bit, 0) + " sn, baski " + Fb(bas, 2) + ", yetisir " + (yetisir ? "evet" : "hayir");
                    if (IptalModu == 1)
                    {
                        if (!yetisir)
                        {
                            Olay("KuyrukIptal: " + m + "; iptal yetismezdi, yapilmadi.");
                            GolgeYaz(p, h, kural, "TETIK", p.Tavan, k, double.NaN, double.NaN, "mod 1: iptal yetismezdi");
                            continue;
                        }
                        GolgeYaz(p, h, kural, "TETIK", p.Tavan, k, double.NaN, double.NaN, "mod 1 uygulandi");
                        SanalEmirYaz(p, "IPTAL", "kuyruk iptali (" + kural + "): kalan " + k + " lot", p.Tavan, k);
                        p.EmirKalan = 0; p.EmirKalanK = 0;
                        if (p.Dolan == 0) { DurumYap(p, "kapandi"); p.CikisNeden = r == 0 ? "iptal (kuyruk bitisi)" : "iptal (kuyruk baskisi)"; p.CikisTarih = _gun; }
                        else DurumYap(p, "acik");
                        PozisyonlariYaz();   // gunluk giris sayisi geri alinmaz (KURALLAR 4: emir aninda sayim)
                        break;
                    }
                    Olay("GOLGE KuyrukIptal: " + m + "; IptalModu=1 olsaydi kalan " + k + " lot iptal edilirdi.");
                    GolgeYaz(p, h, kural, "TETIK", p.Tavan, k, double.NaN, double.NaN, yetisir ? "" : "yaris kaybedilebilir");
                }
            }
        }

        // v1.29 (K2.10): kuyruk girisinde en az kilit suresi / acilis bolgesi golgesi (MinKilitSn = 0, KuyrukAcilisSaniye = 0 iken).
        // Giriste kilit_sn golge.csv'ye yazilir; kilit referans sureyi (60 sn / 10:00:30) doldurmadan biterse "girilmezdi",
        // doldurursa "daha arkadan girilirdi (onde A)" GirisGolgeTakip'te yazilir. Sonuc ayni gun Kapat'ta (SONUC).
        private void KuyrukGirisGolge(Poz p, Hisse h, DateTime tr)
        {
            bool aktif = h.KilitAktif && h.KilitBas != DateTime.MinValue;
            double ksn = aktif ? (tr - h.KilitBas).TotalSeconds : h.KilitSure;
            if (MinKilitSn == 0)
            {
                var g = new GolgeKayit { Kural = "MIN_KILIT", Zaman = tr, KilitBas = h.KilitBas, Sinir = h.KilitBas.AddSeconds(GolgeMinKilitSn), Lot = p.Lot };
                string a;
                if (!aktif)
                {
                    g.Cozuldu = true; g.Girilmezdi = !(ksn >= GolgeMinKilitSn);
                    a = "giriste kilit bitmisti (kilit " + Fb(ksn, 1) + " sn)" + (g.Girilmezdi ? "; MinKilitSn=60 olsaydi girilmezdi" : "; MinKilitSn=60 engellemezdi");
                }
                else if (ksn >= GolgeMinKilitSn) { g.Cozuldu = true; a = "giriste kilit " + Fb(ksn, 1) + " sn (>= 60): MinKilitSn=60 engellemezdi"; }
                else { h.GirisTakip++; a = "giriste kilit " + Fb(ksn, 1) + " sn; MinKilitSn=60 olsaydi bu anda girilmezdi (kilit izleniyor)"; }
                p.Golge.Add(g);
                Olay("GOLGE MinKilit: " + p.Sembol + " (" + p.Id + ") " + a);
                GolgeYaz(p, h, "MIN_KILIT", "TETIK", double.NaN, p.Lot, double.NaN, double.NaN, a);
            }
            DateTime acilisSinir = tr.Date.Add(new TimeSpan(10, 0, 0)).AddSeconds(GolgeKuyrukAcilisSn);
            if (KuyrukAcilisSaniye == 0 && tr < acilisSinir)
            {
                var g2 = new GolgeKayit { Kural = "KUYRUK_ACILIS", Zaman = tr, KilitBas = h.KilitBas, Sinir = acilisSinir, Lot = p.Lot };
                if (!aktif) { g2.Cozuldu = true; g2.Girilmezdi = true; }
                else h.GirisTakip++;
                p.Golge.Add(g2);
                string a2 = "kuyruk girisi " + tr.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + " (10:00:30'dan once, kilit " + Fb(ksn, 1) + " sn"
                            + (aktif ? "" : ", kilit bitmisti") + "); KuyrukAcilisSaniye=30 olsaydi bu anda girilmezdi";
                Olay("GOLGE KuyrukAcilis: " + p.Sembol + " (" + p.Id + ") " + a2);
                GolgeYaz(p, h, "KUYRUK_ACILIS", "TETIK", double.NaN, p.Lot, double.NaN, double.NaN, a2);
            }
        }

        // v1.29 (K2.10): giris golgelerinin takibi (KuyrukIzi'nin sonunda, yalniz takip edilen kayit varken)
        private void GirisGolgeTakip(Hisse h, DateTime tr)
        {
            foreach (var p in _poz.Where(x => x.Sembol == h.Sembol && x.Golge.Count > 0).ToList())
                foreach (var g in p.Golge)
                {
                    if (g.Cozuldu || (g.Kural != "MIN_KILIT" && g.Kural != "KUYRUK_ACILIS")) continue;
                    bool min = g.Kural == "MIN_KILIT";
                    bool ayniKilit = h.KilitAktif && h.KilitBas == g.KilitBas;
                    if (ayniKilit && tr < g.Sinir) continue;
                    g.Cozuldu = true;
                    if (h.GirisTakip > 0) h.GirisTakip--;
                    string a;
                    if (ayniKilit)
                    {
                        a = (min ? "kilit 60 sn surdu; MinKilitSn=60 ile" : "kilit 10:00:30'da suruyordu; KuyrukAcilisSaniye=30 ile") + " giris onde " + (long)h.AlisLot
                            + " lot ile olurdu (gercek giris onde " + (double.IsNaN(p.OndeGiris) ? "?" : ((long)p.OndeGiris).ToString(CultureInfo.InvariantCulture)) + ")";
                        Olay((min ? "GOLGE MinKilit: " : "GOLGE KuyrukAcilis: ") + p.Sembol + " (" + p.Id + ") " + a);
                    }
                    else
                    {
                        g.Girilmezdi = true;
                        double sure = !double.IsNaN(h.KilitSure) ? h.KilitSure : (tr - g.KilitBas).TotalSeconds;
                        a = min ? "kilit " + F(Math.Round(sure)) + " sn surdu, MinKilitSn=60 olsaydi girilmezdi"
                                : "kilit 10:00:30'dan once bitti (" + F(Math.Round(sure)) + " sn), KuyrukAcilisSaniye=30 olsaydi bu kilitte girilmezdi";
                        Olay((min ? "GOLGE MinKilit: " : "GOLGE KuyrukAcilis: ") + p.Sembol + " (" + p.Id + ") " + a);
                    }
                    GolgeYaz(p, h, g.Kural, "ARA", double.NaN, p.Lot, double.NaN, double.NaN, a);
                }
        }

        // v1.29 (K2.10): toplu iptal izi. KuyrukIlerlet'teki iptal tanimi (onceki kuyruk - simdiki - islem) hisse duzeyinde, son 10 sn
        // toplami 10 sn onceki kuyrugun %50'sini gecerse kuyruktaki emir basina bir kez UYARI (Faz 2 iptal tetigi adayi; yalniz log).
        private void TopluIptalIzi(Hisse h, DateTime tr)
        {
            if (h.OncekiAlisTavanda && h.OncekiAlisLot > 0)
            {
                double iptal = h.OncekiAlisLot - h.AlisLot - (h.OncekiKilit ? h.SonDv : 0);
                if (iptal > 0) h.IptalIz.Add(new KuyrukAn { T = tr, Lot = iptal });
            }
            var sinir = tr.AddSeconds(-10);
            int k = 0;
            while (k < h.IptalIz.Count && h.IptalIz[k].T < sinir) k++;
            if (k > 0) h.IptalIz.RemoveRange(0, k);
            if (h.IptalIz.Count == 0 || h.KIz.Count == 0) return;
            double top = 0;
            foreach (var a in h.IptalIz) top += a.Lot;
            KuyrukAn once = h.KIz[0];
            foreach (var a in h.KIz) { if (a.T <= sinir) once = a; else break; }
            if (once.Lot <= 0 || top <= 0.5 * once.Lot) return;
            foreach (var p in _poz.Where(x => x.Sembol == h.Sembol && x.Tarih == _gun && x.EmirKalan > 0 && x.Durum != "kapandi" && !x.TopluIptalLog).ToList())
            {
                p.TopluIptalLog = true;
                Olay("UYARI toplu iptal: " + p.Sembol + " (" + p.Id + ") son 10 sn'de " + (long)top + " lot iptal (kuyrugun %" + F(Math.Round(top / once.Lot * 100)) + "'i, 10 sn once "
                     + (long)once.Lot + "), onde " + (double.IsNaN(p.Onumuzde) ? "?" : ((long)p.Onumuzde).ToString(CultureInfo.InvariantCulture)));
            }
        }

        // v1.22 (K2.3) KuyrukIlerlet kancasi (yalniz sayac + log): iptal golgesi tetiklendikten sonra kilit bozulurken dolan lot
        private void IptalBozulmaSay(Poz p, int al0, DateTime tr)
        {
            GolgeKayit ilk = null;
            foreach (var g in p.Golge)
                if (KuralMi(g, "IPTAL_")) { g.BozulmaSonra += al0; if (ilk == null) ilk = g; }
            if (ilk != null)
                Olay("GOLGE KuyrukIptal sonuc: " + p.Sembol + " (" + p.Id + ") bozulmada dolan " + al0 + " lot iptal olsaydi dolmazdi (tetikten "
                     + F(Math.Round((tr - ilk.Zaman).TotalSeconds)) + " sn sonra, kural " + ilk.Kural + ")");
        }

        private static GolgeKayit GolgeBul(Poz p, string kural)
        {
            foreach (var g in p.Golge) if (g.Kural == kural) return g;
            return null;
        }

        private static bool KuralMi(GolgeKayit g, string onek) { return g.Kural != null && g.Kural.StartsWith(onek, StringComparison.Ordinal); }

        // v1.21 (K2.2): kilit bittiginde (IZ Kuyruk bitti ani) tetiklenmis erime/baski golgesi icin bir kez ARA satiri
        private void GolgeKilitBitti(Hisse h, DateTime tr)
        {
            foreach (var p in _poz.Where(x => x.Sembol == h.Sembol && x.Golge.Count > 0).ToList())
                foreach (var g in p.Golge)
                {
                    if (g.AraYazildi || !KuralMi(g, "ERIME_")) continue;
                    g.AraYazildi = true;
                    GolgeYaz(p, h, g.Kural, "ARA", g.Fiyat, g.Lot, double.NaN, double.NaN,
                             "kilit tetikten " + F(Math.Round((tr - g.Zaman).TotalSeconds)) + " sn sonra bitti; simdi en iyi alis " + F(h.AlisFiyat));
                }
        }

        // v1.21 (K2.2) / v1.22 (K2.3): 18:00 seans sonu golge sonuc satiri (SONUC_1800). Geceye kalanin sonucu id ile robot disinda birlestirilir.
        private void GolgeSeansSonu(Poz p, Hisse h, bool biliniyor, bool kilitli)
        {
            foreach (var g in p.Golge)
            {
                if (KuralMi(g, "ERIME_"))
                {
                    string a = !biliniyor ? "18:00 kilit durumu bilinmiyor (derinlik okunamadi)"
                             : kilitli ? "18:00 kilitli: geceye kaldi (sonuc D+1, id ile birlestirilecek)" : "18:00 kilitli degil: kapanista satilacak";
                    GolgeYaz(p, h, g.Kural, "SONUC_1800", g.Fiyat, g.Lot, double.NaN, double.NaN, a);
                    Olay("GOLGE ErimeCikis sonuc: " + p.Sembol + " (" + p.Id + ") kural " + g.Kural + " (tetik " + g.Zaman.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + "); " + a);
                }
                else if (KuralMi(g, "IPTAL_"))
                {
                    // v1.22 (K2.3): IPTAL satirindan once. golge_lot = iptal olsaydi alinmayacak lot (kuyruktan + bozulmada)
                    int a1 = (int)g.KuyrukSonra, b1 = (int)g.BozulmaSonra, c1 = Math.Max(0, g.Kalan - a1 - b1);
                    string a = "tetikte kalan " + g.Kalan + "; sonra kuyruktan " + a1 + ", bozulmada " + b1 + " doldu, dolmayan " + c1 + "; 18:00 "
                             + (!biliniyor ? "bilinmiyor" : kilitli ? "kilitli" : "kilitli degil");
                    GolgeYaz(p, h, g.Kural, "SONUC_1800", g.Fiyat, a1 + b1, double.NaN, double.NaN, a);
                    Olay("GOLGE KuyrukIptal sonuc: " + p.Sembol + " (" + p.Id + ") kural " + g.Kural + " (tetik " + g.Zaman.ToString("HH:mm:ss", CultureInfo.InvariantCulture)
                         + ", yetisir " + (g.Yetisir ? "evet" : "hayir") + "); " + a);
                }
            }
        }

        // v1.21 (K2.2): ayni gun cikista golge SONUC satiri. fark_tl > 0: kural kazandirirdi (maliyet iki yolda da tek satis, yok sayilir).
        private void GolgeKapat(Poz p, double fiyat)
        {
            if (p.Golge.Count == 0) return;
            Hisse h;
            _hisse.TryGetValue(p.Sembol, out h);
            foreach (var g in p.Golge)
            {
                if (KuralMi(g, "ERIME_"))
                {
                    double fark = double.IsNaN(fiyat) || double.IsNaN(g.Fiyat) ? double.NaN : (g.Fiyat - fiyat) * g.Lot;
                    GolgeYaz(p, h, g.Kural, "SONUC", g.Fiyat, g.Lot, fiyat, fark, "ayni gun cikis: " + (p.CikisNeden ?? ""));
                    Olay("GOLGE ErimeCikis sonuc: " + p.Sembol + " (" + p.Id + ") kural " + g.Kural + ": gercek cikis " + Fb(fiyat, 4) + ", golge " + F(g.Fiyat)
                         + " x " + g.Lot + " lot, fark " + (double.IsNaN(fark) ? "?" : TL(fark)));
                }
                else if (KuralMi(g, "IPTAL_"))
                {
                    // v1.22 (K2.3): fark_tl = (gercek - tavan) x (a + b). Negatif: iptal zarari onlerdi; pozitif: kari kacirirdi.
                    int ab = (int)(g.KuyrukSonra + g.BozulmaSonra);
                    double fark = double.IsNaN(fiyat) ? double.NaN : (fiyat - p.Tavan) * ab;
                    GolgeYaz(p, h, g.Kural, "SONUC", p.Tavan, ab, fiyat, fark, "iptal olsaydi alinmayacak " + ab + " lot (kuyruktan " + (int)g.KuyrukSonra
                             + ", bozulmada " + (int)g.BozulmaSonra + "); ayni gun cikis: " + (p.CikisNeden ?? ""));
                    Olay("GOLGE KuyrukIptal sonuc: " + p.Sembol + " (" + p.Id + ") kural " + g.Kural + ": iptal olsaydi " + ab + " lot alinmazdi, cikis " + Fb(fiyat, 4)
                         + ", fark " + (double.IsNaN(fark) ? "?" : TL(fark)));
                }
                else if (g.Kural == "MIN_KILIT" || g.Kural == "KUYRUK_ACILIS")
                {
                    // v1.29 (K2.10): "girilmezdi" grubunda fark_tl = -(pozisyon sonucu, maliyetsiz); kural engellemezdiyse bos
                    double pnl = double.IsNaN(fiyat) ? double.NaN : fiyat * p.Dolan - p.Tutar;
                    double fark = g.Girilmezdi ? -pnl : double.NaN;
                    GolgeYaz(p, h, g.Kural, "SONUC", double.NaN, p.Dolan, fiyat, fark,
                             (g.Girilmezdi ? "girilmezdi; pozisyon sonucu " + (double.IsNaN(pnl) ? "?" : TL(pnl)) : g.Cozuldu ? "kural engellemezdi (daha arkadan girilirdi)" : "kilit takibi bitmedi")
                             + "; ayni gun cikis: " + (p.CikisNeden ?? ""));
                }
            }
        }

        private static bool YetisirMi(double bitis) { return double.IsNaN(bitis) || bitis >= YetismeMs / 1000.0; }

        // IZ satirlari yalniz bu hissede dolmus ya da bekleyen emri olan acik pozisyon varken yazilir
        private bool IzPozVar(Hisse h)
        {
            return _poz.Any(x => x.Sembol == h.Sembol && x.Durum != "kapandi" && (x.Dolan > 0 || x.EmirKalan > 0));
        }

        private string PozOzet(Hisse h)
        {
            return string.Join(" ", _poz.Where(x => x.Sembol == h.Sembol && x.Durum != "kapandi" && (x.Dolan > 0 || x.EmirKalan > 0))
                                        .Select(x => x.Id + "(" + x.Dolan + "/" + x.EmirKalan + ")").ToArray());
        }

        // Hisse basina gunde en fazla 12 IZ satiri
        private void IzYaz(Hisse h, string m)
        {
            if (h.IzSatir >= 12)
            {
                if (!h.IzSinirLog) { h.IzSinirLog = true; Olay("IZ siniri: " + h.Sembol + " icin bugun 12 IZ satiri yazildi, baskasi yazilmayacak."); }
                return;
            }
            h.IzSatir++;
            Olay("IZ " + m);
        }

        // v1.20 (K2.1): kilit bozulurken DOLUM aciklamasina ek: giris anindaki onde lot, iptalle dusulen, giristen ve kilitten gecen sure
        private string BozulmaEk(Poz p, Hisse h, DateTime tr)
        {
            try
            {
                TimeSpan gs;
                string giristen = p.Tarih == _gun && TimeSpan.TryParse(p.GirisSaat ?? "", CultureInfo.InvariantCulture, out gs)
                    ? F(Math.Round((tr.TimeOfDay - gs).TotalSeconds)) : "?";
                return ", giris onde " + (double.IsNaN(p.OndeGiris) ? "?" : ((long)p.OndeGiris).ToString(CultureInfo.InvariantCulture))
                       + ", iptalle dusulen toplam " + (long)p.IptalToplam + ", giristen " + giristen + " sn, kilit suresi "
                       + (h.KilitBas != DateTime.MinValue ? F(Math.Round((tr - h.KilitBas).TotalSeconds)) : "?") + " sn";
            }
            catch (Exception) { return ""; }
        }

        private const string GolgeBaslik = "zaman;id;sembol;kural;olay;durum;dolan;emir_kalan;tavan;golge_fiyat;golge_lot;alis_lot;zirve_lot;kilit_sn;"
                                           + "satis_pencere;pencere_sn;baski;erime;hiz5;bitis_sn;yetisir;son;gercek_fiyat;fark_tl;aciklama";

        // v1.20 (K2.1): <gun>\golge.csv yazicisi (yeni dosya; yalniz olay aninda yazilir). p ya da h null olabilir; bos alan bos yazilir.
        // Metrik sutunlari KuyrukOlcu'dan (hisse kilit donemindeyse). golgeLot < 0 bos yazilir. tavan: bugunku tavan (yoksa pozisyonun).
        private void GolgeYaz(Poz p, Hisse h, string kural, string olay, double golgeFiyat, int golgeLot, double gercekFiyat, double farkTL, string aciklama)
        {
            var simdi = TrSimdi();
            double sp = double.NaN, pen = double.NaN, bas = double.NaN, eri = double.NaN, hz = double.NaN, bit = double.NaN, ksn = double.NaN;
            bool olcu = false;
            if (h != null)
            {
                if (h.KilitAktif) { olcu = KuyrukOlcu(h, out sp, out pen, out bas, out eri, out hz, out bit); ksn = (simdi - h.KilitBas).TotalSeconds; }
                else if (!double.IsNaN(h.KilitSure)) ksn = h.KilitSure;
            }
            double tavan = h != null && h.Tavan > 0 ? h.Tavan : (p != null ? p.Tavan : double.NaN);
            var sb = new StringBuilder();
            sb.Append(simdi.ToString("yyyy-MM-dd HH:mm:ss.fff", CultureInfo.InvariantCulture)).Append(';')
              .Append(p != null ? p.Id : "").Append(';').Append(p != null ? p.Sembol : (h != null ? h.Sembol : "")).Append(';')
              .Append(kural).Append(';').Append(olay).Append(';')
              .Append(p != null ? p.Durum : "").Append(';')
              .Append(p != null ? p.Dolan.ToString(CultureInfo.InvariantCulture) : "").Append(';')
              .Append(p != null ? p.EmirKalan.ToString(CultureInfo.InvariantCulture) : "").Append(';')
              .Append(Fb(tavan, 4)).Append(';').Append(Fb(golgeFiyat, 4)).Append(';')
              .Append(golgeLot >= 0 ? golgeLot.ToString(CultureInfo.InvariantCulture) : "").Append(';')
              .Append(h != null && h.DefterOk ? F(h.AlisLot) : "").Append(';').Append(h != null && h.ZirveLot > 0 ? F(h.ZirveLot) : "").Append(';')
              .Append(Fb(ksn, 1)).Append(';').Append(Fb(sp, 0)).Append(';').Append(Fb(pen, 1)).Append(';').Append(Fb(bas, 4)).Append(';')
              .Append(Fb(eri, 4)).Append(';').Append(Fb(hz, 2)).Append(';').Append(Fb(bit, 1)).Append(';')
              .Append(olcu ? (YetisirMi(bit) ? "1" : "0") : "").Append(';')
              .Append(h != null && h.Son > 0 ? F(h.Son) : "").Append(';').Append(Fb(gercekFiyat, 4)).Append(';').Append(Fb(farkTL, 2)).Append(';')
              .Append((aciklama ?? "").Replace(';', ',').Replace('\n', ' ')).Append('\n');
            string yol = Path.Combine(GunKlasoru(), "golge.csv");
            lock (_kilit)
            {
                try
                {
                    bool yeni = !File.Exists(yol);
                    File.AppendAllText(yol, (yeni ? GolgeBaslik + "\n" : "") + sb.ToString(), new UTF8Encoding(false));
                }
                catch (Exception e) { Olay("golge.csv yazma hata: " + e.Message); }
            }
        }

        private static string Fb(double v, int ondalik) { return double.IsNaN(v) || double.IsInfinity(v) ? "" : F(Math.Round(v, ondalik)); }

        private void Satis1030(DateTime tr)
        {
            _satis1030Islendi = true;
            foreach (var p in _poz.Where(x => x.Durum == "10:30 satilacak").ToList())
            {
                try
                {
                    double son = Veri(p.Sembol, SymbolUpdateField.Last);
                    Hisse hb;
                    if (_hisse.TryGetValue(p.Sembol, out hb) && (hb.Aday || (hb.DefterOk && hb.Kilit)))
                        Olay("GOLGE 1030: " + p.Sembol + " (" + p.Tarih + ") 10:30'da satiliyor ama " + (hb.Aday ? "bugun de aday" : "") + (hb.Aday && hb.DefterOk && hb.Kilit ? " ve " : "")
                             + (hb.DefterOk && hb.Kilit ? "su an tavanda kilitli" : "") + " (D+1 satis kurali bunu dikkate almiyor).");
                    bool gec = tr.TimeOfDay > new TimeSpan(10, 31, 0);
                    if (son > 0)
                    {
                        string ek = Satis1030Ek(p, hb, son);   // v1.23 (K2.4): yalniz metin
                        Kapat(p, tr, son, "D+1 10:30 satis (likit)" + (gec ? " | GEC: robot 10:30'da calismiyordu, " + tr.ToString("HH:mm", CultureInfo.InvariantCulture) + " fiyati" : "") + ek);
                        if (ek.Length > 0) SatilamazKaydet(p, son, ek);
                    }
                    else Olay(p.Sembol + " 10:30 fiyati okunamadi; aksam Yahoo ile degerlenecek");
                }
                catch (Exception e) { IstisnaYaz("Satis1030 " + p.Sembol, e); }
            }
            PozisyonlariYaz();
        }

        // ------------------------------------------------------------------ veri tazeligi ve seans durumu (v1.24, K2.5; yalniz log)

        // Global akis nabzi: surekli seansta her tur XU100 son degeri ve THYAO toplam adedi. 60 sn hic degismezse bir kez UYARI,
        // akis donunce sure. Karar dondurma yok (hakem: XU100 guncelleme sikligi once gorulmeli).
        private void AkisNabzi(DateTime tr)
        {
            double xu = Veri("XU100", SymbolUpdateField.Last), th = Veri("THYAO", SymbolUpdateField.TotalSize);
            bool degisti = _akisSonDegisim == DateTime.MinValue || (xu > 0 && (double.IsNaN(_akisXu) || Degisti(xu, _akisXu)))
                           || (th > 0 && (double.IsNaN(_akisThy) || Degisti(th, _akisThy)));
            if (xu > 0) _akisXu = xu;
            if (th > 0) _akisThy = th;
            if (degisti)
            {
                if (_veriDonuk)
                {
                    double sn = (tr - _akisSonDegisim).TotalSeconds;
                    _donukToplamSn += sn;
                    _veriDonuk = false;
                    Olay("veri akisi geri geldi: donukluk " + F(Math.Round(sn)) + " sn surdu (son degisim " + _akisSonDegisim.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + ")");
                }
                _akisSonDegisim = tr;
            }
            else if (!_veriDonuk && (tr - _akisSonDegisim).TotalSeconds >= 60)
            {
                _veriDonuk = true;
                Olay("UYARI veri akisi donuk olabilir: XU100/THYAO 60 sn degismedi (son degisim " + _akisSonDegisim.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + ")");
            }
        }

        private double DonukSn(DateTime tr)
        {
            return _donukToplamSn + (_veriDonuk && _akisSonDegisim != DateTime.MinValue ? (tr - _akisSonDegisim).TotalSeconds : 0);
        }

        // Acik pozisyonu olan hissenin defteri 2 dk bos, ayni turda baska hisseler okunuyor: tek hissede durdurma olabilir
        private void BosDefterBak(HashSet<string> izle, DateTime tr)
        {
            foreach (var s in izle)
            {
                Hisse h;
                if (!_hisse.TryGetValue(s, out h) || h.BosBas == DateTime.MinValue || h.BosLog || (tr - h.BosBas).TotalMinutes < 2) continue;
                if (!_poz.Any(x => x.Sembol == s && x.Durum != "kapandi")) continue;
                h.BosLog = true;
                Olay("UYARI " + s + " derinligi 2 dk bos (diger hisseler akiyor, " + h.BosBas.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + "'dan beri): islem durdurulmus olabilir");
            }
        }

        // 18:00 kilitli karar notu: veri akisi donuktu / kilit goruntusu 15 dk'dan uzun suredir degismiyor
        private void KilitNotEk(Poz p, Hisse h, DateTime tr)
        {
            try
            {
                if (_veriDonuk) p.Not = (p.Not ?? "") + " | 18:00 veri akisi donuktu";
                if (h != null && h.SonDegisim != DateTime.MinValue && (tr - h.SonDegisim).TotalMinutes > 15)
                    p.Not = (p.Not ?? "") + " | 18:00 kilit goruntusu " + F(Math.Round((tr - h.SonDegisim).TotalMinutes)) + " dk degismedi";
            }
            catch (Exception) { }
        }

        // 18:00 surekli seans sonu: kilit durumuna gore geceye kalma / kapanista satis
        private void SeansSonu(DateTime tr)
        {
            _seansSonuIslendi = true;
            // v1.31: KUYRUK_ALT golgelerinin 18:00 durumu (geceye kalirdi / kapanista satilirdi); D+1 sonucu robot disinda
            foreach (var hk in _hisse.Values.Where(z => z.KuyrukAltLog).ToList())
            {
                try
                {
                    bool bil = hk.DefterOk || (hk.SonGecerliZaman != DateTime.MinValue && (tr - hk.SonGecerliZaman).TotalSeconds <= 60);
                    int glot = hk.Tavan > 0 ? (int)Math.Floor(PozisyonTL / hk.Tavan) : 0;
                    GolgeYaz(null, hk, "KUYRUK_ALT", "SONUC_1800", hk.Tavan, glot, hk.Son > 0 ? hk.Son : double.NaN, double.NaN,
                             !bil ? "18:00 derinlik bilinmiyor" : (hk.Kilit ? "18:00 kilitli: geceye kalirdi" : "18:00 kilitli degil: kapanista satilirdi"));
                }
                catch (Exception e) { IstisnaYaz("KuyrukAltSonuc " + hk.Sembol, e); }
            }
            int bugunN = 0, bilinmeyenN = 0;   // v1.24: 18:00 karari verilen bugunku pozisyonlar / derinligi bilinmeyenler
            foreach (var p in _poz.Where(x => x.Durum != "kapandi").ToList())
            {
                try
                {
                    Hisse h;
                    // v1.8: son turda derinlik okunamadiysa son 60 sn icindeki son tutarli goruntu kullanilir (Kilit yalniz tutarli
                    // goruntude guncellenir); tek okuma hatasi kilitli pozisyonu sattirmaz
                    bool hisseVar = _hisse.TryGetValue(p.Sembol, out h);
                    bool sonTurOk = hisseVar && h.DefterOk;
                    bool biliniyor = hisseVar && (h.DefterOk || (h.SonGecerliZaman != DateTime.MinValue && (tr - h.SonGecerliZaman).TotalSeconds <= 60));
                    bool kilitli = biliniyor && h.Kilit;
                    if (hisseVar && double.IsNaN(h.Toplam1800)) h.Toplam1800 = Veri(p.Sembol, SymbolUpdateField.TotalSize);   // v1.23
                    try { GolgeSeansSonu(p, hisseVar ? h : null, biliniyor, kilitli); } catch (Exception e) { IstisnaYaz("GolgeSeansSonu " + p.Sembol, e); }   // v1.21
                    if (p.Tarih == _gun && (p.Durum == "kuyrukta" || p.Durum == "acik"))
                    {
                        if (p.EmirKalan > 0)
                        {
                            SanalEmirYaz(p, "IPTAL", "seans sonu: dolmayan " + p.EmirKalan + " lot iptal", p.Tavan, p.EmirKalan);
                            p.EmirKalan = 0;
                        }
                        if (p.Bacak == "kuyruk" || p.Lot != p.Dolan || p.EmirKalanK > 0)
                            Olay("Kuyruk modeli " + p.Sembol + " (" + p.Id + "): iyimser dolan " + p.Dolan + "/" + p.Lot + ", GOLGE kotumser dolan " + (p.Lot - p.EmirKalanK)
                                 + "/" + p.Lot);
                        p.EmirKalanK = 0;
                        if (p.Dolan == 0)
                        {
                            DurumYap(p, "kapandi"); p.CikisNeden = "dolmadi"; p.CikisTarih = _gun;
                            // v1.13: KURALLAR 4 - gunluk sinir emir aninda sayilir; kagit robot dolmayani saymaz (karsilastirma icin)
                            Olay(p.Sembol + " (" + p.Id + ") emri dolmadi; gunluk " + GunlukMaks + " giris sinirindan sayilmisti (KURALLAR 4).");
                            continue;
                        }
                        bugunN++; if (!biliniyor) bilinmeyenN++;
                        if (kilitli) { DurumYap(p, "D+1 bekliyor"); Olay(p.Sembol + " tavanda kilitli kapandi: geceye kaliyor (" + p.Dolan + " lot)"); KilitNotEk(p, h, tr); }
                        else DurumYap(p, "kapanista satilacak");
                        if (!biliniyor) p.Not = (p.Not ?? "") + " | 18:00 derinligi okunamadi";
                        else if (!sonTurOk) p.Not = (p.Not ?? "") + " | 18:00 son tur okunamadi, " + h.SonGecerliZaman.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + " goruntusu kullanildi";
                    }
                    else if (p.Durum == "D+1 tavanda acti" && p.DurumTarihi == _gun)
                    {
                        if (kilitli) { DurumYap(p, "D+2 acilista sat"); Olay(p.Sembol + " (" + p.Tarih + ") D+1 tavanda kapandi: D+2 acilista satilacak"); KilitNotEk(p, h, tr); }
                        else DurumYap(p, "kapanista satilacak");
                    }
                    else if (p.Durum == "10:30 satilacak")
                        DurumYap(p, "kapanista satilacak");
                    else if (p.Durum == "D+2 acilista sat" && p.DurumTarihi != _gun)
                    {
                        // v1.12: her kapanis SATIS satiri yazar (fiyat 18:00 son fiyati, kaynak aciklamada)
                        string kyn;
                        double fy = CikisFiyati(p.Sembol, out kyn);
                        Kapat(p, tr, fy, "D+2 acilisi kacirildi (robot acilista calismiyordu), aksam Yahoo ile degerlenecek | fiyat_kaynak=18:00 " + kyn);
                        if (kyn.StartsWith("last_", StringComparison.Ordinal)) SatilamazKaydet(p, fy, kyn);   // v1.23
                    }
                    else if (p.Durum == "D+1 bekliyor" && p.Tarih != _gun)
                    {
                        // bugun acilis islenemedi (robot gec basladi): karar aksama birakilir
                        string kyn;
                        double fy = CikisFiyati(p.Sembol, out kyn);
                        Kapat(p, tr, fy, "D+1 karari verilemedi (robot acilista calismiyordu), aksam Yahoo ile degerlenecek | fiyat_kaynak=18:00 " + kyn);
                        if (kyn.StartsWith("last_", StringComparison.Ordinal)) SatilamazKaydet(p, fy, kyn);   // v1.23
                    }
                }
                catch (Exception e) { IstisnaYaz("SeansSonu " + p.Sembol, e); }
            }
            PozisyonlariYaz();
            if (bugunN > 0 && bilinmeyenN == bugunN)   // v1.24 (K2.5): 18:00 sistem arizasi
                Olay("UYARI 18:00 karari derinlik verisi olmadan verildi (" + bilinmeyenN + "/" + bugunN + " bilinmiyor; veri akisi " + (_veriDonuk ? "donuk" : "akiyor") + ")");
            // v1.7: gece maruziyeti (yalniz kayit)
            var gece = _poz.Where(x => x.Durum == "D+1 bekliyor" || x.Durum == "D+2 acilista sat").ToList();
            double geceTL = gece.Sum(x => x.Tutar);
            Olay("Gece maruziyeti: " + TL(geceTL) + " (" + gece.Count + " pozisyon)"
                 + (GeceMaruziyetMaksTL > 0 && geceTL > GeceMaruziyetMaksTL ? "; GOLGE GeceMaruziyet: sinir " + TL(GeceMaruziyetMaksTL) + " asildi (uygulanmiyor, yalniz kayit)" : ""));
        }

        // Kapanis seansi fiyati (18:08). Matriks 18:00 sonrasi alanlari degistirebildigi icin aksam Yahoo kapanisiyla da kontrol edilir.
        private void KapanisOku(DateTime tr)
        {
            _kapanisOkundu = true;
            foreach (var p in _poz.Where(x => x.Durum == "kapanista satilacak").ToList())
            {
                try
                {
                    string kyn;
                    double son = CikisFiyati(p.Sembol, out kyn);
                    string neden = p.Tarih == _gun ? "tavanda kapanmadi -> kapanis seansi" : "D+1 tavanda acti, bozuldu -> kapanis seansi";
                    string ek = KapanisEk(p.Sembol, son);   // v1.23 (K2.4): yalniz metin
                    Kapat(p, tr, son, neden + (kyn == "last" ? "" : " | fiyat_kaynak=" + kyn + ", aksam Yahoo ile duzeltilmeli") + ek);
                    if (ek.Length > 0 || kyn.StartsWith("last_", StringComparison.Ordinal)) SatilamazKaydet(p, son, ek + (kyn.StartsWith("last_", StringComparison.Ordinal) ? " | " + kyn : ""));
                }
                catch (Exception e) { IstisnaYaz("KapanisOku " + p.Sembol, e); }
            }
            // v1.8: geceye kalanlarin kapanis seansi fiyati tavanda mi (KURALLAR 3 "gun tavanda kapandi" tanimi)
            foreach (var p in _poz.Where(x => (x.Durum == "D+1 bekliyor" || x.Durum == "D+2 acilista sat") && x.DurumTarihi == _gun).ToList())
            {
                try
                {
                    double kap = Veri(p.Sembol, SymbolUpdateField.Last);
                    Hisse hb;
                    double tavanBugun = _hisse.TryGetValue(p.Sembol, out hb) && hb.Tavan > 0 ? hb.Tavan : (p.Tarih == _gun ? p.Tavan : 0);
                    if (kap <= 0 || tavanBugun <= 0) { Olay("Kapanis kontrol: " + p.Sembol + " kapanis fiyati ya da bugunun tavani okunamadi (aksam Yahoo ile kontrol)"); continue; }
                    bool tavanda = kap >= tavanBugun - 0.5 * Adim(tavanBugun);
                    Olay("Kapanis kontrol: " + p.Sembol + " (" + p.Tarih + ", " + p.Durum + ") kapanis " + F(kap) + ", bugunun tavani " + F(tavanBugun) + ": " + (tavanda ? "tavanda" : "TAVANDA DEGIL"));
                    if (tavanda) continue;
                    p.Not = (p.Not ?? "") + " | kapanis tavanda degil (" + F(kap) + ")";
                    if (KapanisTavanKontrol == 1) Kapat(p, tr, kap, "17:59 kilitliydi, kapanis tavanda degil -> kapanis fiyatindan");
                    else Olay("GOLGE KapanisTavan: " + p.Sembol + " 17:59'da kilitliydi ama kapanis seansi tavanda degil; KapanisTavanKontrol=1 olsaydi " + F(kap) + "'den satilirdi.");
                }
                catch (Exception e) { IstisnaYaz("KapanisKontrol " + p.Sembol, e); }
            }
            PozisyonlariYaz();
            int acik = _poz.Count(p => p.Durum != "kapandi");
            Olay("Gun sonu: bugun " + _gunlukGiris + " sanal giris, geceye kalan/acik " + acik + ".");
            try { GunSonuYedek(); } catch (Exception e) { IstisnaYaz("GunSonuYedek", e); }   // v1.26 (K2.7)
        }

        // v1.12: cikis fiyati: Last; okunamazsa son tutarli derinlik turundaki son fiyat; o da yoksa NaN (bos fiyat)
        private double CikisFiyati(string sembol, out string kaynak)
        {
            double son = Veri(sembol, SymbolUpdateField.Last);
            if (son > 0)
            {
                // v1.23 (K2.4): bayat son fiyat etiketi (fiyat ayni; KapanisOku ve SeansSonu kaynagi neden metnine yazar)
                try { kaynak = LastKaynak(sembol); } catch (Exception) { kaynak = "last"; }
                return son;
            }
            Hisse h;
            if (_hisse.TryGetValue(sembol, out h) && h.Son > 0 && h.SonGecerliZaman != DateTime.MinValue)
            {
                kaynak = "son_bilinen " + h.SonGecerliZaman.ToString("HH:mm:ss", CultureInfo.InvariantCulture);
                return h.Son;
            }
            kaynak = "yok";
            return double.NaN;
        }

        // ------------------------------------------------------------------ satilabilirlik etiketleri (v1.23, K2.4)

        // Taban fiyati: Matriks LimitDown alani (yalniz Enum.TryParse ile; yoksa ya da 0 ise) baz x 0,9 fiyat adimina yukari
        // yuvarlanir (yaklasik; etikette "taban~").
        private double TabanFiyat(Hisse h, out bool yaklasik)
        {
            yaklasik = false;
            if (h == null) return double.NaN;
            if (_fTabanVar) { double v = Veri(h.Sembol, _fTaban); if (v > 0) return v; }
            double baz = h.Baz > 0 ? h.Baz : (h.H != null ? h.H.Baz : 0);
            if (baz <= 0) return double.NaN;
            yaklasik = true;
            double t = baz * 0.9, ad = Adim(t);
            return Math.Ceiling(t / ad - 1e-9) * ad;
        }

        private bool TabandaMi(double fiyat, Hisse h, out string etiket)
        {
            etiket = "";
            bool yk;
            double tb = TabanFiyat(h, out yk);
            if (!(fiyat > 0) || double.IsNaN(tb) || fiyat > tb + 0.5 * Adim(tb)) return false;
            etiket = yk ? "taban~" : "taban";
            return true;
        }

        // AcilisSonrasi az likit D+1 satisi: acilis tabandaysa
        private string AcilisTabanEk(Hisse h)
        {
            try
            {
                string et;
                if (TabandaMi(h.Acilis, h, out et)) return " | GOLGE satilamayabilirdi: acilis " + et + " fiyatinda (taban kilidi?)";
            }
            catch (Exception) { }
            return "";
        }

        // Satis1030: bu turda SeansIci once calistigi icin defter taze
        private string Satis1030Ek(Poz p, Hisse hb, double son)
        {
            try
            {
                if (hb == null) return "";
                string ek = "";
                if (hb.DefterOk && hb.AlisFiyat <= 0) ek += " | GOLGE satilamazdi: alis yok";
                else if (hb.DefterOk && hb.AlisLot < p.Dolan) ek += " | GOLGE kismen: en iyi alista " + (long)hb.AlisLot + " lot";
                string et;
                if (TabandaMi(son, hb, out et)) ek += " | " + et;
                return ek;
            }
            catch (Exception) { return ""; }
        }

        // KapanisOku: 18:00'den beri toplam adet degismediyse kapanis seansinda eslesme yok
        private string KapanisEk(string sembol, double son)
        {
            try
            {
                Hisse hb;
                if (!_hisse.TryGetValue(sembol, out hb)) return "";
                string ek = "";
                double top = Veri(sembol, SymbolUpdateField.TotalSize);
                if (!double.IsNaN(hb.Toplam1800) && hb.Toplam1800 > 0 && top > 0 && !Degisti(top, hb.Toplam1800)) ek += " | GOLGE kapanista eslesme yok";
                string et;
                if (TabandaMi(son, hb, out et)) ek += " | " + et;
                return ek;
            }
            catch (Exception) { return ""; }
        }

        // CikisFiyati kaynagi Last iken bayatlik: bugun hic islem yok (TotalSize hala 09:50 degerinde) ya da TotalSize son gorulen
        // degerinde ve son islem 10 dk'dan eski
        private string LastKaynak(string sembol)
        {
            Hisse h;
            if (!_hisse.TryGetValue(sembol, out h)) return "last";
            double top = Veri(sembol, SymbolUpdateField.TotalSize);
            if (top <= 0) return "last";
            if (h.TabanVar && !double.IsNaN(h.TabanToplam) && !Degisti(top, h.TabanToplam)) return "last_bugun_islem_yok";
            if (h.OncekiToplam > 0 && !Degisti(top, h.OncekiToplam) && h.SonIslemZaman != DateTime.MinValue && (TrSimdi() - h.SonIslemZaman).TotalMinutes > 10)
                return "last_bayat " + h.SonIslemZaman.ToString("HH:mm", CultureInfo.InvariantCulture);
            return "last";
        }

        // Etiketli satis: golge.csv SATILAMAZ satiri ve olaylar.txt'de GOLGE satiri (kar raporu bu satislari "ust sinir" diye ayirabilir)
        private void SatilamazKaydet(Poz p, double fiyat, string etiket)
        {
            try
            {
                Hisse h;
                _hisse.TryGetValue(p.Sembol, out h);
                string et = etiket.Trim().TrimStart('|').Trim();
                GolgeYaz(p, h, "SATILAMAZ", "TETIK", double.NaN, -1, fiyat, double.NaN, et);
                Olay("GOLGE Satilamaz: " + p.Sembol + " (" + p.Id + ") " + p.Dolan + " lot " + Fb(fiyat, 4) + "'den satildi sayildi ama: " + et + " (sanal kar ust sinir)");
            }
            catch (Exception e) { IstisnaYaz("SatilamazKaydet", e); }
        }

        private void DurumYap(Poz p, string durum)
        {
            p.Durum = durum; p.DurumTarihi = _gun;
        }

        private void Kapat(Poz p, DateTime tr, double fiyat, string neden)
        {
            DurumYap(p, "kapandi"); p.CikisTarih = _gun; p.CikisSaat = tr.ToString("HH:mm:ss", CultureInfo.InvariantCulture);
            p.CikisFiyat = fiyat; p.CikisNeden = neden;
            SanalEmirYaz(p, "SATIS", neden, fiyat, p.Dolan);
            try { GolgeKapat(p, fiyat); } catch (Exception e) { IstisnaYaz("GolgeKapat " + p.Sembol, e); }   // v1.21: golge SONUC
        }

        // ------------------------------------------------------------------ kayit

        private void SanalEmirYaz(Poz p, string tur, string aciklama, double fiyat, int lot)
        {
            string yol = Path.Combine(GunKlasoru(), "sanal_emirler.csv");
            var sat = new StringBuilder();
            sat.Append(TrSimdi().ToString("yyyy-MM-dd HH:mm:ss.fff", CultureInfo.InvariantCulture)).Append(';').Append(p.Id).Append(';')
               .Append(p.Bacak).Append(';').Append(p.Sembol).Append(';').Append(tur).Append(';').Append(lot).Append(';')
               .Append(double.IsNaN(fiyat) ? "" : F(Math.Round(fiyat, 4))).Append(';').Append(F(p.Tavan)).Append(';')
               .Append(aciklama.Replace(';', ',')).Append('\n');
            lock (_kilit)
            {
                try
                {
                    bool yeni = !File.Exists(yol);
                    File.AppendAllText(yol, (yeni ? "zaman;id;bacak;sembol;tur;lot;fiyat;tavan;aciklama\n" : "") + sat.ToString(), new UTF8Encoding(false));
                }
                catch (Exception e) { Olay("sanal_emirler yazma hata: " + e.Message); }
            }
            Olay("SANAL " + tur + " " + p.Sembol + " (" + p.Bacak + "): " + aciklama);
        }

        // v1.5: sinyal ve emir anindaki defter (son, onceki fiyat, en iyi alis, ilk 5 satis kademesi). Yeni dosya: <gun>\giris_defter.csv
        private void GirisDefterYaz(Hisse h, string id, string bacak, string olay, double once, DateTime onceT)
        {
            var sb = new StringBuilder();
            sb.Append(TrSimdi().ToString("yyyy-MM-dd HH:mm:ss.fff", CultureInfo.InvariantCulture)).Append(';').Append(id ?? "").Append(';')
              .Append(h.Sembol).Append(';').Append(bacak).Append(';').Append(olay).Append(';').Append(F(h.Son)).Append(';')
              .Append(double.IsNaN(once) ? "" : F(once)).Append(';')
              .Append(onceT == DateTime.MinValue ? "" : onceT.ToString("HH:mm:ss.fff", CultureInfo.InvariantCulture)).Append(';')
              .Append(F(h.Tavan)).Append(';').Append(F(h.AlisFiyat)).Append(';').Append(F(h.AlisLot)).Append(';');
            if (h.SatisF != null)
                for (int i = 0; i < h.SatisF.Count && i < 5; i++)
                    sb.Append(i > 0 ? "|" : "").Append(F(h.SatisF[i])).Append('/').Append(F(h.SatisL[i]));
            sb.Append('\n');
            string yol = Path.Combine(GunKlasoru(), "giris_defter.csv");
            lock (_kilit)
            {
                try
                {
                    bool yeni = !File.Exists(yol);
                    File.AppendAllText(yol, (yeni ? "zaman;id;sembol;bacak;olay;son;once;once_zaman;tavan;alis1;alis1_lot;satis_ilk5\n" : "") + sb.ToString(), new UTF8Encoding(false));
                }
                catch (Exception e) { Olay("giris_defter yazma hata: " + e.Message); }
            }
        }

        private string PozYolu() { return Path.Combine(KlasorYolu, "robot", "pozisyonlar.csv"); }

        private const string PozBaslik = "id;tarih;bacak;sembol;giris_saat;lot;dolan;tutar;tavan;adv_tl;durum;durum_tarihi;cikis_tarih;cikis_saat;cikis_fiyat;cikis_neden;not";

        // v1.4: pozisyonlar.csv'de olmayan kuyruk durumu ayri dosyada (pozisyonlar.csv bicimi degismez)
        private string KuyrukYolu() { return Path.Combine(KlasorYolu, "robot", "kuyruk_durumu.csv"); }

        private const string KuyrukBaslik = "id;emir_kalan;onumuzde;kilitledik;emir_kalan_k;onumuzde_k;iptal_toplam";   // son 3 sutun v1.10

        // Gecici dosyaya yazip yerine koyar. v1.16: File.Replace (eski dosya .bak olarak kalir); desteklenmezse kopya + tasima.
        // Hicbir anda hem asil dosya hem .bak/.tmp yok olmaz; okuma tarafi KurtarmaYolu ile kurtarir.
        private void DosyaYaz(string yol, string icerik)
        {
            string gecici = yol + ".tmp", yedek = yol + ".bak";
            // v1.26 (K2.7): gecici dosya diske bosaltilir (Flush(true)), sonra yerine konur
            var bayt = new UTF8Encoding(false).GetBytes(icerik);
            using (var fs = new FileStream(gecici, FileMode.Create, FileAccess.Write))
            {
                fs.Write(bayt, 0, bayt.Length);
                fs.Flush(true);
            }
            if (!File.Exists(yol)) { File.Move(gecici, yol); return; }
            try { File.Replace(gecici, yol, yedek); }
            catch (Exception)
            {
                File.Copy(yol, yedek, true);
                File.Delete(yol);
                File.Move(gecici, yol);
            }
        }

        // v1.16: asil dosya yoksa basligi dogru .tmp (yazilmis ama yerine konamamis) ya da .bak (bir onceki surum) kullanilir
        // v1.26 (K2.7): asil dosya var ama ilk satiri baslik degilse (bos/bozuk dosya) de bozuk sayilir ve .tmp/.bak denenir.
        // Kurtarilacak dosya yoksa bozuk asil dosya yine okunur (bozuk = true; satir satir, okunamayanlar sayilir).
        private string KurtarmaYolu(string yol, string baslik, out bool bozuk)
        {
            bozuk = false;
            if (File.Exists(yol))
            {
                string ilk = null;
                try { ilk = File.ReadLines(yol).FirstOrDefault(); } catch (Exception e) { Olay("Baslik okuma hata " + yol + ": " + e.Message); }
                if (ilk != null && ilk.Trim() == baslik) return yol;
                bozuk = true;
                Olay("UYARI: " + Path.GetFileName(yol) + " basligi bozuk ya da dosya bos (ilk satir: "
                     + (ilk == null ? "yok" : (ilk.Length > 60 ? ilk.Substring(0, 60) : ilk)) + "); .tmp/.bak deneniyor.");
            }
            foreach (var aday in new[] { yol + ".tmp", yol + ".bak" })
            {
                try
                {
                    string ilkA = File.Exists(aday) ? File.ReadLines(aday).FirstOrDefault() : null;
                    if (ilkA != null && ilkA.Trim() == baslik)
                    {
                        Olay("UYARI: " + Path.GetFileName(yol) + (bozuk ? " bozuk" : " yok") + "; " + Path.GetFileName(aday) + " dosyasindan kurtarildi.");
                        return aday;
                    }
                }
                catch (Exception e) { Olay("Kurtarma okuma hata " + aday + ": " + e.Message); }
            }
            return bozuk ? yol : null;
        }

        private void PozisyonlariYaz()
        {
            var kd = new StringBuilder(KuyrukBaslik + "\n");
            foreach (var p in _poz)
            {
                if (p.Durum == "kapandi") continue;
                kd.Append(p.Id).Append(';').Append(p.EmirKalan).Append(';').Append(double.IsNaN(p.Onumuzde) ? "" : F(Math.Round(p.Onumuzde)))
                  .Append(';').Append(p.Kilitledik ? 1 : 0).Append(';').Append(p.EmirKalanK).Append(';')
                  .Append(double.IsNaN(p.OnumuzdeK) ? "" : F(Math.Round(p.OnumuzdeK))).Append(';').Append(F(Math.Round(p.IptalToplam))).Append('\n');
            }
            var sb = new StringBuilder(PozBaslik + "\n");
            foreach (var p in _poz)
            {
                // kapanan pozisyonlar 10 gun tutulur (aksam karsilastirmasi icin), sonra dosyadan duser
                sb.Append(p.Id).Append(';').Append(p.Tarih).Append(';').Append(p.Bacak).Append(';').Append(p.Sembol).Append(';')
                  .Append(p.GirisSaat).Append(';').Append(p.Lot).Append(';').Append(p.Dolan).Append(';').Append(F(Math.Round(p.Tutar, 2))).Append(';')
                  .Append(F(p.Tavan)).Append(';').Append(double.IsNaN(p.AdvTL) ? "" : F(Math.Round(p.AdvTL))).Append(';').Append(p.Durum).Append(';')
                  .Append(p.DurumTarihi ?? "").Append(';').Append(p.CikisTarih ?? "").Append(';').Append(p.CikisSaat ?? "").Append(';')
                  .Append(double.IsNaN(p.CikisFiyat) ? "" : F(Math.Round(p.CikisFiyat, 4))).Append(';').Append((p.CikisNeden ?? "").Replace(';', ','))
                  .Append(';').Append((p.Not ?? "").Replace(';', ',')).Append('\n');
            }
            lock (_kilit)
            {
                try { DosyaYaz(PozYolu(), sb.ToString()); }
                catch (Exception e) { Olay("pozisyonlar.csv yazma hata: " + e.Message); }
                try { DosyaYaz(KuyrukYolu(), kd.ToString()); }
                catch (Exception e) { Olay("kuyruk_durumu.csv yazma hata: " + e.Message); }
            }
        }

        private void PozisyonlariOku()
        {
            _poz.Clear();
            bool bozuk;
            string yol = KurtarmaYolu(PozYolu(), PozBaslik, out bozuk);
            if (yol == null) { KuyrukDurumuOku(); return; }
            int kisa = 0, hatali = 0;
            try
            {
                var bugun = DateTime.ParseExact(_gun, "yyyy-MM-dd", CultureInfo.InvariantCulture);
                var satirlar = File.ReadAllLines(yol);
                for (int i = 0; i < satirlar.Length; i++)
                {
                    var sat = satirlar[i];
                    if (i == 0 && sat.Trim() == PozBaslik) continue;   // baslik (bozuk dosyada ilk satir veri olabilir)
                    if (sat.Trim().Length == 0) continue;
                    var c = sat.Split(';');
                    if (c.Length < 17) { kisa++; continue; }   // v1.26 (K2.7): sayilir, dongu kesilmez
                    try
                    {
                        var p = new Poz
                        {
                            Id = c[0], Tarih = c[1], Bacak = c[2], Sembol = c[3], GirisSaat = c[4],
                            Lot = int.Parse(c[5], CultureInfo.InvariantCulture), Dolan = int.Parse(c[6], CultureInfo.InvariantCulture),
                            Tutar = Sayi(c[7]), Tavan = Sayi(c[8]), AdvTL = Sayi(c[9]), Durum = c[10], DurumTarihi = c[11], CikisTarih = c[12],
                            CikisSaat = c[13], CikisFiyat = Sayi(c[14]), CikisNeden = c[15], Not = c[16]
                        };
                        // kapanan pozisyonlar 10 gun tutulur (aksam karsilastirmasi icin), sonra dosyadan duser
                        DateTime ct;
                        if (p.Durum == "kapandi" && DateTime.TryParseExact(p.CikisTarih ?? "", "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out ct)
                            && (bugun - ct).TotalDays > 10) continue;
                        _poz.Add(p);
                    }
                    catch (Exception) { hatali++; }   // v1.26: hatali satir tek basina atlanir
                }
                _gunlukGiris = _poz.Count(p => p.Tarih == _gun);
            }
            catch (Exception e) { Olay("pozisyonlar.csv okuma hata: " + e.Message); }
            if (kisa + hatali > 0 || bozuk) { try { BozukKopya(kisa, hatali, bozuk); } catch (Exception e) { Olay("bozuk kopya hata: " + e.Message); } }
            KuyrukDurumuOku();
            if (yol != PozYolu()) PozisyonlariYaz();   // kurtarilan icerigi asil dosyaya geri yaz
        }

        // ------------------------------------------------------------------ pozisyon dosyasi surekliligi (v1.26, K2.7)

        private string SonDurumYolu() { return Path.Combine(KlasorYolu, "robot", "son_durum.txt"); }

        // Bir satir bile okunamadiysa ya da baslik bozuksa asil dosya, yeniden yazilmadan once robot\pozisyonlar_bozuk_<zaman>.csv'ye
        private void BozukKopya(int kisa, int hatali, bool bozuk)
        {
            string hedef = Path.Combine(KlasorYolu, "robot", "pozisyonlar_bozuk_" + TrSimdi().ToString("yyyyMMdd_HHmmss", CultureInfo.InvariantCulture) + ".csv");
            if (File.Exists(PozYolu())) File.Copy(PozYolu(), hedef, true);
            string m = "UYARI pozisyonlar.csv: " + (kisa + hatali) + " satir okunamadi (kisa " + kisa + ", hatali " + hatali + ")" + (bozuk ? ", baslik bozuk" : "")
                       + "; kopya " + hedef;
            Olay(m); EkranaYaz(m);
        }

        // KapanisOku sonunda: gunluk yedek (robot\yedek\pozisyonlar_<gun>.csv) ve son_durum.txt
        private void GunSonuYedek()
        {
            string kl = Path.Combine(KlasorYolu, "robot", "yedek");
            Directory.CreateDirectory(kl);
            lock (_kilit) { if (File.Exists(PozYolu())) File.Copy(PozYolu(), Path.Combine(kl, "pozisyonlar_" + _gun + ".csv"), true); }
            SonDurumYaz();
        }

        // robot\son_durum.txt: dosyadaki butun kimlikler (acik ve kapali; kapalilar kapanis tarihiyle). Veri kaybi tespit edildiyse
        // yazilmaz (kontrol Ali dosyayi duzeltip yeniden baslatinca tekrar yapilsin; kayip kabul edilecekse dosya silinir).
        private void SonDurumYaz()
        {
            if (_veriKaybi || string.IsNullOrEmpty(_gun)) return;
            var sb = new StringBuilder("id;cikis_tarih\n");
            foreach (var p in _poz) sb.Append(p.Id).Append(';').Append(p.Durum == "kapandi" ? (p.CikisTarih ?? "") : "").Append('\n');
            lock (_kilit)
            {
                try { DosyaYaz(SonDurumYolu(), sb.ToString()); }
                catch (Exception e) { Olay("son_durum.txt yazma hata: " + e.Message); }
            }
        }

        // GunKontrol -> PozisyonlariOku sonrasi: son_durum.txt'de olup bellekte hic olmayan kimlik varsa veri kaybi (yeni giris durur).
        // Kapanisi 10 gunden eski kimlikler (pozisyonlar.csv'den normal olarak duser) karsilastirilmaz.
        private void SurekliKontrol()
        {
            _veriKaybi = false;
            string yol = SonDurumYolu();
            if (!File.Exists(yol)) return;
            var bugun = DateTime.ParseExact(_gun, "yyyy-MM-dd", CultureInfo.InvariantCulture);
            // v1.30: son_durum.txt 10 gunden eskiyse (robot uzun sure calismadi ya da arada eski surum calisti) o tarihte acik olan
            // pozisyonlar kapanip dosyadan normal yolla dusmus olabilir: karsilastirma yanlis "veri kaybi" verir, yapilmaz.
            DateTime yazildi = File.GetLastWriteTimeUtc(yol).AddHours(3).Date;
            if ((bugun - yazildi).TotalDays > 10)
            {
                Olay("son_durum.txt " + yazildi.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture) + " tarihli (10 gunden eski): sureklilik kontrolu yapilmadi; KapanisOku'da yenilenecek.");
                return;
            }
            var eksik = new List<string>();
            foreach (var sat in File.ReadAllLines(yol).Skip(1))
            {
                var c = sat.Split(';');
                string id = c[0].Trim();
                if (id.Length == 0) continue;
                DateTime ct;
                if (c.Length >= 2 && DateTime.TryParseExact(c[1].Trim(), "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out ct)
                    && (bugun - ct).TotalDays > 10) continue;
                if (!_poz.Any(x => x.Id == id)) eksik.Add(id);
            }
            if (eksik.Count == 0) return;
            _veriKaybi = true;
            foreach (var id in eksik.Take(20)) Olay("UYARI: dun kayitli " + id + " kimligi bugun okunamadi");
            string m = "UYARI VERI KAYBI: son_durum.txt'deki " + eksik.Count + " kimlik pozisyonlar.csv'de yok; yeni giris durduruldu. Dosyayi duzeltip robotu"
                       + " yeniden baslatin; kayip bilerek kabul edilecekse robot\\son_durum.txt silinsin.";
            Olay(m); EkranaYaz(m);
        }

        // v1.4: bugunku kuyruktaki emirlerin kalan lotu, ondeki lot ve kilitledik bayragi. Dosya yoksa (eski surum) kalan lot
        // lot - dolan alinir, kuyruk sirasi bilinmez (ilk kilitli turda kuyrugun sonuna konur).
        private void KuyrukDurumuOku()
        {
            var d = new Dictionary<string, string[]>();
            try
            {
                bool kb;
                string ky = KurtarmaYolu(KuyrukYolu(), KuyrukBaslik, out kb);   // v1.16; v1.26 baslik kontrolu
                if (ky != null)
                {
                    var satirlar = File.ReadAllLines(ky);
                    for (int i = 0; i < satirlar.Length; i++)
                    {
                        if (i == 0 && satirlar[i].Trim() == KuyrukBaslik) continue;
                        var c = satirlar[i].Split(';');
                        if (c.Length >= 4 && c[0] != "id") d[c[0]] = c;
                    }
                }
            }
            catch (Exception e) { Olay("kuyruk_durumu.csv okuma hata: " + e.Message); }
            foreach (var p in _poz)
            {
                if ((p.Durum != "kuyrukta" && p.Durum != "acik") || p.Tarih != _gun) continue;
                string[] c;
                int ek, ekk;
                if (d.TryGetValue(p.Id, out c) && int.TryParse(c[1], NumberStyles.Integer, CultureInfo.InvariantCulture, out ek))
                {
                    p.EmirKalan = ek; p.Onumuzde = Sayi(c[2]); p.Kilitledik = c[3] == "1";
                    // v1.10 sutunlari (yoksa kotumser model iyimserden baslar)
                    p.EmirKalanK = c.Length >= 7 && int.TryParse(c[4], NumberStyles.Integer, CultureInfo.InvariantCulture, out ekk) ? ekk : p.EmirKalan;
                    p.OnumuzdeK = c.Length >= 7 ? Sayi(c[5]) : p.Onumuzde;
                    p.IptalToplam = c.Length >= 7 && !double.IsNaN(Sayi(c[6])) ? Sayi(c[6]) : 0;
                    if (p.Durum == "acik" && p.EmirKalanK <= 0) continue;
                    Olay(p.Sembol + " (" + p.Id + ") kuyruk durumu geri yuklendi: kalan " + p.EmirKalan + " lot, onde "
                         + (double.IsNaN(p.Onumuzde) ? "bilinmiyor" : ((long)p.Onumuzde).ToString(CultureInfo.InvariantCulture)) + " (kapali kalinan surede dolum sayilmadi)");
                }
                else if (p.Durum == "kuyrukta")
                {
                    p.EmirKalan = Math.Max(0, p.Lot - p.Dolan); p.Onumuzde = double.NaN;
                    p.EmirKalanK = p.EmirKalan; p.OnumuzdeK = double.NaN;
                    Olay(p.Sembol + " (" + p.Id + ") kuyruk durumu dosyada yok: kalan " + p.EmirKalan + " lot sayildi, kuyruk sirasi ilk kilitli turda belirlenecek");
                }
            }
        }

        private void Nabiz(DateTime tr)
        {
            int dk = tr.Minute;
            if (dk == _nabizDk || dk % 10 != 0) return;
            _nabizDk = dk;
            var t = tr.TimeOfDay;
            if (t >= new TimeSpan(9, 50, 0) && t <= new TimeSpan(18, 20, 0))
                Olay("Nabiz: aday " + _hisse.Values.Count(h => h.Aday) + ", bugun giris " + _gunlukGiris + ", acik " + _poz.Count(p => p.Durum != "kapandi")
                 + ", hazirlik " + (_hazirlikVar ? "var" : "YOK") + ", kopya hatasi " + _kopyaHata + ", yirtik defter " + _defterHata
                 + ", supheli kilit " + _supheliKilit + ", capraz defter " + _caprazDefter + ", donuk sn toplam " + F(Math.Round(DonukSn(tr))) + ", istisna " + _istisna
                 + " | tur " + _turSay + ", ort " + (_turSay > 0 ? _turToplamMs / _turSay : 0) + " ms, en uzun " + _enUzunMs + " ms, >500 ms " + _yavasTur
                 + ", atlanan " + _atlananTur);
            System.Threading.Interlocked.Exchange(ref _atlananTur, 0);   // sayaclar her 10 dk sifirlanir (seans disinda da)
            _kopyaHata = _defterHata = _supheliKilit = _istisna = _caprazDefter = 0;
            _turSay = _yavasTur = 0; _enUzunMs = _turToplamMs = 0;
        }

        // ------------------------------------------------------------------ yardimcilar

        // v1.11: istisna kaydi. Ayni yer (adim ya da adim + hisse) icin gunde en fazla 3 ayrintili satir; sayac nabizda.
        private void IstisnaYaz(string yer, Exception e)
        {
            _istisna++;
            int n;
            _istisnaSay.TryGetValue(yer, out n);
            _istisnaSay[yer] = n + 1;
            if (n < 3) Olay("HATA " + yer + ": " + e.Message + (n == 0 ? " " + e.StackTrace : "") + (n == 2 ? " (bu yer icin bugun baska ayrinti yazilmayacak; sayi nabizda)" : ""));
        }

        private double Veri(string s, SymbolUpdateField alan)
        {
            try { return (double)GetMarketData(s, alan); } catch { return 0; }
        }

        private static double Adim(double p)
        {
            if (p < 20) return 0.01; if (p < 50) return 0.02; if (p < 100) return 0.05; if (p < 250) return 0.10;
            if (p < 500) return 0.25; if (p < 1000) return 0.50; if (p < 2500) return 1.00; return 2.50;
        }

        // Liste anlik kopyasi; es zamanli degisimde birkac kez dener, olmazsa null
        private static T[] Kopya<T>(IEnumerable<T> kaynak)
        {
            if (kaynak == null) return null;
            for (int i = 0; i < 5; i++)
            {
                try { return kaynak.ToArray(); }
                catch (InvalidOperationException) { }
                catch (ArgumentException) { }
                catch (IndexOutOfRangeException) { }
            }
            return null;
        }

        private static double Sayi(string s)
        {
            double v;
            if (string.IsNullOrWhiteSpace(s)) return double.NaN;
            return double.TryParse(s, NumberStyles.Float, CultureInfo.InvariantCulture, out v) ? v : double.NaN;
        }

        private static string F(double v) { return v.ToString("R", CultureInfo.InvariantCulture); }

        private static string TL(double v) { return Math.Round(v).ToString("N0", CultureInfo.GetCultureInfo("tr-TR")) + " TL"; }

        private void Olay(string m)
        {
            try
            {
                string kl = string.IsNullOrEmpty(_gun) ? Path.Combine(KlasorYolu, "robot") : GunKlasoru();
                Directory.CreateDirectory(kl);
                lock (_kilit) { File.AppendAllText(Path.Combine(kl, "olaylar.txt"), TrSimdi().ToString("yyyy-MM-dd HH:mm:ss.fff", CultureInfo.InvariantCulture) + " " + m + "\r\n", new UTF8Encoding(false)); }
            }
            catch { }
        }
    }
}
