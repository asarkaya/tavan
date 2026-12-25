"""Deney K keşif taraması (DENEYLER.md): geliştirme 2021-02 → 2023-12, doğrulama 2024, kapalı test 2025-01 → 2026-06.

Kullanım: python derin/kap_tarama.py <olay_kap.parquet> <konular.csv> <çıktı klasörü> --tahmin-kod tahmin/kod [--kapali]
--kapali yalnız bir kez verilir (GUNLUK.md'ye yazılır).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from istat import bh, holm, kume_fark  # noqa: E402

GEL = ("2021-02-01", "2023-12-31")
DOG = ("2024-01-01", "2024-12-31")
KAP = ("2025-01-01", "2026-06-30")
GORULMUS = ("2026-07-01", "2026-12-31")
MIN_N = 150
EN_COK = 10


def bayraklar(d: pd.DataFrame, n_konu: int) -> pd.DataFrame:
    f = {}
    for i in range(n_konu):
        for p in ("gece", "7g", "30g"):
            f[f"k{i:02d}_{p}"] = d[f"k{i:02d}_{p}"] > 0
    for ad in ("devre", "bistech", "kap_tum"):
        f[f"{ad}_30g_ge1"] = d[f"{ad}_30g"] >= 1
        f[f"{ad}_30g_ge3"] = d[f"{ad}_30g"] >= 3
    return pd.DataFrame(f, index=d.index)


def donem(d, a, b):
    return d[(d["tarih"] >= a) & (d["tarih"] <= b)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("olay_kap", type=Path)
    ap.add_argument("konular", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--tahmin-kod", type=Path, default=Path("tahmin/kod"))
    ap.add_argument("--kapali", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, str(a.tahmin_kod))
    from model import olay_kumesi  # noqa: E402

    a.cikti.mkdir(parents=True, exist_ok=True)
    konular = pd.read_csv(a.konular)["konu"].tolist()
    d = olay_kumesi(pd.read_parquet(a.olay_kap), "degdi").reset_index(drop=True)
    B = bayraklar(d, len(konular))
    d = pd.concat([d[["sembol", "tarih", "y", "R"]], B], axis=1)
    d["R100"] = d["R"] * 100
    ad_konu = {f"k{i:02d}": k for i, k in enumerate(konular)}

    g = donem(d, *GEL)
    satir = []
    for c in B.columns:
        n1 = int(g[c].sum())
        if n1 < MIN_N or n1 > len(g) - MIN_N:
            continue
        r = kume_fark(g["y"], g[c], g["tarih"], yon=0)
        satir.append({"ozellik": c, "konu": ad_konu.get(c[:3], c), **r})
    t = pd.DataFrame(satir)
    t["q_bh"] = bh(t.set_index("ozellik")["p_boot"]).reindex(t["ozellik"]).to_numpy()
    t = t.sort_values("p_boot")
    t.to_csv(a.cikti / "gelistirme_tarama.csv", index=False)
    aday = t[t["q_bh"] < 0.10].head(EN_COK)
    print(f"geliştirme: {len(g):,} olay, {len(t)} özellik test edildi, BH q<0,10: {int((t.q_bh < 0.10).sum())}, aday {len(aday)}")
    pd.set_option("display.width", 250, "display.max_colwidth", 60)
    print(t.head(25)[["ozellik", "konu", "n1", "ort1", "ort0", "fark", "ga_alt", "ga_ust", "p_boot", "q_bh"]].round(4).to_string())

    v = donem(d, *DOG)
    dog = []
    for _, r in aday.iterrows():
        yon = 1 if r["fark"] > 0 else -1
        x = kume_fark(v["y"], v[r["ozellik"]], v["tarih"], yon=yon)
        xr = kume_fark(v["R100"], v[r["ozellik"]], v["tarih"], yon=0)
        dog.append({"ozellik": r["ozellik"], "konu": r["konu"], "gel_fark": r["fark"], "yon": yon, **x,
                    "R_fark": xr["fark"], "R_ga_alt": xr["ga_alt"], "R_ga_ust": xr["ga_ust"],
                    "gecti": bool(np.sign(x["fark"]) == yon and x["p_boot"] < 0.05)})
    dg = pd.DataFrame(dog)
    dg.to_csv(a.cikti / "dogrulama_2024.csv", index=False)
    if len(dg):
        print(f"\ndoğrulama 2024: {len(v):,} olay")
        print(dg[["ozellik", "konu", "gel_fark", "n1", "ort1", "ort0", "fark", "ga_alt", "ga_ust", "p_boot", "R_fark", "gecti"]].round(4).to_string())

    if a.kapali:
        gecen = dg[dg["gecti"]] if len(dg) else dg
        k = donem(d, *KAP)
        out, p = [], {}
        for _, r in gecen.iterrows():
            x = kume_fark(k["y"], k[r["ozellik"]], k["tarih"], yon=int(r["yon"]))
            xr = kume_fark(k["R100"], k[r["ozellik"]], k["tarih"], yon=0)
            gm = donem(d, *GORULMUS)
            xg = kume_fark(gm["y"], gm[r["ozellik"]], gm["tarih"], yon=int(r["yon"])) if gm[r["ozellik"]].sum() >= 20 else {}
            out.append({"ozellik": r["ozellik"], "konu": r["konu"], "yon": r["yon"], **x, "R_fark": xr["fark"],
                        "R_ga_alt": xr["ga_alt"], "R_ga_ust": xr["ga_ust"],
                        "gorulmus_fark": xg.get("fark", np.nan), "gorulmus_n1": xg.get("n1", 0)})
            p[r["ozellik"]] = x["p_boot"]
        h = holm(p) if p else {}
        kt = pd.DataFrame(out)
        if len(kt):
            kt["holm_p"] = kt["ozellik"].map(lambda z: h[z][0])
            kt["gecti"] = kt["ozellik"].map(lambda z: h[z][1])
        kt.to_csv(a.cikti / "kapali_test_2025_2026.csv", index=False)
        print(f"\nKAPALI TEST 2025-01 → 2026-06: {len(k):,} olay")
        print(kt.round(4).to_string() if len(kt) else "doğrulamayı geçen aday yok")


if __name__ == "__main__":
    main()
