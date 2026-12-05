"""1 dk mum geçmişinde tavana yaklaşan günler için giriş/çıkış kurallarını dener.

Kullanım:  python kayit/gecmis_kural.py <gecmis klasörü> <çıktı klasörü> [--bas 2026-07-01]

Her (hisse, gün) için, sürekli seansta fiyat tavanın %u altına ilk geldiğinde (u = 3,2,1,0) giriş
yapıldığı varsayılır. Giriş fiyatı = max(eşik, mum açılışı) (tavanla sınırlı); u=0 tavandan kuyruğa
giriştir ve dolum varsayımı gerektirir. Açılış seansında tavanda açılan günler ayrı tutulur.
Çıkış kuralları:
  tut     : gün sonu tavanda kapanırsa ertesi açılışta, değilse kapanışta sat
  bozulma : tavana değdikten sonra fiyat tavanın %s altına inerse o seviyeden sat; tavana hiç
            değmeden girişin %st altına inerse sat; aksi halde 'tut'
  zaman   : girişten Z dk içinde tavana değmezse o mumun kapanışından sat; aksi halde 'bozulma'
Getiriler %; komisyon (gidiş-dönüş %0,1) düşülür.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from gecmis_olaylar import adim, oku, tam_gunler, tavan_fiyati

KOM = 0.10
ESIKLER = [0.03, 0.02, 0.01, 0.0]


def gunleri_isle(sembol: str, d: pd.DataFrame, bas: str, s_list, st, z_list, tam: set) -> list[dict]:
    g = d.groupby("gun", sort=True).agg(kapanis=("kapanis", "last"), acilis=("acilis", "first"),
                                        yuksek=("yuksek", "max"), son_dk=("dk", "max"),
                                        hacim=("hacim", "sum"))
    g["baz"] = g["kapanis"].shift(1)
    g["e_acilis"] = g["acilis"].shift(-1)
    g["hacim_ort20"] = g["hacim"].shift(1).rolling(20, min_periods=5).mean()
    g = g.iloc[1:]
    g = g[(g.index >= pd.Timestamp(bas)) & g.index.isin(list(tam)) & (g["baz"] > 0)]
    g["tavan"] = tavan_fiyati(g["baz"].values)
    g["yari"] = 0.5 * adim(g["tavan"].values)
    g = g[(g["yuksek"] >= g["tavan"] * 0.97 - g["yari"]) & (g["yuksek"] <= g["tavan"] + g["yari"] + 1e-9)]
    out = []
    gruplar = {k: v for k, v in d.groupby("gun")}
    for gun, o in g.iterrows():
        x = gruplar[gun]
        t, y = o["tavan"], o["yari"]
        dk = x["dk"].values
        ac, yu, du, ka = (x[c].values for c in ("acilis", "yuksek", "dusuk", "kapanis"))
        surekli = (dk >= 600) & (dk < 1080)
        acilis_tavanda = bool(ac[0] >= t - y)
        kapanis_tavanda = bool(o["kapanis"] >= t - y)
        gun_kapanis = float(o["kapanis"])
        e_ac = o["e_acilis"]
        tavanda = yu >= t - y
        idx_s = np.flatnonzero(surekli)
        if len(idx_s) == 0:
            continue
        temel = {"sembol": sembol, "tarih": gun.date().isoformat(), "tavan": t, "baz": o["baz"],
                 "acilis_tavanda": acilis_tavanda, "kapanis_tavanda": kapanis_tavanda,
                 "degdi": bool(tavanda[surekli].any() or acilis_tavanda),
                 "hacim_kat_gunsonu": o["hacim"] / o["hacim_ort20"] if o["hacim_ort20"] else np.nan,
                 "acilis_getiri": 100 * (ac[0] / o["baz"] - 1)}
        for u in ESIKLER:
            esik = t * (1 - u) - (y if u == 0 else 0)
            # giriş: ilk sürekli seans mumu, yüksek >= eşik; tavanda açılan günlerde 10:00 mumu sayılmaz
            aday = idx_s[yu[idx_s] >= esik]
            if acilis_tavanda:
                continue
            if len(aday) == 0:
                continue
            i = int(aday[0])
            p = t if u == 0 else min(max(t * (1 - u), ac[i]), t)
            if u > 0 and ac[i] >= t - y:
                continue  # mum doğrudan tavanda açıldı: eşik fiyatından alım gerçekçi değil
            def bitis(cikis):
                return 100 * (cikis / p - 1) - KOM
            # tut
            r_tut = bitis(e_ac) if (kapanis_tavanda and pd.notna(e_ac)) else bitis(gun_kapanis)
            hv = x["hacim"].values
            rec = dict(temel, u=u, giris_dk=int(dk[i]), giris=p,
                       hacim_giris_kat=(hv[: i + 1].sum() / o["hacim_ort20"]) if o["hacim_ort20"] else np.nan,
                       tl_giris=float((hv[: i + 1] * ka[: i + 1]).sum()),
                       tavana_degdi_sonra=bool(tavanda[i:][surekli[i:]].any()),
                       r_kapanis=bitis(gun_kapanis), r_tut=r_tut,
                       r_eacilis=bitis(e_ac) if pd.notna(e_ac) else np.nan)
            sonra = np.arange(i, len(x))
            sonra = sonra[surekli[sonra]]
            for s in s_list:
                for z in [None] + list(z_list):
                    cik = None
                    degdi = u == 0
                    for j in sonra:
                        if not degdi and z is not None and dk[j] - dk[i] >= z:
                            cik = ka[j]; break
                        if not degdi and j > i and du[j] <= p * (1 - st):
                            cik = min(ac[j], p * (1 - st)); break
                        if degdi and j > i and du[j] <= t * (1 - s):
                            cik = min(ac[j], t * (1 - s)); break
                        if yu[j] >= t - y:
                            degdi = True
                    r = bitis(cik) if cik is not None else r_tut
                    ad = f"r_boz{int(s*1000)}" + (f"_z{z}" if z is not None else "")
                    rec[ad] = r
            out.append(rec)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("klasor"); ap.add_argument("cikti")
    ap.add_argument("--bas", default="2026-07-01")
    a = ap.parse_args()
    cik = Path(a.cikti); cik.mkdir(parents=True, exist_ok=True)
    tum = []
    dosyalar = sorted(Path(a.klasor).glob("*_Min.csv"))
    tam = tam_gunler(dosyalar)
    for f in dosyalar:
        s = f.name.rsplit("_", 1)[0]
        try:
            tum += gunleri_isle(s, oku(f), a.bas, s_list=[0.005, 0.01, 0.02], st=0.02, z_list=[5, 10, 20], tam=tam)
        except Exception as e:
            print("hata", s, e)
    df = pd.DataFrame(tum)
    df.to_csv(cik / "girisler.csv", index=False)
    print(len(df), "giriş satırı")


if __name__ == "__main__":
    main()
