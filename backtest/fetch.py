"""BIST100 hisselerinin günlük verisini Yahoo Finance'ten indirir."""
import yfinance as yf, pandas as pd, sys, os
TICKERS = """AEFES AGHOL AKBNK AKSA AKSEN ALARK ALFAS ALTNY ANSGR ARCLK ASELS ASTOR AVPGY BERA BIMAS BINHO BRSAN BRYAT BSOKE BTCIM CANTE CCOLA CIMSA CLEBI CWENE DOAS DOHOL ECILC EFORC EGEEN EKGYO ENERY ENJSA ENKAI EREGL EUPWR FENER FROTO GARAN GESAN GOLTS GRSEL GRTHO GUBRF HALKB HEKTS ISCTR ISMEN KARSN KCAER KCHOL KONTR KONYA KOZAA KOZAL KRDMD KTLEV LMKDC MAGEN MAVI MGROS MIATK MPARK OBAMS ODAS OTKAR OYAKC PASEU PETKM PGSUS RALYH REEDR SAHOL SASA SELEC SISE SKBNK SMRTG SOKM TABGD TAVHL TCELL THYAO TKFEN TMSN TOASO TSKB TTKOM TTRAK TUKAS TUPRS TURSG ULKER VAKBN VESTL YEOTK YKBNK ZOREN AGROT KUYAS DSTKF CVKMD""".split()
out = sys.argv[1] if len(sys.argv) > 1 else "data/prices.csv.gz"
frames = []
for t in TICKERS:
    d = yf.download(t + ".IS", start="2019-01-01", progress=False, auto_adjust=False, threads=False)
    if d.empty:
        print("veri yok:", t); continue
    d.columns = [c[0] for c in d.columns]
    d["ticker"] = t
    frames.append(d.reset_index())
df = pd.concat(frames)
df.to_csv(out, index=False)
print(df.ticker.nunique(), "hisse,", len(df), "satır")
