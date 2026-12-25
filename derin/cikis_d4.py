"""Deney D4: bozulan pozisyonun (y=0) çıkışı (DENEYLER.md).

Kullanım: python derin/cikis_d4.py <olaylar.parquet> <gunluk.parquet> <çıktı klasörü> --tahmin-kod tahmin/kod
          --saatlik-ham data/ham/1h [--kapali]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from cikis_d2 import A_DONEM, B_DONEM, MALIYET, donem, ileri  # noqa: E402
from istat import kume_ort  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("olaylar", type=Path)
    ap.add_argument("gunluk", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--tahmin-kod", type=Path, default=Path("tahmin/kod"))
    ap.add_argument("--saatlik-ham", type=Path, required=True)
    ap.add_argument("--kapali", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, str(a.tahmin_kod))
    from model import olay_kumesi  # noqa: E402
    from saatlik import oku  # noqa: E402

    a.cikti.mkdir(parents=True, exist_ok=True)
    d = olay_kumesi(pd.read_parquet(a.olaylar), "degdi")
    d = d[d.y == 0].merge(ileri(pd.read_parquet(a.gunluk)), on=["sembol", "tarih"], how="left")
    d = d[d.o1.notna() & d.tut1.fillna(False).astype(bool)].copy()
    d["R_kapanis"] = (d["close"] / d["tavan_d"] - 1 - MALIYET) * 100
    d["R_acilis1"] = (d["o1"] / d["tavan_d"] - 1 - MALIYET) * 100
    d["R_kapanis1"] = (d["c1"] / d["tavan_d"] - 1 - MALIYET) * 100
    d["f_a"] = d["R_acilis1"] - d["R_kapanis"]
    pd.set_option("display.width", 250)
    ek = "_kapali" if a.kapali else ""
    ta = []
    for ad, (b0, b1) in A_DONEM.items():
        if ad == "kap":
            continue          # D4a doğrulamayı geçemedi (GUNLUK.md): kapalı teste bakılmaz
        x = donem(d, b0, b1)
        ta.append({"donem": ad, "R_kapanis": x.R_kapanis.mean(), "R_acilis1": x.R_acilis1.mean(),
                   "R_kapanis1": x.R_kapanis1.mean(), **kume_ort(x.f_a, x.tarih)})
    ta = pd.DataFrame(ta)
    ta.to_csv(a.cikti / f"d4a{ek}.csv", index=False)
    print(f"bozulan olay {len(d):,}\nD4a: D+1 açılış − D kapanış")
    print(ta.round(3).to_string())

    h = oku(a.saatlik_ham)
    h = h[~h.sembol.isin(["XU100", "XUTUM", "XU030"])]
    b0 = h[h.bar == 0][["sembol", "tarih", "open", "close"]].rename(columns={"tarih": "tarih1", "open": "h_o0", "close": "h_c0"})
    b1 = h[h.bar == 1][["sembol", "tarih", "close"]].rename(columns={"tarih": "tarih1", "close": "h_c1"})
    B = d.merge(b0, on=["sembol", "tarih1"], how="inner").merge(b1, on=["sembol", "tarih1"], how="left")
    B = B[(B.h_o0 > 0) & (B.h_c0 > 0) & (B.h_c0 / B.h_o0).between(0.85, 1.15)].copy()
    B["R_1030"] = ((B.o1 / B.tavan_d) * (B.h_c0 / B.h_o0) - 1 - MALIYET) * 100
    B["R_1130"] = ((B.o1 / B.tavan_d) * (B.h_c1 / B.h_o0) - 1 - MALIYET) * 100
    B["f_b"] = B["R_1030"] - B["R_acilis1"]
    tb = []
    for ad, (x0, x1) in B_DONEM.items():
        if ad == "kap" and not a.kapali:
            continue
        x = donem(B, x0, x1)
        tb.append({"donem": ad, "R_kapanis": x.R_kapanis.mean(), "R_acilis1": x.R_acilis1.mean(), "R_1030": x.R_1030.mean(),
                   "R_1130": x.R_1130.mean(), "R_kapanis1": x.R_kapanis1.mean(), **kume_ort(x.f_b, x.tarih)})
    tb = pd.DataFrame(tb)
    tb.to_csv(a.cikti / f"d4b{ek}.csv", index=False)
    print("\nD4b: D+1 10:30 − D+1 açılış")
    print(tb.round(3).to_string())


if __name__ == "__main__":
    main()
