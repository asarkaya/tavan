"""Tek tek özelliklere göre tutma oranı ve getiri (gün içinde tavana değen, açılışı tavan olmayan olaylar).

Kullanım:  python tahmin/tek_degiskenli.py data/olaylar.parquet data/sonuc/tek_degiskenli.csv
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

GRUPLAR = {
    "Açılış boşluğu (baz fiyata göre)": ("acilis", [-0.2, -0.03, 0, 0.02, 0.04, 0.06, 0.08, 0.1],
                                         ["-%3'ten düşük", "-%3 ile 0", "0 ile +%2", "+%2 ile +%4", "+%4 ile +%6", "+%6 ile +%8", "+%8 ile +%10"]),
    "Kaçıncı tavan (dün itibarıyla seri)": ("seri", [-0.5, 0.5, 1.5, 2.5, 3.5, 100], ["ilk tavan", "2. tavan", "3. tavan", "4. tavan", "5. ve sonrası"]),
    "Dün tavana değip bozuldu mu": ("dun_bozuldu", [-0.5, 0.5, 1.5], ["hayır", "evet"]),
    "Hissenin son 20 gün oynaklığı": ("vol20", "q5", ["en düşük %20", "2.", "3.", "4.", "en yüksek %20"]),
    "Son 20 gün getirisi": ("r20", "q5", ["en düşük %20", "2.", "3.", "4.", "en yüksek %20"]),
    "Hissenin geçmiş tavanlarını tutma oranı": ("gecmis_tutma", "q5", ["en düşük %20", "2.", "3.", "4.", "en yüksek %20"]),
    "Ortalama günlük TL hacim (son 20 gün)": ("hacim20", "q5", ["en sığ %20", "2.", "3.", "4.", "en derin %20"]),
    "Dün piyasada tavanda kapananların oranı": ("m_tavan_dun", "q5", ["en sakin %20", "2.", "3.", "4.", "en hareketli %20"]),
    "Haftanın günü": ("k_gun", [-0.5, 0.5, 1.5, 2.5, 3.5, 4.5], ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma"]),
}


def main():
    o = pd.read_parquet(sys.argv[1])
    d = o[o.degdi & (o.acilis_tavanda_i == 0) & o.e_tutarli.fillna(False).astype(bool)].copy()
    d["R"] = d["R_acilis"]
    d = d[d.R.between(-0.3, 0.15)]
    satir = []
    for baslik, (c, kes, etiket) in GRUPLAR.items():
        if kes == "q5":
            grup = pd.qcut(d[c].rank(method="first"), 5, labels=etiket)
        else:
            grup = pd.cut(d[c], kes, labels=etiket)
        t = d.groupby(grup, observed=True).agg(olay=("y", "size"), tutma=("y", "mean"), R=("R", "mean"))
        for k, r in t.iterrows():
            satir.append({"ozellik": baslik, "grup": k, "olay": int(r.olay), "tutma_yuzde": round(r.tutma * 100, 1),
                          "ertesi_acilis_getiri_yuzde": round(r.R * 100, 2)})
    s = pd.DataFrame(satir)
    s.to_csv(sys.argv[2], index=False)
    print(f"{len(d):,} olay (gün içi tavana değme, Şubat 2021 - Aralık 2026), tutma %{d.y.mean()*100:.1f}, R %{d.R.mean()*100:.2f}")
    print(s.to_string())


if __name__ == "__main__":
    main()
