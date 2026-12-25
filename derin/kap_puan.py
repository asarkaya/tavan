"""Deney K son adım: geçen haber özelliklerinin günlük puana örneklem dışı katkısı (DENEYLER.md).

Temel model ile haber özellikli model aynı walk-forward düzende (tahmin/kod/model.py) eğitilir; AUC farkı ve
puan eşiklerinde işlem başı getiri karşılaştırılır. Temiz dönem 2025-01 → 2026-06 (seçimde kullanılmadı).
Kullanım: python derin/kap_puan.py <olay_kap.parquet> <çıktı klasörü> --tahmin-kod tahmin/kod
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

EK = {"bistech_7g_var": ("bistech_7g", 1), "bistech_30g_var": ("bistech_30g", 1),
      "olagandisi_7g_var": ("k40_7g", 1), "olagandisi_30g_var": ("k40_30g", 1)}
DONEM = {"secim_2022_2024": ("2022-01-01", "2024-12-31"), "temiz_2025_2026H1": ("2025-01-01", "2026-06-30"),
         "gorulmus_2026H2": ("2026-07-01", "2026-12-31")}


def auc_fark(y, p0, p1, gun, B=2000, seed=11):
    d = pd.DataFrame({"y": y, "p0": p0, "p1": p1, "gun": gun}).reset_index(drop=True)
    gunler = d["gun"].unique()
    idx = d.groupby("gun").indices
    rng = np.random.default_rng(seed)
    f = []
    for _ in range(B):
        sec = rng.choice(gunler, len(gunler), replace=True)
        ii = np.concatenate([idx[g] for g in sec])
        x = d.iloc[ii]
        if x.y.nunique() < 2:
            continue
        f.append(roc_auc_score(x.y, x.p1) - roc_auc_score(x.y, x.p0))
    f = np.array(f)
    a0, a1 = roc_auc_score(d.y, d.p0), roc_auc_score(d.y, d.p1)
    return {"auc_temel": a0, "auc_haber": a1, "fark": a1 - a0, "ga_alt": np.percentile(f, 2.5),
            "ga_ust": np.percentile(f, 97.5), "p_tek": (np.sum(f <= 0) + 1) / (len(f) + 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("olay_kap", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--tahmin-kod", type=Path, default=Path("tahmin/kod"))
    a = ap.parse_args()
    sys.path.insert(0, str(a.tahmin_kod))
    from model import olay_kumesi, walk_forward  # noqa: E402
    from ozellikler import OZELLIKLER  # noqa: E402

    a.cikti.mkdir(parents=True, exist_ok=True)
    d = olay_kumesi(pd.read_parquet(a.olay_kap), "degdi")
    for ad, (kol, esik) in EK.items():
        d[ad] = (d[kol] >= esik).astype(float)
    temel = [c for c in OZELLIKLER if c != "acilis_tavanda_i"]
    d[temel] = d[temel].replace([np.inf, -np.inf], np.nan)
    t0 = walk_forward(d, temel)
    t1 = walk_forward(d, temel + list(EK))
    d["p0"], d["p1"] = t0["p_lgb"], t1["p_lgb"]
    d["R100"] = d["R"] * 100
    onem = t1.attrs["onem"]
    pay = (onem.div(onem.sum()) * 100).loc[list(EK)]
    sat, esik_tab = [], []
    for ad, (b0, b1) in DONEM.items():
        x = d[(d.tarih >= b0) & (d.tarih <= b1)].dropna(subset=["p0", "p1"])
        if len(x) < 100:
            continue
        sat.append({"donem": ad, "olay": len(x), **auc_fark(x.y.to_numpy(), x.p0.to_numpy(), x.p1.to_numpy(), x.tarih.to_numpy())})
        for e in (0.70, 0.75, 0.80):
            for m in ("p0", "p1"):
                s = x[x[m] >= e]
                esik_tab.append({"donem": ad, "esik": e, "model": "temel" if m == "p0" else "haber", "islem": len(s),
                                 "tutma": s.y.mean(), "R_ort": s.R100.mean()})
    s = pd.DataFrame(sat)
    e = pd.DataFrame(esik_tab)
    s.to_csv(a.cikti / "puan_katkisi_auc.csv", index=False)
    e.to_csv(a.cikti / "puan_katkisi_esik.csv", index=False)
    pay.round(2).to_csv(a.cikti / "puan_katkisi_onem.csv")
    d[["sembol", "tarih", "y", "R", "p0", "p1"] + list(EK)].to_parquet(a.cikti / "puan_katkisi_tahmin.parquet", index=False)
    pd.set_option("display.width", 250)
    print(s.round(4).to_string())
    print(e.round(3).to_string())
    print("önem payı (%, yıllara göre):")
    print(pay.round(2).to_string())


if __name__ == "__main__":
    main()
