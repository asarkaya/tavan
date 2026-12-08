"""D2+D4 birleşik çıkış kuralının strateji getirisine etkisi (betimleyici; testler GUNLUK.md'de).

Eski: tutan → D+1 açılış; bozulan → D kapanış.  Yeni: tutan → D+1 tavanda açarsa V2, açmazsa D+1 10:30;
bozulan → D kapanış (değişmez). Dönem: saatlik verinin olduğu 2024-12-09 → 2026-12-04.
Kullanım: python derin/cikis_birlesik.py <olaylar.parquet> <gunluk.parquet> <tahminler.parquet> <çıktı.csv>
          --tahmin-kod tahmin/kod --saatlik-ham data/ham/1h
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from cikis_d2 import MALIYET, ileri  # noqa: E402
from istat import kume_ort  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("olaylar", type=Path)
    ap.add_argument("gunluk", type=Path)
    ap.add_argument("tahminler", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--tahmin-kod", type=Path, default=Path("tahmin/kod"))
    ap.add_argument("--saatlik-ham", type=Path, required=True)
    a = ap.parse_args()
    sys.path.insert(0, str(a.tahmin_kod))
    from model import olay_kumesi  # noqa: E402
    from saatlik import oku  # noqa: E402
    d = olay_kumesi(pd.read_parquet(a.olaylar), "degdi")
    d = d[d.tarih >= "2024-12-09"].merge(ileri(pd.read_parquet(a.gunluk)), on=["sembol", "tarih"], how="left")
    d = d.merge(pd.read_parquet(a.tahminler)[["sembol", "tarih", "p_lgb"]], on=["sembol", "tarih"], how="left")
    d = d[d.o1.notna() & d.tut1.fillna(False).astype(bool)].copy()
    h = oku(a.saatlik_ham)
    b0 = h[h.bar == 0][["sembol", "tarih", "open", "close"]].rename(columns={"tarih": "tarih1", "open": "h_o0", "close": "h_c0"})
    d = d.merge(b0, on=["sembol", "tarih1"], how="left")
    ok = (d.h_o0 > 0) & (d.h_c0 > 0) & (d.h_c0 / d.h_o0).between(0.85, 1.15)
    oran = np.where(ok, d.h_c0 / d.h_o0, 1.0)            # saatlik yoksa açılış (eski kural)
    tut = d.y == 1
    at1 = d.at1.fillna(False).astype(bool)
    v2_ok = d.tk1.fillna(False).astype(bool) & d.o2.notna() & d.tut2.fillna(False).astype(bool)
    eski = np.where(tut, d.o1 / d.tavan_d, d.close / d.tavan_d) - 1 - MALIYET
    v2 = np.where(v2_ok, d.o2 / d.tavan_d, d.c1 / d.tavan_d)
    yeni_tut = np.where(at1, v2, (d.o1 / d.tavan_d) * oran)
    yeni = np.where(tut, yeni_tut, d.close / d.tavan_d) - 1 - MALIYET
    d["R_eski"], d["R_yeni"] = eski * 100, yeni * 100
    d = d[~(tut & at1 & d.tk1.fillna(False).astype(bool) & ~v2_ok)]       # V2 için D+2 verisi eksik
    acg = d.open_g / d.baz - 1
    filtre = {"hepsi": pd.Series(True, index=d.index), "puan>=0.75": d.p_lgb >= 0.75,
              "puan>=0.75 & acilis>%2": (d.p_lgb >= 0.75) & (acg > 0.02), "acilis>%2": acg > 0.02}
    satir = []
    for ad, f in filtre.items():
        x = d[f.fillna(False)]
        r = kume_ort(x.R_yeni - x.R_eski, x.tarih)
        satir.append({"filtre": ad, "islem": len(x), "tutma": x.y.mean(), "R_eski": x.R_eski.mean(), "R_yeni": x.R_yeni.mean(),
                      "fark": r["ort"], "ga_alt": r["ga_alt"], "ga_ust": r["ga_ust"],
                      "yillik_islem": len(x) / ((d.tarih.max() - d.tarih.min()).days / 365.25)})
    t = pd.DataFrame(satir)
    t.to_csv(a.cikti, index=False)
    pd.set_option("display.width", 250)
    print(t.round(3).to_string())


if __name__ == "__main__":
    main()
