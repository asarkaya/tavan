"""Model sonuçlarının sağlamlık kontrolleri: likidite, ek maliyet, çeyrekler, hisse yoğunlaşması, dolum oranı eşiği.

Kullanım:  python tahmin/saglamlik.py data/sonuc
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from model import TEST_YILLARI


def ozet(x: pd.DataFrame, ad: str, yil_sayisi: int) -> dict:
    yl = x.groupby("yil").R.mean() * 100
    return {"kume": ad, "islem": len(x), "yilda_islem": round(len(x) / yil_sayisi), "tutma_%": x.y.mean() * 100,
            "R_ort_%": x.R.mean() * 100, "R_medyan_%": x.R.median() * 100, "kazanc_%": (x.R > 0).mean() * 100,
            "en_kotu_yil_R_%": yl.min(), "zararli_yil": int((yl < 0).sum())}


def basabas_dolum(x: pd.DataFrame) -> float:
    """Bozulanlarda emir hep dolarken tutanlarda en az hangi oranda dolmalı ki ortalama getiri sıfır olsun."""
    th, tb = x[x.y == 1], x[x.y == 0]
    kazanc, kayip = th.R.sum(), -tb.R.sum()
    return kayip / kazanc if kazanc > 0 else np.nan


def main():
    kok = Path(sys.argv[1])
    cikti = kok / "saglamlik"
    cikti.mkdir(parents=True, exist_ok=True)
    for tur, esikler in (("degdi", (0.0, 0.7, 0.75, 0.8)), ("yak1", (0.0, 0.55, 0.6, 0.65))):
        t = pd.read_parquet(kok / tur / "tahminler.parquet").dropna(subset=["p_lgb"])
        t = t[t.tarih.dt.year.isin(TEST_YILLARI)].assign(yil=lambda d: d.tarih.dt.year)
        n = t.yil.nunique()
        t["hacim_tl20"] = np.expm1(t["hacim20"])
        satir = []
        for lim in (0, 5e6, 20e6, 50e6):
            for e in esikler:
                x = t[(t.hacim_tl20 >= lim) & (t.p_lgb >= e)]
                r = ozet(x, f"hacim>={lim/1e6:.0f}M TL, puan>={e}", n)
                r["basabas_dolum_tutanlarda_%"] = basabas_dolum(x) * 100
                satir.append(r)
        pd.DataFrame(satir).round(2).to_csv(cikti / f"{tur}_likidite.csv", index=False)
        satir = []
        for ek in (0.0, 0.002, 0.005, 0.01):
            for e in esikler:
                x = t[t.p_lgb >= e]
                satir.append({"ek_maliyet_%": ek * 100, "puan_esigi": e, "R_ort_%": (x.R - ek).mean() * 100,
                              "zararli_yil": int(((x.groupby("yil").R.mean() - ek) < 0).sum())})
        pd.DataFrame(satir).round(2).to_csv(cikti / f"{tur}_maliyet.csv", index=False)
        e = esikler[2]
        x = t[t.p_lgb >= e].assign(ceyrek=lambda d: d.tarih.dt.to_period("Q").astype(str))
        q = x.groupby("ceyrek").agg(islem=("R", "size"), tutma=("y", "mean"), R_ort=("R", "mean"))
        q["tutma"] *= 100; q["R_ort"] *= 100
        q.round(2).to_csv(cikti / f"{tur}_ceyrek_puan{e}.csv")
        k = x.groupby("sembol").R.agg(["size", "sum"]).sort_values("sum", ascending=False)
        ilk10 = k["sum"].head(10).sum() / k["sum"].sum() * 100
        geri = x[~x.sembol.isin(k.head(10).index)].R.mean() * 100
        print(f"[{tur}] puan>={e}: {len(x)} işlem, {x.sembol.nunique()} farklı hisse, en kârlı 10 hissenin payı %{ilk10:.0f}, "
              f"onlar hariç R %{geri:.2f}; zararlı çeyrek {int((q.R_ort < 0).sum())}/{len(q)}")
        print(pd.read_csv(cikti / f"{tur}_likidite.csv").to_string())
        print(pd.read_csv(cikti / f"{tur}_maliyet.csv").to_string())


if __name__ == "__main__":
    main()
