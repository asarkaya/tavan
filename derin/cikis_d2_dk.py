"""D2b sağlamlık (kapalı testten SONRA, betimleyici): Matriks 1 dk ile D+1 açılış seansı fiyatı ve sonraki dakikalar.

Kullanım: python derin/cikis_d2_dk.py <gecmis klasörü> <olaylar.parquet> <gunluk.parquet> <çıktı.csv> --tahmin-kod tahmin/kod
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from cikis_d2 import MALIYET, ileri  # noqa: E402
from kilit_olay import oku_min  # noqa: E402

ANLAR = {"10:04": 604, "10:14": 614, "10:29": 629, "10:59": 659, "11:29": 689, "12:59": 779, "17:59": 1079}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gecmis", type=Path)
    ap.add_argument("olaylar", type=Path)
    ap.add_argument("gunluk", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--tahmin-kod", type=Path, default=Path("tahmin/kod"))
    a = ap.parse_args()
    sys.path.insert(0, str(a.tahmin_kod))
    from model import olay_kumesi  # noqa: E402
    d = olay_kumesi(pd.read_parquet(a.olaylar), "degdi")
    d = d[(d.y == 1) & (d.tarih >= "2026-07-16")].merge(ileri(pd.read_parquet(a.gunluk)), on=["sembol", "tarih"], how="left")
    d = d[d.o1.notna() & d.tut1.fillna(False).astype(bool) & ~d.at1.fillna(False).astype(bool)]
    d["adv_tl"] = np.expm1(d["hacim20"])
    out = []
    for s, g in d.groupby("sembol"):
        yol = a.gecmis / f"{s}_Min.csv"
        if not yol.exists():
            continue
        m = oku_min(yol)
        gr = {t: x.sort_values("dk") for t, x in m.groupby("tarih")}
        for _, r in g.iterrows():
            x = gr.get(r.tarih1)
            if x is None:
                continue
            ilk = x[x.dk >= 600]
            if ilk.empty or ilk.dk.iloc[0] != 600:
                continue                      # açılışta işlem yok (10:00 çubuğu yok)
            p0 = float(ilk.o.iloc[0])
            row = {"sembol": s, "tarih": r.tarih, "R_acilis": (r.o1 / r.tavan_d - 1 - MALIYET) * 100, "adv_tl": r.adv_tl,
                   "acilis_10_hacim_tl": float(ilk.v.iloc[0] * ilk.vw.iloc[0])}
            for ad, dk in ANLAR.items():
                y = x[x.dk <= dk]
                row[f"R_{ad}"] = ((r.o1 / r.tavan_d) * (float(y.c.iloc[-1]) / p0) - 1 - MALIYET) * 100
            out.append(row)
    o = pd.DataFrame(out)
    o.to_csv(a.cikti, index=False)
    print(f"{len(o)} olay (Matriks 1 dk, 16 Tem → 4 Ara)")
    kol = ["R_acilis"] + [f"R_{k}" for k in ANLAR]
    print(o[kol].mean().round(3).to_string())
    o["likidite"] = pd.qcut(o.adv_tl, 3, labels=["düşük", "orta", "yüksek"])
    print(o.groupby("likidite", observed=True)[kol].mean().round(2).to_string())


if __name__ == "__main__":
    main()
