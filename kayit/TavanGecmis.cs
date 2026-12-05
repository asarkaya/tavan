// TavanGecmis: Matriks'teki gecmis dakikalik mum verisini her hisse icin CSV'ye yazar (emir GONDERMEZ).
// Cikti: C:\TavanData\gecmis\<SEMBOL>_<periyot>.csv ve kesif.txt (API kesfi + ilerleme).
// Tek calistirmada tum hisseler x periyotlar (Min, Min5, Day). Dosyasi olanlari atlar; durursa yeniden calistirmak yeterli.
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
    public class TavanGecmis : MatriksAlgo
    {
        // "TUMU" ya da virgullu liste (THYAO,KTLEV)
        [Parameter("TUMU")]
        public string Semboller;

        // Bu calismada en fazla kac (hisse, periyot) indirilecegi. Varsayilan: hepsi.
        [Parameter(5000)]
        public int Adet;

        // Virgullu SymbolPeriod adlari. Min = 1 dk (~115 gun), Min5 = 5 dk (daha uzun gecmis), Day = gunluk.
        [Parameter("Min,Min5,Day")]
        public string Periyotlar;

        [Parameter("C:\\TavanData\\gecmis")]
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

        // v5: endeksler. Hisse dosyalari zaten var (atlanir), yeniden calistirinca yalnizca bunlar iner.
        private const string EndeksListe =
            "XU100 XU030 XU050 XUTUM XKTUM XBANK XUSIN XUHIZ XUMAL XUTEK XHOLD XGMYO XELKT XILTM XMANA XKMYA " +
            "XGIDA XINSA XTRZM XULAS XSPOR XYORT XTEKS XMESY XTAST XKAGT XBLSM XFINK XSGRT XUSRD XTCRT XYUZO XTUMY ";

        private class Is { public string S; public SymbolPeriod P; public int Deneme, SonSayi = -1; }
        private readonly List<Is> _isler = new List<Is>();
        private int _tik, _calisiyor, _yazilan, _bos;
        private bool _dokuldu, _tamam;

        private string Dosya(string s, SymbolPeriod p) { return Path.Combine(KlasorYolu, s + "_" + p + ".csv"); }

        public override void OnInit()
        {
            Directory.CreateDirectory(KlasorYolu);
            var tum = (string.IsNullOrWhiteSpace(Semboller) || Semboller.Trim().ToUpperInvariant() == "TUMU" ? TumListe + EndeksListe : Semboller)
                .Split(new[] { ' ', ',', ';', '\n', '\r', '\t' }, StringSplitOptions.RemoveEmptyEntries)
                .Select(x => x.Trim().ToUpperInvariant()).Distinct().ToList();
            Log("=== TavanGecmis v5 basladi. SymbolPeriod adlari: " + string.Join(", ", Enum.GetNames(typeof(SymbolPeriod))));
            AddSymbol(Symbol, SymbolPeriod);
            // Dosyasi zaten olan (hisse, periyot) atlanir: robot durur/cokerse yeniden calistirmak kaldigi yerden surdurur.
            foreach (var ad in (Periyotlar ?? "Min").Split(new[] { ',', ' ', ';' }, StringSplitOptions.RemoveEmptyEntries))
            {
                SymbolPeriod p;
                try { p = (SymbolPeriod)Enum.Parse(typeof(SymbolPeriod), ad.Trim(), true); }
                catch { Log("Periyot bulunamadi: " + ad); continue; }
                foreach (var s in tum)
                {
                    if (_isler.Count >= Adet) break;
                    var f = Dosya(s, p);
                    if (File.Exists(f) && new FileInfo(f).Length > 1000) continue;
                    try { AddSymbol(s, p); _isler.Add(new Is { S = s, P = p }); }
                    catch (Exception e) { Log("AddSymbol hata " + s + " " + p + ": " + e.Message); }
                }
            }
            Log("Indirilecek: " + _isler.Count + " (hisse x periyot); dosyasi olanlar atlandi.");
            SetTimerIntervalMS(2000);
            WorkWithPermanentSignal(false);
        }

        public override void OnTimer()
        {
            // Matriks OnTimer'i onceki tur bitmeden tekrar cagirabiliyor: ayni anda tek tur calissin.
            if (System.Threading.Interlocked.Exchange(ref _calisiyor, 1) == 1) return;
            try
            {
                _tik++;
                if (_tik < 10 || _tamam) return;
                int yazilan = 0;
                foreach (var j in _isler)
                {
                    if (j.Deneme < 0) continue;              // bitti
                    if (yazilan >= 3) break;                  // tur basina en fazla 3 dosya
                    object bd = null;
                    try { bd = GetBarData(j.S, j.P); } catch (Exception e) { Log("GetBarData hata " + j.S + ": " + e.Message); }
                    int n = Sayi(bd);
                    j.Deneme++;
                    // Veri parca parca yuklenebilir: sayi iki tur ust uste ayniysa yaz.
                    if (n > 0 && n == j.SonSayi)
                    {
                        int w = 0;
                        try { w = Indir(j.S, j.P, bd); } catch (Exception e) { Log("Yazma hata " + j.S + ": " + e.Message); }
                        Log(j.S + " " + j.P + ": " + w + " mum");
                        try { var m = bd.GetType().GetMethod("ClearCollections"); if (m != null) m.Invoke(bd, null); } catch { }
                        j.Deneme = -1; _yazilan++; yazilan++;
                    }
                    else if (j.Deneme > (n == 0 && j.S.StartsWith("X") ? 60 : 900))   // endeks yoksa 2 dk, hisse ~30 dk
                    { Log(j.S + " " + j.P + ": veri gelmedi"); j.Deneme = -1; _bos++; }
                    j.SonSayi = n;
                }
                if (_tik % 150 == 0) Log("Ilerleme: yazilan " + _yazilan + ", bos " + _bos + " / " + _isler.Count);
                if (_isler.All(j => j.Deneme < 0))
                {
                    _tamam = true;
                    Log("=== TAMAM: yazilan " + _yazilan + ", veri gelmeyen " + _bos + " / " + _isler.Count);
                    Debug("TavanGecmis tamam");
                }
            }
            catch (Exception e) { Log("OnTimer hata: " + e.Message); }
            finally { System.Threading.Interlocked.Exchange(ref _calisiyor, 0); }
        }

        private static int Sayi(object bd)
        {
            if (bd == null) return 0;
            try
            {
                var t = bd.GetType().GetProperty("Time").GetValue(bd, null);
                if (t == null) return 0;
                var c = t.GetType().GetProperty("Count");
                if (c != null) return Convert.ToInt32(c.GetValue(t, null));
                int n = 0; foreach (var x in (IEnumerable)t) n++; return n;
            }
            catch { return 0; }
        }

        public override void OnDataUpdate(BarDataEventArgs barData) { }

        private static readonly string[] Alanlar = { "Open", "High", "Low", "Close", "Volume", "WClose" };

        // AlgoSymbolBarData: Time (indeks -> DateTime) ve Open/High/Low/Close/Volume/WClose (indeks -> decimal) sozlukleri.
        private int Indir(string s, SymbolPeriod per, object bd)
        {
            if (bd == null) return 0;
            if (!_dokuldu) { _dokuldu = true; Dok("ISymbolBarData (" + s + ")", bd); }
            var zaman = Sozluk(bd, "Time");
            if (zaman.Count == 0) return 0;
            var seriler = Alanlar.Select(a => Sozluk(bd, a)).ToArray();
            var sb = new StringBuilder("zaman;acilis;yuksek;dusuk;kapanis;hacim;agirlikli_ort\n");
            int n = 0;
            foreach (var kv in zaman.OrderBy(k => k.Key))
            {
                sb.Append(Bicim(kv.Value));
                foreach (var ser in seriler) { object v; ser.TryGetValue(kv.Key, out v); sb.Append(';').Append(Bicim(v)); }
                sb.Append('\n'); n++;
            }
            File.WriteAllText(Dosya(s, per), sb.ToString());
            return n;
        }

        private static Dictionary<int, object> Sozluk(object bd, string ad)
        {
            var d = new Dictionary<int, object>();
            var p = bd.GetType().GetProperty(ad);
            var en = p == null ? null : p.GetValue(bd, null) as IEnumerable;
            if (en == null) return d;
            PropertyInfo pk = null, pv = null;
            foreach (var x in en)
            {
                if (x == null) continue;
                if (pk == null) { pk = x.GetType().GetProperty("Key"); pv = x.GetType().GetProperty("Value"); }
                d[Convert.ToInt32(pk.GetValue(x, null))] = pv.GetValue(x, null);
            }
            return d;
        }

        private static PropertyInfo TarihAlani(object x)
        {
            return x.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance)
                .FirstOrDefault(p => p.GetIndexParameters().Length == 0 && (p.PropertyType == typeof(DateTime) || p.PropertyType == typeof(DateTime?)));
        }

        private static bool Basit(Type t)
        {
            t = Nullable.GetUnderlyingType(t) ?? t;
            return t.IsPrimitive || t.IsEnum || t == typeof(decimal) || t == typeof(DateTime) || t == typeof(string);
        }

        private static string Bicim(object v)
        {
            if (v == null) return "";
            if (v is DateTime) return ((DateTime)v).ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture);
            var f = v as IFormattable;
            return f != null ? f.ToString(null, CultureInfo.InvariantCulture) : v.ToString();
        }

        private void Dok(string baslik, object o)
        {
            var sb = new StringBuilder("-- " + baslik + ": " + o.GetType().FullName + " --\n");
            foreach (var p in o.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance))
            {
                string val;
                try { var v = p.GetIndexParameters().Length > 0 ? "(indeksli)" : p.GetValue(o, null); val = v == null ? "null" : v.ToString(); }
                catch (Exception e) { val = "hata: " + e.Message; }
                sb.Append(p.PropertyType.Name).Append(' ').Append(p.Name).Append(" = ").Append(val.Length > 200 ? val.Substring(0, 200) : val).Append('\n');
                try
                {
                    var e2 = p.GetIndexParameters().Length == 0 ? p.GetValue(o, null) as IEnumerable : null;
                    if (e2 != null && !(e2 is string))
                    {
                        int c = 0; object ilk = null;
                        foreach (var x in e2) { if (ilk == null && x != null) ilk = x; c++; if (c > 1000000) break; }
                        sb.Append("    eleman sayisi=" + c + (ilk != null ? ", tip=" + ilk.GetType().FullName : "") + "\n");
                        if (ilk != null)
                            foreach (var q in ilk.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance))
                                if (q.GetIndexParameters().Length == 0)
                                { object qv; try { qv = q.GetValue(ilk, null); } catch { qv = "?"; } sb.Append("      " + q.PropertyType.Name + " " + q.Name + " = " + qv + "\n"); }
                    }
                }
                catch { }
            }
            foreach (var m in o.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance).Where(m => !m.IsSpecialName && m.DeclaringType != typeof(object)))
                sb.Append("  metot: " + m.ReturnType.Name + " " + m.Name + "(" + string.Join(", ", m.GetParameters().Select(p => p.ParameterType.Name + " " + p.Name)) + ")\n");
            Log(sb.ToString());
        }

        private void Log(string m)
        {
            try { File.AppendAllText(Path.Combine(KlasorYolu, "kesif.txt"), DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture) + " " + m + "\n"); } catch { }
        }
    }
}
