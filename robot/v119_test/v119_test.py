"""TavanRobot v1.2 ile v1.19'un geçmiş 1 dk veride karşılaştırması (betimleyici, emir yok).

Davranış farkı (DEGISIKLIK_GUNLUGU.md): v1.19'da erken bacağın hız karşılaştırmasındaki önceki fiyat sürekli seansın
ilk 30 sn'sinden alınamaz (ErkenAcilisSaniye=30) -> erken giriş en erken 10:01. v1.3-v1.18'in geri kalanı hata
düzeltme / loglama / gölge parametre (varsayılanla davranış aynı). Bu yüzden iki sürüm aynı kural kitabıyla
simüle edilir, tek fark erken girişin en erken dakikasıdır.

1 dk yaklaşımı:
  erken tetik (dakika t): high_t >= tavan*(1-0,01), dakikanın başında kilit yok (open_t < tavan), ve
    "yükseliş": high_t >= ref*(1,003); ref = t=10:00 için açılış seansı fiyatı (bar open), sonra önceki bar close.
    v1.2: t >= 10:00;  v1.19: t >= 10:01 (ref en erken 10:00 barının kapanışı ~ 10:00:30 sonrası).
  kuyruk tetik: high_t >= tavan (ilk değme = ilk kilit yaklaşımı), giriş tavandan.
  aynı hisse-günde önce gelen bacak; günde en fazla 8 (zaman sırasıyla); açılış > %2; tavanda açan alınmaz.
  çıkış KURALLAR §3; maliyet taraf başı %0,075.
Puanlar: tahmin/kod/model.py walk-forward (2026 olayları <=2025 verisiyle eğitilmiş modelle) -> örnek dışı.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, "/mnt/project-files/derin")
from cikis_d2 import ileri  # noqa
from istat import kume_ort  # noqa

D = Path("data")
MIN = Path("/mnt/user-data/uploads/TavanData/gecmis")
BAS, SON = "2026-07-01", "2026-12-04"
MAL = 0.0015
LIK = 30e6

o = pd.read_parquet(D / "olaylar.parquet")
o = o[(o.tarih >= BAS) & (o.tarih <= SON) & (o.acilis_tavanda_i == 0) & o.degdi.notna()]
o = o[(o.open / o.baz - 1) > 0.02]
py = pd.read_parquet(D / "sonuc/yak1/tahminler.parquet")[["sembol", "tarih", "p_lgb"]].rename(columns={"p_lgb": "p_yak1"})
pdg = pd.read_parquet(D / "sonuc/degdi/tahminler.parquet")[["sembol", "tarih", "p_lgb"]].rename(columns={"p_lgb": "p_degme"})
o = o.merge(py, on=["sembol", "tarih"], how="left").merge(pdg, on=["sembol", "tarih"], how="left")
o = o.merge(ileri(pd.read_parquet(D / "gunluk.parquet")), on=["sembol", "tarih"], how="left")
o = o[(o.p_yak1 >= 0.60) | (o.p_degme >= 0.75)].copy()
print("aday hisse-gün:", len(o))

_cache = {}


def bars(s):
    if s not in _cache:
        f = MIN / f"{s}_Min.csv"
        if not f.exists():
            _cache[s] = None
        else:
            m = pd.read_csv(f, sep=";", parse_dates=["zaman"])
            m["g"] = m.zaman.dt.normalize()
            m["dk"] = m.zaman.dt.hour * 60 + m.zaman.dt.minute
            _cache[s] = m
    return _cache[s]


rows = []
for r in o.itertuples():
    m = bars(r.sembol)
    if m is None:
        continue
    b = m[(m.g == r.tarih) & (m.dk >= 600) & (m.dk <= 1050)]
    if b.empty:
        continue
    k = r.open / b.acilis.iloc[0] if abs(b.acilis.iloc[0] / r.open - 1) > 0.02 else 1.0
    T = r.tavan_d
    hi, op, cl, dk = b.yuksek.values * k, b.acilis.values * k, b.kapanis.values * k, b.dk.values
    eps = 1e-6 * T
    ilk = {}
    if r.p_yak1 >= 0.60:
        for ver, enerken in (("v12", 600), ("v119", 601)):
            for i in range(len(b)):
                if dk[i] < enerken:
                    continue
                ref = op[i] if dk[i] == 600 else cl[i - 1]
                if op[i] < T - eps and hi[i] >= T * 0.99 - eps and hi[i] >= ref * 1.003:
                    ilk[("erken", ver)] = (dk[i], max(ref, T * 0.99))
                    break
    if r.p_degme >= 0.75:
        j = np.where(hi >= T - eps)[0]
        if len(j):
            ilk[("kuyruk", "*")] = (dk[j[0]], T)
    # 10:30 fiyatı D+1 (likit hisse çıkışı)
    p1030 = np.nan
    if pd.notna(r.tarih1):
        b1 = m[(m.g == r.tarih1) & (m.dk >= 600) & (m.dk <= 629)]
        if len(b1) and b1.acilis.iloc[0] > 0:
            p1030 = b1.kapanis.iloc[-1] / b1.acilis.iloc[0]
    rows.append(dict(sembol=r.sembol, tarih=r.tarih, T=T, y=int(r.tavan_kapanis), close=r.close, o1=r.o1, c1=r.c1,
                     at1=r.at1, tk1=r.tk1, tut1=r.tut1, o2=r.o2, tut2=r.tut2, hacim20=r.hacim20, p1030=p1030,
                     e12=ilk.get(("erken", "v12")), e119=ilk.get(("erken", "v119")), ku=ilk.get(("kuyruk", "*")),
                     p_yak1=r.p_yak1, p_degme=r.p_degme))
d = pd.DataFrame(rows)
b = lambda s: s.fillna(False).astype(bool)  # noqa
d = d[d.o1.notna() & b(d.tut1)].copy()
v2ok = b(d.tk1) & d.o2.notna() & b(d.tut2)
d = d[~((d.y == 1) & b(d.at1) & b(d.tk1) & ~v2ok)].copy()
v2ok = b(d.tk1) & d.o2.notna() & b(d.tut2)
likit = np.expm1(d.hacim20) >= LIK
oran = np.where(likit & d.p1030.between(0.85, 1.15), d.p1030, 1.0)
cikis = np.where(d.y == 1, np.where(b(d.at1), np.where(v2ok, d.o2, d.c1), d.o1 * oran), d.close)
d["cikis"] = cikis
print("simüle edilen hisse-gün:", len(d))


def secim(ver):
    """Her hisse-gün için sürümün girişi: (bacak, dk, fiyat) ya da None."""
    out = []
    for r in d.itertuples():
        e = r.e12 if ver == "v12" else r.e119
        c = [x for x in (("erken",) + e if e else None, ("kuyruk",) + r.ku if r.ku else None) if x]
        if not c:
            out.append(None)
            continue
        out.append(min(c, key=lambda x: (x[1], x[0] != "erken")))
    return out


def islemler(ver, dolum=1.0, erken_kayma=0.0, seed=0):
    s = d.copy()
    s["g"] = secim(ver)
    s = s[s.g.notna()].copy()
    s["bacak"] = s.g.str[0]
    s["dk"] = s.g.str[1]
    s["giris"] = s.g.str[2]
    # erken giriş fiyatı duyarlılığı: tavana doğru kayma (0 = tetik fiyatı, 1 = tavan)
    er = s.bacak == "erken"
    s.loc[er, "giris"] = s.loc[er, "giris"] + erken_kayma * (s.loc[er, "T"] - s.loc[er, "giris"])
    s = s.sort_values(["tarih", "dk"])
    s = s[s.groupby("tarih").cumcount() < 8]
    s["R"] = (s.cikis / s.giris - 1 - MAL) * 100
    # kuyruk dolumu: tutan tavanlarda dolum oranı (bozulanlarda hep dolar); beklenen değer ağırlığı
    s["w"] = np.where((s.bacak == "kuyruk") & (s.y == 1), dolum, 1.0)
    return s


def ozet(s):
    w = s.w
    n = w.sum()
    return dict(islem=round(n, 1), ort=(s.R * w).sum() / n, isabet=((s.R > 0) * w).sum() / n * 100,
                tutma=(s.y * w).sum() / n * 100, toplam_TL=(s.R * w).sum() / 100 * 50000)


def fark_ci(a, b_):
    """Gün başına toplam TL farkı (v119 - v12), gün yeniden örneklemesiyle %95 aralık."""
    ga = (a.R * a.w / 100 * 50000).groupby(a.tarih).sum()
    gb = (b_.R * b_.w / 100 * 50000).groupby(b_.tarih).sum()
    gun = sorted(set(d.tarih))
    x = gb.reindex(gun, fill_value=0) - ga.reindex(gun, fill_value=0)
    rng = np.random.default_rng(1)
    bs = [x.values[rng.integers(0, len(x), len(x))].sum() for _ in range(5000)]
    return x.sum(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), (np.array(bs) <= 0).mean()


cikti = []
for dolum in (1.0, 0.5, 0.25):
    for kay in (0.0, 0.5, 1.0):
        for ad, a_, b_ in (("hepsi", BAS, SON), ("gelistirme Tem-Eyl", BAS, "2026-09-30"), ("kapali Eki-Ara", "2026-10-01", SON)):
            s12 = islemler("v12", dolum, kay)
            s19 = islemler("v119", dolum, kay)
            s12 = s12[(s12.tarih >= a_) & (s12.tarih <= b_)]
            s19 = s19[(s19.tarih >= a_) & (s19.tarih <= b_)]
            dsub = d
            f, lo, hi, p = fark_ci(s12, s19)
            for ver, s in (("v1.2", s12), ("v1.19", s19)):
                cikti.append(dict(donem=ad, kuyruk_dolum=dolum, erken_kayma=kay, surum=ver, **ozet(s),
                                  fark_TL_v119_eksi_v12=f, fark_ga_alt=lo, fark_ga_ust=hi, p_tek=p))
t = pd.DataFrame(cikti)
pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 200)
print(t.round(2).to_string())
Path("cikti").mkdir(exist_ok=True)
t.round(3).to_csv("cikti/karsilastirma.csv", index=False)

# değişen işlemler (taban senaryo)
s12, s19 = islemler("v12"), islemler("v119")
k12 = s12.set_index(["sembol", "tarih"])
k19 = s19.set_index(["sembol", "tarih"])
idx = k12.index.union(k19.index)
deg = []
for i in idx:
    a_ = k12.loc[i] if i in k12.index else None
    b_ = k19.loc[i] if i in k19.index else None
    ka = (a_.bacak, a_.dk, round(a_.R, 2)) if a_ is not None else None
    kb = (b_.bacak, b_.dk, round(b_.R, 2)) if b_ is not None else None
    if ka != kb:
        deg.append(dict(sembol=i[0], tarih=i[1].date(), v12=ka, v119=kb, tuttu=(a_ if a_ is not None else b_).y))
deg = pd.DataFrame(deg)
deg.to_csv("cikti/degisen_islemler.csv", index=False)
print(len(deg), "değişen işlem")
print(deg.head(40).to_string())
# 10:00 dakikasındaki erken girişler v1.19'da ne oldu
e10 = s12[(s12.bacak == "erken") & (s12.dk == 600)]
print("v1.2 10:00 erken giriş:", len(e10), "ort R", e10.R.mean().round(2), "isabet", (e10.R > 0).mean().round(3),
      "| diğer erken:", s12[(s12.bacak == "erken") & (s12.dk > 600)].R.mean().round(2))
print(kume_ort(e10.R, e10.tarih))

# aylık: v1.2'nin 10:00 erken girişleri
e10 = e10.assign(ay=e10.tarih.dt.to_period("M"))
print(e10.groupby("ay").agg(n=("R", "size"), ort=("R", "mean"), isabet=("R", lambda x: (x > 0).mean())).round(2))
# aylık fark (taban)
g12 = (s12.R * s12.w / 100 * 50000).groupby(s12.tarih.dt.to_period("M")).sum()
g19 = (s19.R * s19.w / 100 * 50000).groupby(s19.tarih.dt.to_period("M")).sum()
print(pd.DataFrame({"v12": g12, "v119": g19, "fark": g19 - g12}).round(0))
