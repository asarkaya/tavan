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

D = Path("/tmp/tp/data")
MIN = Path("/mnt/user-data/uploads/TavanData/gecmis")
BAS, SON = "2026-07-01", "2026-12-04"
MAL = 0.0015
LIK = 30e6
KES = [(m, m) for m in (600, 601, 605, 610, 615, 620, 630)]

o = pd.read_parquet("/tmp/tp/degdi_puan.parquet").rename(columns={"py":"p_yak1","pd":"p_degme"})
o = o[(o.tarih >= BAS) & (o.tarih <= SON) & (o.acilis_tavanda == 0)]
o = o[(o.open / o.baz - 1) > 0.02]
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
        for ver, enerken in KES:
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
                     **{"e_"+str(k): ilk.get(("erken", k)) for k,_ in KES}, ku=ilk.get(("kuyruk", "*")),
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
        e = getattr(r, "e_"+str(ver))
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



import itertools
res=[]
for m,_ in KES:
  for dol in (1.0,0.5):
    s_=islemler(m,dol)
    for ad,a,bb in (("hepsi",BAS,SON),("Tem-Eyl",BAS,"2026-09-30"),("Eki-Ara","2026-10-01",SON)):
        x=s_[(s_.tarih>=a)&(s_.tarih<=bb)]
        e=x[x.bacak=="erken"]
        res.append(dict(kesim=f"{m//60}:{m%60:02d}",dolum=dol,donem=ad,**ozet(x),erken_n=len(e),erken_ort=e.R.mean()))
t=pd.DataFrame(res); pd.set_option("display.width",250)
print(t.round(2).to_string())
t.to_csv("kesim_sonuc.csv",index=False)
s0=islemler(600)
e=s0[s0.bacak=="erken"].copy(); e["ay"]=e.tarih.dt.to_period("M"); e["grup"]=pd.cut(e.dk,[0,604,614,629,2000],labels=["10:00-04","10:05-14","10:15-29","10:30+"])
print(e.pivot_table(index="ay",columns="grup",values="R",aggfunc=["mean","count"]).round(2))
