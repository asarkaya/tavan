// TavanKayit: Matriks IQ AlgoTrader icin derinlik + islem kayit algosu (emir GONDERMEZ).
// Kurulum: IQ Algo > yeni strateji sihirbazinda adi "TavanKayit" olan bos bir strateji olusturun,
// sihirbazin urettigi "using" satirlarini KORUYUN, sinif govdesini bu dosyadaki sinifla degistirin.
// Matriks'in API adlari dokumanlarda tutarsiz oldugu icin derinlik/piyasa verisi cagrilari
// reflection ile yapiliyor; ilk calismada API'yi C:\TavanData\<tarih>\diag.txt dosyasina doker.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;

namespace Matriks.Lean.Algotrader
{
    public class TavanKayit : MatriksAlgo
    {
        // Bos birakilirsa asagidaki tum BIST hisse listesi kullanilir. Ornek: "THYAO,GARAN,ASELS"
        [Parameter("")]
        public string Semboller;

        // Derinlik bu yuzde ve ustu gunluk yukseliste (tavana yaklasirken) aboneye alinir.
        // Gunluk degisim okunamazsa tum listeye derinlik aboneligi acilir.
        [Parameter(5)]
        public int DerinlikEsikYuzde;

        // Kaydedilecek kademe sayisi (her taraf).
        [Parameter(25)]
        public int KademeSayisi;

        [Parameter("C:\\TavanData")]
        public string KlasorYolu;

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
        private StreamWriter _derinlikYaz, _islemYaz, _olayYaz;
        private string _gun;
        private List<string> _liste = new List<string>();
        private readonly HashSet<string> _derinlikAbone = new HashSet<string>();
        private readonly Dictionary<string, string> _sonImza = new Dictionary<string, string>();
        private readonly Dictionary<int, string> _idSembol = new Dictionary<int, string>();
        private MethodInfo _mDerinlikAbone, _mDerinlikGetir, _mPiyasaGetir, _mSembolId;
        private Type _alanTipi;
        private object _alanSon, _alanYuzde, _alanTavan;
        private bool _islemDokuldu, _derinlikDokuldu, _hepsineDerinlik;
        private int _tik;

        public override void OnInit()
        {
            _liste = (string.IsNullOrWhiteSpace(Semboller) ? TumListe : Semboller)
                .Split(new[] { ' ', ',', ';', '\n', '\r', '\t' }, StringSplitOptions.RemoveEmptyEntries)
                .Select(s => s.Trim().ToUpperInvariant()).Distinct().ToList();
            DosyalariAc();
            ApiKesfet();
            int ok = 0;
            foreach (var s in _liste)
            {
                try { AddSymbol(s, SymbolPeriod); ok++; }
                catch (Exception e) { Olay("AddSymbol hata " + s + ": " + e.Message); }
            }
            Olay("AddSymbol tamam: " + ok + "/" + _liste.Count);
            if (_mPiyasaGetir == null || _alanYuzde == null)
            {
                _hepsineDerinlik = true;
                Olay("Gunluk degisim alani bulunamadi, tum listeye derinlik aboneligi aciliyor.");
                foreach (var s in _liste) DerinlikAboneOl(s);
            }
            SetTimerInterval(1);
            TryInvoke("SetTimerIntervalMS", 500);
            WorkWithPermanentSignal(false);
            Debug("TavanKayit basladi. Sembol: " + _liste.Count + ", klasor: " + KlasorYolu);
        }

        public override void OnInitCompleted()
        {
            if (_mSembolId != null)
                foreach (var s in _liste)
                {
                    try { var id = Convert.ToInt32(_mSembolId.Invoke(this, new object[] { s })); _idSembol[id] = s; }
                    catch { }
                }
            Olay("Sembol id eslesmesi: " + _idSembol.Count);
        }

        public override void OnDataUpdate(BarDataEventArgs barData)
        {
            try
            {
                if (!_islemDokuldu) { _islemDokuldu = true; NesneDok("BarDataEventArgs", barData); }
                object id = Ozellik(barData, "SymbolId");
                string sembol = null;
                if (id != null) { int i; if (int.TryParse(id.ToString(), out i)) _idSembol.TryGetValue(i, out sembol); }
                var sat = new StringBuilder();
                sat.Append(Simdi()).Append(';').Append(sembol ?? "").Append(';').Append(id)
                   .Append(';').Append(F(Ozellik(barData, "LastPrice")))
                   .Append(';').Append(F(Ozellik(barData, "LastQuantity")))
                   .Append(';').Append(F(Ozellik(barData, "LastTickTime")))
                   .Append(';').Append(F(Ozellik(barData, "IsNewBar")));
                Yaz(_islemYaz, sat.ToString());
            }
            catch (Exception e) { Olay("OnDataUpdate hata: " + e.Message); }
        }

        public override void OnTimer()
        {
            try
            {
                GunKontrol();
                _tik++;
                if (!_hepsineDerinlik && _tik % 5 == 1) YaklasanlariBul();
                foreach (var s in _derinlikAbone.ToList()) DerinlikKaydet(s);
                if (_tik % 10 == 0) Flush();
            }
            catch (Exception e) { Olay("OnTimer hata: " + e.Message); }
        }

        public override void OnStopped()
        {
            Olay("Durduruldu.");
            lock (_kilit) { Kapat(); }
        }

        // ---------- derinlik ----------
        private void YaklasanlariBul()
        {
            foreach (var s in _liste)
            {
                if (_derinlikAbone.Contains(s)) continue;
                decimal yuzde;
                if (DecimalOku(PiyasaVerisi(s, _alanYuzde), out yuzde) && yuzde >= DerinlikEsikYuzde)
                {
                    DerinlikAboneOl(s);
                    Olay("Derinlik abone: " + s + " (%" + yuzde + ")");
                }
            }
        }

        private void DerinlikAboneOl(string s)
        {
            if (_derinlikAbone.Contains(s)) return;
            try { if (_mDerinlikAbone != null) _mDerinlikAbone.Invoke(this, new object[] { s }); _derinlikAbone.Add(s); }
            catch (Exception e) { Olay("Derinlik abone hata " + s + ": " + Ic(e)); }
        }

        private void DerinlikKaydet(string s)
        {
            if (_mDerinlikGetir == null) return;
            object d;
            try { d = _mDerinlikGetir.Invoke(this, new object[] { s }); }
            catch (Exception e) { Olay("Derinlik okuma hata " + s + ": " + Ic(e)); return; }
            if (d == null) return;
            if (!_derinlikDokuldu) { _derinlikDokuldu = true; NesneDok("MarketDepth", d); }
            var alis = Satirlar(d, "BidRows", "BidRow", "Bids");
            var satis = Satirlar(d, "AskRows", "AskRow", "Asks");
            var imza = new StringBuilder();
            var cikti = new StringBuilder();
            string ts = Simdi();
            Kademeler(alis, "A", s, ts, imza, cikti);
            Kademeler(satis, "S", s, ts, imza, cikti);
            string eski;
            string yeni = imza.ToString();
            if (_sonImza.TryGetValue(s, out eski) && eski == yeni) return;
            _sonImza[s] = yeni;
            if (cikti.Length > 0) Yaz(_derinlikYaz, cikti.ToString().TrimEnd('\n'));
        }

        private void Kademeler(IList satirlar, string taraf, string s, string ts, StringBuilder imza, StringBuilder cikti)
        {
            if (satirlar == null) return;
            int n = Math.Min(KademeSayisi, satirlar.Count);
            for (int i = 0; i < n; i++)
            {
                var r = satirlar[i];
                var fiyat = F(Ozellik(r, "Price")); var lot = F(Ozellik(r, "Size")); var emir = F(Ozellik(r, "OrderCount"));
                imza.Append(taraf).Append(i).Append(fiyat).Append('|').Append(lot).Append('|').Append(emir).Append(';');
                cikti.Append(ts).Append(';').Append(s).Append(';').Append(taraf).Append(';').Append(i + 1)
                     .Append(';').Append(fiyat).Append(';').Append(lot).Append(';').Append(emir).Append('\n');
            }
        }

        private static IList Satirlar(object d, params string[] adlar)
        {
            foreach (var a in adlar)
            {
                var v = Ozellik(d, a) as IEnumerable;
                if (v != null) return v.Cast<object>().ToList();
            }
            return null;
        }

        // ---------- API kesfi ----------
        private void ApiKesfet()
        {
            var tip = GetType();
            var hepsi = tip.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
            Func<string, MethodInfo> bul = ad => hepsi.FirstOrDefault(m => m.Name == ad && m.GetParameters().Length == 1
                && m.GetParameters()[0].ParameterType == typeof(string));
            _mDerinlikAbone = bul("AddSymbolMarketDepth");
            _mDerinlikGetir = bul("GetMarketDepth") ?? bul("GetMaketDepth");
            _mSembolId = hepsi.FirstOrDefault(m => m.Name.StartsWith("GetSymbolId") && m.GetParameters().Length == 1
                && m.GetParameters()[0].ParameterType == typeof(string));
            _mPiyasaGetir = hepsi.FirstOrDefault(m => m.Name == "GetMarketData" && m.GetParameters().Length == 2
                && m.GetParameters()[0].ParameterType == typeof(string));
            var sb = new StringBuilder();
            sb.AppendLine("=== TavanKayit API kesfi " + DateTime.Now + " ===");
            sb.AppendLine("Taban sinif: " + tip.BaseType.FullName + " / " + tip.BaseType.Assembly.FullName);
            sb.AppendLine("AddSymbolMarketDepth: " + (_mDerinlikAbone != null) + ", GetMarketDepth: " + (_mDerinlikGetir != null ? _mDerinlikGetir.Name : "YOK")
                + ", GetSymbolId: " + (_mSembolId != null ? _mSembolId.Name : "YOK") + ", GetMarketData: " + (_mPiyasaGetir != null));
            sb.AppendLine("-- Ilgili metotlar --");
            foreach (var m in hepsi.Where(m => m.DeclaringType != typeof(object) && m.DeclaringType != tip)
                                   .OrderBy(m => m.Name))
                sb.AppendLine(m.ReturnType.Name + " " + m.Name + "(" + string.Join(", ", m.GetParameters().Select(p => p.ParameterType.Name + " " + p.Name)) + ")");
            if (_mPiyasaGetir != null)
            {
                _alanTipi = _mPiyasaGetir.GetParameters()[1].ParameterType;
                if (_alanTipi.IsEnum)
                {
                    var adlar = Enum.GetNames(_alanTipi);
                    sb.AppendLine("-- " + _alanTipi.FullName + " --");
                    sb.AppendLine(string.Join(", ", adlar));
                    _alanSon = EnumBul(adlar, "Last", "LastPrice", "Close", "Son");
                    _alanYuzde = EnumBul(adlar, "DailyChangePercent", "DailyChangePer", "ChangePercent", "PercentChange", "DiffPercent", "DailyDiffPercent");
                    _alanTavan = EnumBul(adlar, "Ceiling", "UpperLimit", "LimitUp", "Tavan", "PriceLimitUp");
                    sb.AppendLine("Secilen alanlar: son=" + _alanSon + " yuzde=" + _alanYuzde + " tavan=" + _alanTavan);
                }
            }
            Yaz(_olayYaz, sb.ToString());
            Flush();
        }

        private object EnumBul(string[] adlar, params string[] adaylar)
        {
            foreach (var a in adaylar)
            {
                var hit = adlar.FirstOrDefault(x => string.Equals(x, a, StringComparison.OrdinalIgnoreCase));
                if (hit != null) return Enum.Parse(_alanTipi, hit);
            }
            return null;
        }

        private object PiyasaVerisi(string s, object alan)
        {
            if (_mPiyasaGetir == null || alan == null) return null;
            try { return _mPiyasaGetir.Invoke(this, new object[] { s, alan }); } catch { return null; }
        }

        private void NesneDok(string baslik, object o)
        {
            var sb = new StringBuilder("-- " + baslik + " (" + o.GetType().FullName + ") --\n");
            foreach (var p in o.GetType().GetProperties())
            {
                object v = null; try { v = p.GetValue(o, null); } catch { }
                sb.Append(p.PropertyType.Name).Append(' ').Append(p.Name).Append(" = ").Append(v).Append('\n');
                var liste = v as IEnumerable;
                if (liste != null && !(v is string))
                {
                    var ilk = liste.Cast<object>().FirstOrDefault();
                    if (ilk != null)
                        foreach (var q in ilk.GetType().GetProperties())
                        {
                            object w = null; try { w = q.GetValue(ilk, null); } catch { }
                            sb.Append("    [0].").Append(q.PropertyType.Name).Append(' ').Append(q.Name).Append(" = ").Append(w).Append('\n');
                        }
                }
            }
            Yaz(_olayYaz, sb.ToString().TrimEnd('\n'));
        }

        // ---------- yardimcilar ----------
        private static object Ozellik(object o, string ad)
        {
            if (o == null) return null;
            var t = o.GetType();
            var p = t.GetProperty(ad);
            if (p != null) { try { return p.GetValue(o, null); } catch { return null; } }
            var f = t.GetField(ad);
            if (f != null) { try { return f.GetValue(o); } catch { return null; } }
            return null;
        }

        private static bool DecimalOku(object o, out decimal d)
        {
            d = 0;
            if (o == null) return false;
            try { d = Convert.ToDecimal(o); return true; } catch { return false; }
        }

        private void TryInvoke(string ad, object arg)
        {
            try
            {
                var m = GetType().GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)
                    .FirstOrDefault(x => x.Name == ad && x.GetParameters().Length == 1);
                if (m != null) { m.Invoke(this, new[] { arg }); Olay(ad + "(" + arg + ") ayarlandi."); }
            }
            catch (Exception e) { Olay(ad + " hata: " + Ic(e)); }
        }

        // Turkce Windows'ta ondalik virgulu yerine nokta, tarih ISO bicimi.
        private static string F(object v)
        {
            if (v == null) return "";
            if (v is DateTime) return ((DateTime)v).ToString("yyyy-MM-dd HH:mm:ss.fff", CultureInfo.InvariantCulture);
            var f = v as IFormattable;
            return f != null ? f.ToString(null, CultureInfo.InvariantCulture) : v.ToString();
        }

        private static string Ic(Exception e) { return (e.InnerException ?? e).Message; }

        private static string Simdi() { return DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff"); }

        private void GunKontrol()
        {
            if (_gun != DateTime.Now.ToString("yyyy-MM-dd")) { lock (_kilit) { Kapat(); DosyalariAc(); } }
        }

        private void DosyalariAc()
        {
            _gun = DateTime.Now.ToString("yyyy-MM-dd");
            var klasor = Path.Combine(KlasorYolu, _gun);
            Directory.CreateDirectory(klasor);
            _derinlikYaz = Ac(Path.Combine(klasor, "derinlik.csv"), "zaman;sembol;taraf;kademe;fiyat;lot;emir");
            _islemYaz = Ac(Path.Combine(klasor, "islem.csv"), "zaman;sembol;sembol_id;son_fiyat;son_adet;son_islem_zamani;yeni_bar");
            _olayYaz = Ac(Path.Combine(klasor, "diag.txt"), null);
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
                foreach (var w in new[] { _derinlikYaz, _islemYaz, _olayYaz })
                    try { if (w != null) w.Flush(); } catch { }
            }
        }

        private void Kapat()
        {
            foreach (var w in new[] { _derinlikYaz, _islemYaz, _olayYaz })
                try { if (w != null) { w.Flush(); w.Dispose(); } } catch { }
            _derinlikYaz = _islemYaz = _olayYaz = null;
        }
    }
}
