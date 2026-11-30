"""Tavan stratejisi - günlük veriyle ilk backtest.

Senaryolar:
  A) Tavan kapanış: gün tavanda kapandı, tavandan aldık (kapanış), ertesi gün açılışta sattık.
  B) Tavana değdi ama kapanmadı: tavandan aldık, tavan bozuldu, ertesi gün açılışta sattık.
  A+B) "Tavana değince al" stratejisinin gerçekçi toplamı (erken giren alıcı ikisini de yaşar).
Varsayımlar: fiyat limiti %10, alım tavan fiyatından, işlem maliyeti gidiş-dönüş COST.
"""
import sys, pandas as pd, numpy as np

COST = 0.0015       # gidiş-dönüş komisyon + BSMV + kayma tahmini (%0,15)
LIMIT = 0.10

def tick(p):
    for lim, t in [(20, .01), (50, .02), (100, .05), (250, .10), (500, .25), (1000, .5), (2500, 1)]:
        if p < lim: return t
    return 2.5

def tavan_price(pc):
    raw = pc * (1 + LIMIT); t = tick(raw)
    return np.floor(raw / t + 1e-9) * t

df = pd.read_csv(sys.argv[1], parse_dates=["Date"]).sort_values(["ticker", "Date"])
g = df.groupby("ticker")
df["pc"] = g.Close.shift()
df["gap_days"] = g.Date.diff().dt.days
df["nOpen"] = g.Open.shift(-1); df["nClose"] = g.Close.shift(-1); df["nHigh"] = g.High.shift(-1)
df["nGap"] = g.Date.diff(-1).dt.days.abs()
df = df.dropna(subset=["pc", "nOpen"])
df = df[(df.gap_days <= 5) & (df.nGap <= 5) & (df.Volume > 0)]   # tatil/kapanış (ör. Şubat 2023) ve veri boşluklarını at

df["tavan"] = df.pc.apply(tavan_price)
tol = df.tavan * 0.002
df["touched"] = df.High >= df.tavan - tol
df["closed_tavan"] = df.touched & (df.Close >= df.tavan - tol)
df["locked_all_day"] = df.closed_tavan & (df.Low >= df.tavan - tol)
df = df[(df.High / df.pc - 1) < 0.115]   # veri hatası/bölünme kaynaklı uç değerler

df["entry"] = df.tavan
df["r_open"] = df.nOpen / df.entry - 1 - COST
df["r_close"] = df.nClose / df.entry - 1 - COST
# ardışık tavan sayısı (bu gün kaçıncı tavan kapanışı)
df["streak"] = df.groupby("ticker").closed_tavan.transform(lambda s: s.groupby((~s).cumsum()).cumsum())

def stats(x, name):
    r = x.r_open
    return pd.Series({"senaryo": name, "işlem": len(x), "ort_açılış_%": r.mean()*100, "medyan_%": r.median()*100,
                      "kazanma_%": (r > 0).mean()*100, "ort_ertesi_kapanış_%": x.r_close.mean()*100,
                      "ertesi_gün_tavan_açılış_%": (x.nOpen >= x.Close*1.095).mean()*100})

A = df[df.closed_tavan]; B = df[df.touched & ~df.closed_tavan]; AB = df[df.touched]
A2 = A[~A.locked_all_day]; L = A[A.locked_all_day]
rows = [stats(A, "A) Tavan kapanış"), stats(A2, "A1) Gün içi kilitlendi (tahtada işlem vardı)"),
        stats(L, "A2) Bütün gün kilitli (alım çok zor)"), stats(B, "B) Değdi ama bozuldu"),
        stats(AB, "A+B) Tavana değince al (gerçekçi)")]
pd.set_option("display.width", 200); pd.set_option("display.float_format", "{:.2f}".format)
summary = pd.DataFrame(rows).set_index("senaryo")
print(f"Maliyet varsayımı: gidiş-dönüş %{COST*100:.2f}\n"); print(summary, "\n")

A = A.assign(yil=A.Date.dt.year); AB = AB.assign(yil=AB.Date.dt.year)
by_year = pd.DataFrame({"A_işlem": A.groupby("yil").size(), "A_ort_%": A.groupby("yil").r_open.mean()*100,
                        "A_kazanma_%": A.groupby("yil").r_open.apply(lambda r: (r > 0).mean()*100),
                        "A+B_işlem": AB.groupby("yil").size(), "A+B_ort_%": AB.groupby("yil").r_open.mean()*100})
print("Yıllara göre:\n", by_year, "\n")

A["seri"] = A.streak.clip(upper=4).map({1: "1. tavan", 2: "2. tavan", 3: "3. tavan", 4: "4+ tavan"})
print("Kaçıncı tavan:\n", A.groupby("seri").agg(işlem=("r_open", "size"), ort_açılış=("r_open", lambda r: r.mean()*100),
      kazanma=("r_open", lambda r: (r > 0).mean()*100)), "\n")

# günlük portföy: aynı gün sinyal veren hisselere eşit ağırlık (sermayenin tamamı her sinyal günü)
for name, X in [("A", A), ("A+B", AB)]:
    daily = X.groupby("Date").r_open.mean()
    eq = (1 + daily).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    print(f"{name} eşit ağırlıklı günlük portföy: {len(daily)} işlem günü, toplam çarpan {eq.iloc[-1]:.2f}x, en büyük düşüş %{dd*100:.1f}")

summary.to_csv(sys.argv[2] + "/ozet.csv"); by_year.to_csv(sys.argv[2] + "/yillara_gore.csv")
AB[["Date", "ticker", "pc", "tavan", "High", "Low", "Close", "closed_tavan", "locked_all_day", "nOpen", "nClose", "r_open", "r_close"]] \
    .to_csv(sys.argv[2] + "/islemler.csv", index=False)
