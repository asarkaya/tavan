"""Deney D2: ertesi gün çıkış zamanlaması (DENEYLER.md). H-D2a günlük, H-D2b saatlik veriyle.

Kullanım: python derin/cikis_d2.py <olaylar.parquet> <gunluk.parquet> <tahminler.parquet> <çıktı klasörü>
          --tahmin-kod tahmin/kod [--saatlik-ham data/ham/1h] [--kapali]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from istat import kume_fark  # noqa: E402

MALIYET = 0.0015
A_DONEM = {"gel": ("2021-02-01", "2023-12-31"), "dog": ("2024-01-01", "2024-12-31"), "kap": ("2025-01-01", "2026-12-04")}
B_DONEM = {"gel": ("2024-12-09", "2025-06-30"), "dog": ("2025-07-01", "2025-12-31"), "kap": ("2026-01-01", "2026-12-04")}


def ileri(g: pd.DataFrame) -> pd.DataFrame:
    """D+1 ve D+2 alanları (en son pay cinsinden; temettü geri eklenir)."""
    g = g.sort_values(["sembol", "tarih"]).copy()
    s = g.groupby("sembol", sort=False)
    for n in (1, 2):
        ard = (s["gun_no"].shift(-n) - g["gun_no"]) == n
        g[f"o{n}"] = (s["open"].shift(-n) + s["temettu"].shift(-n)).where(ard)
        g[f"c{n}"] = (s["close"].shift(-n) + s["temettu"].shift(-n)).where(ard)
        g[f"at{n}"] = s["acilis_tavanda"].shift(-n).where(ard)
        g[f"tk{n}"] = s["tavan_kapanis"].shift(-n).where(ard)
        g[f"tut{n}"] = s["tutarli"].shift(-n).where(ard)
        g[f"tarih{n}"] = s["tarih"].shift(-n).where(ard)
    return g[["sembol", "tarih", "o1", "c1", "at1", "tk1", "tut1", "o2", "c2", "at2", "tk2", "tut2", "tarih1", "tarih2"]]


def donem(d, a, b):
    return d[(d.tarih >= a) & (d.tarih <= b)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("olaylar", type=Path)
    ap.add_argument("gunluk", type=Path)
    ap.add_argument("tahminler", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--tahmin-kod", type=Path, default=Path("tahmin/kod"))
    ap.add_argument("--saatlik-ham", type=Path)
    ap.add_argument("--kapali", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, str(a.tahmin_kod))
    from model import olay_kumesi  # noqa: E402

    a.cikti.mkdir(parents=True, exist_ok=True)
    d = olay_kumesi(pd.read_parquet(a.olaylar), "degdi")
    d = d[d["y"] == 1].merge(ileri(pd.read_parquet(a.gunluk)), on=["sembol", "tarih"], how="left")
    d = d.merge(pd.read_parquet(a.tahminler)[["sembol", "tarih", "p_lgb"]], on=["sembol", "tarih"], how="left")
    d = d[d["o1"].notna() & d["tut1"].fillna(False).astype(bool)].copy()
    d["R_acilis"] = (d["o1"] / d["tavan_d"] - 1 - MALIYET) * 100
    d["R_V1"] = (d["c1"] / d["tavan_d"] - 1 - MALIYET) * 100
    v2_ok = d["tk1"].fillna(False).astype(bool) & d["o2"].notna() & d["tut2"].fillna(False).astype(bool)
    d["R_V2"] = np.where(v2_ok, (d["o2"] / d["tavan_d"] - 1 - MALIYET) * 100, d["R_V1"])
    # V2'de D+2 verisi eksikse (tavanda kapandı ama D+2 yok/tutarsız) olay dışarıda
    d.loc[d["tk1"].fillna(False).astype(bool) & ~v2_ok, "R_V2"] = np.nan
    d["at1"] = d["at1"].fillna(False).astype(bool)
    pd.set_option("display.width", 250)
    ozet = {"olay": len(d), "D+1_tavanda_acan_oran": d["at1"].mean()}
    print(f"geceye kalan olay {len(d):,}; D+1 tavanda açan %{100 * d.at1.mean():.1f}")

    # ---- H-D2a
    A = d[d["at1"]].dropna(subset=["R_V2"]).copy()
    A["f1"], A["f2"] = A["R_V1"] - A["R_acilis"], A["R_V2"] - A["R_acilis"]
    A["sifir"] = 0.0
    tab = []
    for ad, (b0, b1) in A_DONEM.items():
        if ad == "kap" and not a.kapali:
            continue
        x = donem(A, b0, b1)
        for v in ("V1", "V2"):
            r = kume_fark(x[f"R_{v}"] - x["R_acilis"], pd.Series(True, index=x.index), x["tarih"], yon=0) if False else None
            f = x[f"R_{v}"] - x["R_acilis"]
            # tek örneklem ortalaması: grup bayrağı yerine sıfırla karşılaştırma (gün kümeli bootstrap)
            gun = x["tarih"].to_numpy()
            s = pd.DataFrame({"f": f.to_numpy(), "g": gun}).groupby("g")["f"].agg(["sum", "size"]).to_numpy(float)
            rng = np.random.default_rng(13)
            W = rng.multinomial(len(s), np.full(len(s), 1 / len(s)), size=2000)
            fb = (W @ s[:, 0]) / (W @ s[:, 1])
            tab.append({"donem": ad, "varyant": v, "olay": len(x), "D+1_tavanda_kapanis": x["tk1"].astype(float).mean(),
                        "R_acilis": x["R_acilis"].mean(), "R_varyant": x[f"R_{v}"].mean(), "fark": f.mean(),
                        "ga_alt": np.percentile(fb, 2.5), "ga_ust": np.percentile(fb, 97.5),
                        "p_ust": (np.sum(fb <= 0) + 1) / 2001, "p_alt": (np.sum(fb >= 0) + 1) / 2001,
                        "medyan_fark": f.median(), "kazanan_oran": (f > 0).mean()})
    ta = pd.DataFrame(tab)
    ta.to_csv(a.cikti / ("d2a_kapali.csv" if a.kapali else "d2a.csv"), index=False)
    print("\nH-D2a (D+1 tavanda açanlar)")
    print(ta.round(3).to_string())
    yil = A.groupby(A.tarih.dt.year).agg(olay=("f2", "size"), V1=("f1", "mean"), V2=("f2", "mean"),
                                         tk1=("tk1", lambda s: s.astype(float).mean()))
    if not a.kapali:
        yil = yil[yil.index <= 2024]
    print(yil.round(3).to_string())
    pp = A[(A.p_lgb >= 0.75)]
    if not a.kapali:
        pp = pp[pp.tarih <= "2024-12-31"]
    print(f"puan ≥0,75 alt küme: {len(pp)} olay, V1 {pp.f1.mean():.3f}, V2 {pp.f2.mean():.3f}")

    # ---- H-D2b
    if a.saatlik_ham is not None:
        sys.path.insert(0, str(a.tahmin_kod))
        from saatlik import oku  # noqa: E402
        h = oku(a.saatlik_ham)
        h = h[~h.sembol.isin(["XU100", "XUTUM", "XU030"])]
        b0 = h[h.bar == 0][["sembol", "tarih", "open", "close"]].rename(columns={"tarih": "tarih1", "open": "h_o0", "close": "h_c0"})
        b1 = h[h.bar == 1][["sembol", "tarih", "close"]].rename(columns={"tarih": "tarih1", "close": "h_c1"})
        B = d[~d["at1"]].merge(b0, on=["sembol", "tarih1"], how="inner").merge(b1, on=["sembol", "tarih1"], how="left")
        B = B[(B.h_o0 > 0) & (B.h_c0 > 0)]
        oran = B["h_c0"] / B["h_o0"]
        B = B[oran.between(0.85, 1.15)]
        B["R_1030"] = ((B["o1"] / B["tavan_d"]) * (B["h_c0"] / B["h_o0"]) - 1 - MALIYET) * 100
        B["R_1130"] = ((B["o1"] / B["tavan_d"]) * (B["h_c1"] / B["h_o0"]) - 1 - MALIYET) * 100
        B["fb"] = B["R_1030"] - B["R_acilis"]
        tb = []
        for ad, (x0, x1) in B_DONEM.items():
            if ad == "kap" and not a.kapali:
                continue
            x = donem(B, x0, x1)
            s = pd.DataFrame({"f": x["fb"].to_numpy(), "g": x["tarih"].to_numpy()}).groupby("g")["f"].agg(["sum", "size"]).to_numpy(float)
            rng = np.random.default_rng(17)
            W = rng.multinomial(len(s), np.full(len(s), 1 / len(s)), size=2000)
            fb = (W @ s[:, 0]) / (W @ s[:, 1])
            tb.append({"donem": ad, "olay": len(x), "R_acilis": x["R_acilis"].mean(), "R_1030": x["R_1030"].mean(),
                       "R_1130": x["R_1130"].mean(), "R_kapanis": x["R_V1"].mean(), "fark_1030": x["fb"].mean(),
                       "ga_alt": np.percentile(fb, 2.5), "ga_ust": np.percentile(fb, 97.5),
                       "p_cift": 2 * min((np.sum(fb <= 0) + 1), (np.sum(fb >= 0) + 1)) / 2001})
        tbb = pd.DataFrame(tb)
        tbb.to_csv(a.cikti / ("d2b_kapali.csv" if a.kapali else "d2b.csv"), index=False)
        print("\nH-D2b (D+1 tavanda açmayanlar): açılış vs 10:30")
        print(tbb.round(3).to_string())
        if not a.kapali:
            x = donem(B, *B_DONEM["gel"]).copy()
            x["bosluk"] = pd.qcut(x["R_acilis"], 3, labels=["düşük", "orta", "yüksek"])
            print(x.groupby("bosluk", observed=True)[["R_acilis", "R_1030", "R_1130", "R_V1"]].mean().round(2).to_string())
    (a.cikti / ("d2_ozet_kapali.json" if a.kapali else "d2_ozet.json")).write_text(json.dumps(ozet, indent=1))


if __name__ == "__main__":
    main()
