// TavanAKD: araci kurum dagilimini (AKD) her hisse icin dosyaya yazar (emir GONDERMEZ).
// Baslayinca hemen bir kez (son islem gununun AKD'si), sonra her gun 18:20'den sonra bir kez daha yazar; acik kalabilir.
// Ayrica her hissenin VBTS/tedbir durumu (brut takas, islem turu, pazar): <tarih>\durum.csv.
// Cikti: C:\TavanData\akd\<tarih>\akd.jsonl ve C:\TavanData\akd\akd_kesif.txt (enum degerleri, ilerleme).
// API adlari dogrudan yazilmaz, yansima (reflection) ile cagrilir: enum adlari bilinmese de derlenir.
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

using System.Collections;
using System.Reflection;

namespace Matriks.Lean.Algotrader
{
    public class TavanAKD : MatriksAlgo
    {
        [Parameter("TUMU")]
        public string Semboller;

        [Parameter("C:\\TavanData\\akd")]
        public string KlasorYolu;

        // Bir hisse icin en fazla kac (donem x tip x alan) kombinasyonu cagrilsin
        [Parameter(48)]
        public int AzamiKombinasyon;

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


        private List<string> _sem;
        private MethodInfo _akd;
        private Array _tipler, _alanlar, _donemler;
        private readonly Queue<string> _kuyruk = new Queue<string>();
        private readonly List<string> _bos = new List<string>();
        private int _calisiyor, _tik, _tur, _yazilan, _hata;
        private string _gun, _sonTamGun;
        private bool _aktif;

        public override void OnInit()
        {
            Directory.CreateDirectory(KlasorYolu);
            _sem = (string.IsNullOrWhiteSpace(Semboller) || Semboller.Trim().ToUpperInvariant() == "TUMU" ? TumListe : Semboller)
                .Split(new[] { ' ', ',', ';', '\n', '\r', '\t' }, StringSplitOptions.RemoveEmptyEntries)
                .Select(x => x.Trim().ToUpperInvariant()).Distinct().ToList();
            AddSymbol(Symbol, SymbolPeriod);
            foreach (var s in _sem) { try { AddSymbol(s, SymbolPeriod.Day); } catch { } }
            _akd = GetType().GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)
                .FirstOrDefault(m => m.Name == "GetAkdSummary" && m.GetParameters().Length == 6);
            if (_akd == null) { Log("GetAkdSummary bulunamadi"); return; }
            var ps = _akd.GetParameters();
            _tipler = Enum.GetValues(ps[1].ParameterType);
            _alanlar = Enum.GetValues(ps[2].ParameterType);
            _donemler = Enum.GetValues(ps[3].ParameterType);
            Log("=== TavanAKD basladi. " + _akd);
            Log(ps[1].ParameterType.Name + ": " + Adlar(_tipler));
            Log(ps[2].ParameterType.Name + ": " + Adlar(_alanlar));
            Log(ps[3].ParameterType.Name + ": " + Adlar(_donemler));
            foreach (var ad in new[] { "TransactionSide", "BestBuyerSellerOrder" })
            {
                var t = GetType().Assembly.GetTypes().Concat(_akd.DeclaringType.Assembly.GetTypes()).FirstOrDefault(x => x.Name == ad && x.IsEnum);
                if (t != null) Log(ad + ": " + Adlar(Enum.GetValues(t)));
            }
            SetTimerIntervalMS(1000);
            WorkWithPermanentSignal(false);
        }

        private static string Adlar(Array a) { return string.Join(", ", a.Cast<object>().Select(x => x + "=" + Convert.ToInt32(x))); }

        private void Baslat()
        {
            _gun = DateTime.Now.ToString("yyyy-MM-dd");
            _kuyruk.Clear(); _bos.Clear(); _tur = 1; _yazilan = 0; _hata = 0;
            foreach (var s in _sem) _kuyruk.Enqueue(s);
            Directory.CreateDirectory(Path.Combine(KlasorYolu, _gun));
            _aktif = true;
            Log("AKD turu basladi: " + _gun + ", " + _sem.Count + " hisse");
            try { Durum(); } catch (Exception e) { Log("Durum hata: " + e.Message); }
        }

        public override void OnTimer()
        {
            if (System.Threading.Interlocked.Exchange(ref _calisiyor, 1) == 1) return;
            try
            {
                _tik++;
                if (_akd == null || _tik < 15) return;
                var simdi = DateTime.Now;
                if (!_aktif)
                {
                    bool ilk = _sonTamGun == null;
                    bool gunSonu = simdi.TimeOfDay >= new TimeSpan(18, 20, 0) && _sonTamGun != simdi.ToString("yyyy-MM-dd")
                                   && simdi.DayOfWeek != System.DayOfWeek.Saturday && simdi.DayOfWeek != System.DayOfWeek.Sunday;
                    if (ilk || gunSonu) Baslat(); else return;
                }
                for (int k = 0; k < 4 && _kuyruk.Count > 0; k++)
                {
                    var s = _kuyruk.Dequeue();
                    if (!Hisse(s)) _bos.Add(s);
                }
                if (_kuyruk.Count == 0)
                {
                    if (_bos.Count > 0 && _tur < 3 && _tik % 60 == 0)
                    {
                        _tur++; Log("Tur " + _tur + ": bos donen " + _bos.Count + " hisse yeniden deneniyor");
                        foreach (var s in _bos) _kuyruk.Enqueue(s); _bos.Clear();
                    }
                    else if (_bos.Count == 0 || _tur >= 3)
                    {
                        _aktif = false; _sonTamGun = simdi.ToString("yyyy-MM-dd");
                        Log("=== AKD TAMAM " + _gun + ": yazilan satir " + _yazilan + ", hata " + _hata + ", bos hisse " + _bos.Count +
                            (_bos.Count > 0 ? " (" + string.Join(" ", _bos.Take(30)) + ")" : ""));
                        Debug("TavanAKD tamam " + _gun);
                    }
                }
                else if (_tik % 60 == 0) Log("Ilerleme: kalan " + _kuyruk.Count + ", yazilan satir " + _yazilan);
            }
            catch (Exception e) { Log("OnTimer hata: " + e.Message); }
            finally { System.Threading.Interlocked.Exchange(ref _calisiyor, 0); }
        }

        // Bir hisse icin tum (donem x tip x alan) AKD ozetlerini yazar. En az bir dolu sonuc varsa true.
        private bool Hisse(string s)
        {
            var sb = new StringBuilder();
            int dolu = 0, n = 0;
            foreach (var d in _donemler)
                foreach (var t in _tipler)
                    foreach (var a in _alanlar)
                    {
                        if (n++ >= AzamiKombinasyon) break;
                        object r = null; string hata = null;
                        try { r = _akd.Invoke(this, new object[] { s, t, a, d, 10, false }); }
                        catch (Exception e) { hata = (e.InnerException ?? e).Message; _hata++; }
                        if (r != null) dolu++;
                        string json;
                        try { json = r == null ? "null" : JsonConvert.SerializeObject(r, new JsonSerializerSettings { ReferenceLoopHandling = ReferenceLoopHandling.Ignore, MaxDepth = 6 }); }
                        catch (Exception e) { json = JsonConvert.SerializeObject(r.ToString()); hata = "json: " + e.Message; }
                        var o = new JObject();
                        o["zaman"] = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"); o["sembol"] = s; o["donem"] = d.ToString();
                        o["tip"] = t.ToString(); o["alan"] = a.ToString();
                        try { o["sonuc"] = JToken.Parse(json); } catch { o["sonuc"] = json; }
                        if (hata != null) o["hata"] = hata;
                        sb.Append(o.ToString(Newtonsoft.Json.Formatting.None)).Append('\n');
                        _yazilan++;
                    }
            try { File.AppendAllText(Path.Combine(KlasorYolu, _gun, "akd.jsonl"), sb.ToString()); } catch (Exception e) { Log("Yazma hata " + s + ": " + e.Message); }
            return dolu > 0;
        }

        private static readonly string[] DurumAlanlari = { "ISE_BrutTakas", "StockStatus", "StockStatusId", "ISE_IslemTuru", "ISE_Grup",
            "BistMarketKod", "PazarKod2", "ACIGASATISTIPI", "MaxOrderSize", "Sector", "BazFiyat", "LimitUp", "LimitDown", "DayClose", "PClose",
            "TotalVol", "Sermaye", "SenetSay", "PiyDeg", "HaftalikOrtHacim", "AylikOrtHacim" };

        // Hisse basina tedbir/durum alanlari (o anki deger). Gun sonu 18:20'de yazilir.
        private void Durum()
        {
            var alanlar = new List<SymbolUpdateField>(); var adlar = new List<string>();
            foreach (var a in DurumAlanlari)
            {
                try { alanlar.Add((SymbolUpdateField)Enum.Parse(typeof(SymbolUpdateField), a, true)); adlar.Add(a); }
                catch { Log("Alan yok: " + a); }
            }
            var sb = new StringBuilder("zaman;sembol;" + string.Join(";", adlar) + "\n");
            var z = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss");
            foreach (var s in _sem)
            {
                sb.Append(z).Append(';').Append(s);
                foreach (var f in alanlar)
                {
                    string v;
                    try { v = (GetMarketDataAsString(s, f) ?? "").Replace(';', ',').Replace('\n', ' '); } catch { v = ""; }
                    sb.Append(';').Append(v);
                }
                sb.Append('\n');
            }
            File.WriteAllText(Path.Combine(KlasorYolu, _gun, "durum_" + DateTime.Now.ToString("HHmm") + ".csv"), sb.ToString());
            Log("durum yazildi: " + _sem.Count + " hisse, " + adlar.Count + " alan");
        }

        public override void OnDataUpdate(BarDataEventArgs barData) { }

        private void Log(string m)
        {
            try { File.AppendAllText(Path.Combine(KlasorYolu, "akd_kesif.txt"), DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture) + " " + m + "\n"); } catch { }
        }
    }
}
