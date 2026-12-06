// TavanKayit v2: Matriks IQ AlgoTrader icin derinlik + islem kayit algosu (emir GONDERMEZ).
// Tipli erisim; API adlari MatriksIQ 6.0 uzerinde diag ciktisiyla dogrulandi.
// Kurulum: IQ Algo'daki TavanKayit stratejisinde editorun TAMAMINI bu dosyayla degistirin.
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
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace Matriks.Lean.Algotrader
{
    public class TavanKayit : MatriksAlgo
    {
        // Izlenecek hisseler. Bos birakilirsa koddaki tum BIST hisse listesi kullanilir.
        // "TUMU" (varsayilan) ya da bos: koddaki tum BIST listesi. Matriks bos alani kabul etmedigi icin
        // varsayilan TUMU; boylece her calistirmada liste yapistirmak gerekmez.
        [Parameter("TUMU")]
        public string Semboller;

        // Son fiyat tavana bu yuzde kadar yaklasinca derinlik ve islem kaydi baslar.
        [Parameter(5)]
        public int TavanaUzaklikYuzde;

        // Kaydedilecek kademe sayisi (her taraf).
        [Parameter(25)]
        public int KademeSayisi;

        [Parameter("C:\\TavanData")]
        public string KlasorYolu;

        // Matriks'in zorunlu sembol alani. TEK sembol secin (or. THYAO): her secilen sembol
        // stratejinin ayri bir kopyasini calistirir. Izlenen liste "Semboller" alanindan gelir.
        [SymbolParameter("THYAO")]
        public string Symbol;

        [Parameter(SymbolPeriod.Day)]
        public SymbolPeriod SymbolPeriod;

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

        private readonly object _kilit = new object();
        private StreamWriter _derinlikYaz, _islemYaz, _tickYaz, _olayYaz;
        private string _gun, _derinlikDilim;
        private List<string> _liste = new List<string>();
        private readonly HashSet<string> _aktif = new HashSet<string>();
        private readonly Dictionary<string, string> _sonImza = new Dictionary<string, string>();
        private readonly Dictionary<string, decimal> _sonToplamAdet = new Dictionary<string, decimal>();
        private int _tik;
        private readonly HashSet<string> _derinlikTeshis = new HashSet<string>();
        // Nabiz: dakikada bir olaylar.txt'ye timer/derinlik/tick sayaclari (veri akisi yavaslamasini teshis icin)
        private int _nbTimer, _nbDerinlik, _nbTick; private long _nbMaksMs; private int _nbDakika = -1;
        private int _tickOrnek, _tickSembolsuz;

        public override void OnInit()
        {
            _liste = (string.IsNullOrWhiteSpace(Semboller) || Semboller.Trim().ToUpperInvariant() == "TUMU" ? TumListe : Semboller)
                .Split(new[] { ' ', ',', ';', '\n', '\r', '\t' }, StringSplitOptions.RemoveEmptyEntries)
                .Select(s => s.Trim().ToUpperInvariant()).Distinct().ToList();
            DosyalariAc();
            AddSymbol(Symbol, SymbolPeriod);
            // Matriks derinlik ve tick aboneliklerini yalnizca OnInit icinde kabul ediyor
            // (v2'de sonradan acilan abonelikler bos dondu). Bu yuzden hepsi burada acilir;
            // dosyaya yalnizca tavana yaklasan ("aktif") hisseler yazilir.
            int ok = 0, okDer = 0, okTick = 0;
            foreach (var s in _liste)
            {
                try { AddSymbolMarketData(s); ok++; }
                catch (Exception e) { Olay("AddSymbolMarketData hata " + s + ": " + e.Message); }
                try { AddSymbolMarketDepth(s); okDer++; }
                catch (Exception e) { Olay("AddSymbolMarketDepth hata " + s + ": " + e.Message); }
                try { AddSymbolTickData(s); okTick++; }
                catch (Exception e) { Olay("AddSymbolTickData hata " + s + ": " + e.Message); }
            }
            Olay("TavanKayit v6 basladi. Abonelik: piyasa " + ok + ", derinlik " + okDer + ", tick " + okTick
                 + " / " + _liste.Count + ", tavana uzaklik esigi %" + TavanaUzaklikYuzde);
            SetTimerIntervalMS(500);
            WorkWithPermanentSignal(false);
            Debug("TavanKayit v6 basladi. Sembol: " + _liste.Count + ", klasor: " + KlasorYolu);
        }

        public override void OnTimer()
        {
            try
            {
                var sw = System.Diagnostics.Stopwatch.StartNew();
                NabizKontrol();
                GunKontrol();
                DerinlikDilimKontrol();
                _tik++;
                if (_tik % 10 == 1) TavanaYaklasanlariBul();   // ~5 saniyede bir tarama
                foreach (var s in _aktif) { DerinlikKaydet(s); IslemKaydet(s); }
                if (_tik % 20 == 0) Flush();
                _nbTimer++;
                if (sw.ElapsedMilliseconds > _nbMaksMs) _nbMaksMs = sw.ElapsedMilliseconds;
            }
            catch (Exception e) { Olay("OnTimer hata: " + e.Message); }
        }

        private void NabizKontrol()
        {
            int dk = DateTime.Now.Minute;
            if (dk == _nbDakika) return;
            if (_nbDakika >= 0 && _aktif.Count > 0)
                Olay("Nabiz: timer=" + _nbTimer + " (beklenen ~120), en uzun tur=" + _nbMaksMs + " ms, derinlik degisimi=" + _nbDerinlik
                     + ", tick=" + _nbTick + ", aktif=" + _aktif.Count);
            _nbDakika = dk; _nbTimer = _nbDerinlik = _nbTick = 0; _nbMaksMs = 0;
        }

        public override void OnStopped()
        {
            Olay("Durduruldu.");
            lock (_kilit) { Kapat(); }
        }

        private void TavanaYaklasanlariBul()
        {
            // Seans disinda (Turkiye saati 09:40 oncesi, 18:00 sonrasi) Matriks son fiyat/tavan
            // alanlarini degistirdigi icin neredeyse tum liste "tavana yakin" gorunuyor; yeni kayit acma.
            var tr = DateTime.UtcNow.AddHours(3).TimeOfDay;
            if (tr < new TimeSpan(9, 40, 0) || tr >= new TimeSpan(18, 0, 0)) return;
            foreach (var s in _liste)
            {
                if (_aktif.Contains(s)) continue;
                decimal son, tavan;
                try { son = GetMarketData(s, SymbolUpdateField.Last); tavan = GetMarketData(s, SymbolUpdateField.LimitUp); }
                catch { continue; }
                if (son <= 0 || tavan <= 0) continue;
                if (son >= tavan * (1m - TavanaUzaklikYuzde / 100m))
                {
                    _aktif.Add(s);
                    Olay("Kayda alindi: " + s + " son=" + F(son) + " tavan=" + F(tavan));
                }
            }
        }

        // Islem akisi (time & sales): her islem JSON olarak islem_akisi.jsonl dosyasina yazilir.
        public override void OnTickDataReceived(AlgoTickData tickData)
        {
            try
            {
                if (tickData == null) return;
                var j = JObject.FromObject(tickData);
                string json = j.ToString(Newtonsoft.Json.Formatting.None);
                if (_tickOrnek < 3) { _tickOrnek++; Olay("Tick ornegi: " + json); }
                string sym = null;
                foreach (var p in j.Properties())
                    if (p.Name.IndexOf("Symbol", StringComparison.OrdinalIgnoreCase) >= 0 && p.Value.Type == JTokenType.String)
                    { sym = ((string)p.Value).ToUpperInvariant(); break; }
                if (sym == null) { if (++_tickSembolsuz > 2000) return; }   // sembol alani bulunamazsa sinirli yaz
                else if (!_aktif.Contains(sym)) return;
                _nbTick++;
                Yaz(_tickYaz, "{\"t\":\"" + Simdi() + "\",\"d\":" + json + "}");
            }
            catch (Exception e) { Olay("Tick yazma hata: " + e.Message); }
        }

        private void DerinlikKaydet(string s)
        {
            MarketDepth d;
            try { d = GetMarketDepth(s); } catch (Exception e) { Olay("Derinlik okuma hata " + s + ": " + e.Message); return; }
            if (_derinlikTeshis.Add(s))
            {
                int nb = d == null || d.BidRows == null ? -1 : d.BidRows.Count;
                int na = d == null || d.AskRows == null ? -1 : d.AskRows.Count;
                string ilk = nb > 0 && d.BidRows[0] != null ? F(d.BidRows[0].Price) + "/" + F(d.BidRows[0].Size) + "/" + d.BidRows[0].OrderCount : "-";
                Olay("Derinlik ilk okuma " + s + ": alis satir=" + nb + ", satis satir=" + na + ", alis1=" + ilk);
            }
            if (d == null) return;
            var imza = new StringBuilder();
            var cikti = new StringBuilder();
            string ts = Simdi();
            Kademeler(d.BidRows, "A", s, ts, imza, cikti);
            Kademeler(d.AskRows, "S", s, ts, imza, cikti);
            string yeni = imza.ToString(), eski;
            if (_sonImza.TryGetValue(s, out eski) && eski == yeni) return;
            _sonImza[s] = yeni;
            _nbDerinlik++;
            if (cikti.Length > 0) Yaz(_derinlikYaz, cikti.ToString().TrimEnd('\n'));
        }

        private void Kademeler(IList<MarketDepthRow> satirlar, string taraf, string s, string ts, StringBuilder imza, StringBuilder cikti)
        {
            if (satirlar == null) return;
            int n = Math.Min(KademeSayisi, satirlar.Count);
            for (int i = 0; i < n; i++)
            {
                var r = satirlar[i];
                if (r == null || (r.Price == 0 && r.Size == 0)) continue;   // bos kademe
                imza.Append(taraf).Append(i).Append(r.Price).Append('|').Append(r.Size).Append('|').Append(r.OrderCount).Append(';');
                cikti.Append(ts).Append(';').Append(s).Append(';').Append(taraf).Append(';').Append(i + 1)
                     .Append(';').Append(F(r.Price)).Append(';').Append(F(r.Size)).Append(';').Append(r.OrderCount).Append('\n');
            }
        }

        // Toplam islem adedi degistiyse son islemin bilgilerini yazar (500 ms'de bir bakar).
        private void IslemKaydet(string s)
        {
            decimal toplam;
            try { toplam = GetMarketData(s, SymbolUpdateField.TotalSize); } catch { return; }
            decimal eski;
            if (_sonToplamAdet.TryGetValue(s, out eski) && eski == toplam) return;
            _sonToplamAdet[s] = toplam;
            var sat = new StringBuilder();
            sat.Append(Simdi()).Append(';').Append(s)
               .Append(';').Append(F(Veri(s, SymbolUpdateField.Last)))
               .Append(';').Append(F(Veri(s, SymbolUpdateField.LastSize)))
               .Append(';').Append(F(toplam))
               .Append(';').Append(Metin(s, SymbolUpdateField.Time))
               .Append(';').Append(Metin(s, SymbolUpdateField.Alan))
               .Append(';').Append(Metin(s, SymbolUpdateField.Satan))
               .Append(';').Append(F(Veri(s, SymbolUpdateField.LimitUp)))
               .Append(';').Append(F(Veri(s, SymbolUpdateField.BidEmir)))
               .Append(';').Append(F(Veri(s, SymbolUpdateField.AskEmir)));
            Yaz(_islemYaz, sat.ToString());
        }

        private decimal Veri(string s, SymbolUpdateField alan)
        {
            try { return GetMarketData(s, alan); } catch { return 0; }
        }

        private string Metin(string s, SymbolUpdateField alan)
        {
            try { return (GetMarketDataAsString(s, alan) ?? "").Replace(';', ','); } catch { return ""; }
        }

        // ---------- dosya ve bicim yardimcilari ----------
        private static string F(decimal v) { return v.ToString(CultureInfo.InvariantCulture); }

        private static string Simdi() { return DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff", CultureInfo.InvariantCulture); }

        private void GunKontrol()
        {
            if (_gun != DateTime.Now.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture))
            {
                lock (_kilit) { Kapat(); DosyalariAc(); }
                _aktif.Clear(); _derinlikTeshis.Clear(); _sonImza.Clear(); _sonToplamAdet.Clear();
            }
        }

        // Derinlik dosyasi yarim saatlik dilimlere bolunur (derinlik_1000.csv, derinlik_1030.csv ...):
        // tam gun tek dosya ~1,5 GB oluyor ve aktarim/analiz icin cok buyuk.
        private static string DerinlikDilimi()
        {
            var t = DateTime.Now;
            return t.ToString("HH", CultureInfo.InvariantCulture) + (t.Minute < 30 ? "00" : "30");
        }

        private void DerinlikDilimKontrol()
        {
            var d = DerinlikDilimi();
            if (d == _derinlikDilim) return;
            lock (_kilit)
            {
                try { if (_derinlikYaz != null) { _derinlikYaz.Flush(); _derinlikYaz.Dispose(); } } catch { }
                _derinlikDilim = d;
                _derinlikYaz = Ac(Path.Combine(KlasorYolu, _gun, "derinlik_" + d + ".csv"), "zaman;sembol;taraf;kademe;fiyat;lot;emir");
            }
        }

        private void DosyalariAc()
        {
            _gun = DateTime.Now.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);
            var klasor = Path.Combine(KlasorYolu, _gun);
            Directory.CreateDirectory(klasor);
            _derinlikDilim = DerinlikDilimi();
            _derinlikYaz = Ac(Path.Combine(klasor, "derinlik_" + _derinlikDilim + ".csv"), "zaman;sembol;taraf;kademe;fiyat;lot;emir");
            _islemYaz = Ac(Path.Combine(klasor, "islem.csv"), "zaman;sembol;son_fiyat;son_adet;toplam_adet;islem_saati;alan;satan;tavan;alis_emir;satis_emir");
            _tickYaz = Ac(Path.Combine(klasor, "islem_akisi.jsonl"), null);
            _olayYaz = Ac(Path.Combine(klasor, "olaylar.txt"), null);
        }

        private static StreamWriter Ac(string yol, string baslik)
        {
            bool yeni = !File.Exists(yol);
            var w = new StreamWriter(yol, true, new UTF8Encoding(false), 1 << 16);
            if (yeni && baslik != null) w.WriteLine(baslik);
            return w;
        }

        private void Yaz(StreamWriter w, string satir)
        {
            if (w == null) return;
            lock (_kilit) { try { w.WriteLine(satir); } catch { } }
        }

        private void Olay(string m) { Yaz(_olayYaz, Simdi() + " " + m); }

        private void Flush()
        {
            lock (_kilit)
            {
                foreach (var w in new[] { _derinlikYaz, _islemYaz, _tickYaz, _olayYaz })
                    try { if (w != null) w.Flush(); } catch { }
            }
        }

        private void Kapat()
        {
            foreach (var w in new[] { _derinlikYaz, _islemYaz, _tickYaz, _olayYaz })
                try { if (w != null) { w.Flush(); w.Dispose(); } } catch { }
            _derinlikYaz = _islemYaz = _tickYaz = _olayYaz = null;
        }
    }
}
