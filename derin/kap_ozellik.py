"""Tavan değme olaylarına KAP/haber özellikleri ekler (yalnız değme gününün sürekli seansından ÖNCE yayımlananlar).

Kullanım: python derin/kap_ozellik.py <kap.csv> <olaylar.parquet|csv> <çıktı.parquet> [--konu-listesi N]

Pencereler (D = değme günü): gece [D-1 18:10, D 10:00), 7g [D-7 00:00, D 10:00), 30g [D-30 00:00, D 10:00).
Bir KAP satırı `kod` ve `diger_kodlar` içindeki tüm sembollere atanır.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

PENCERE = {"gece": (pd.Timedelta(hours=-5, minutes=-50), pd.Timedelta(hours=10)),
           "7g": (pd.Timedelta(days=-7), pd.Timedelta(hours=10)),
           "30g": (pd.Timedelta(days=-30), pd.Timedelta(hours=10))}
OZEL = {"bistech": "BISTECH Pay Piyasası Alım Satım Sistemi Duyurusu",
        "devre": "Devre Kesici Uygulaması",
        "sermaye": "Sermaye Artırımı"}
# En sık 40 konuya ek: sonuçlara bakmadan önce eklendi (GUNLUK.md, 2026-12-06), keşif listesinde ilk 40'a girmiyor
EK_KONU = ["Olağan Dışı Fiyat ve Miktar Hareketleri"]


def kap_oku(yol: Path) -> pd.DataFrame:
    k = pd.read_csv(yol, usecols=["zaman", "kap", "kod", "diger_kodlar", "konu"], dtype=str)
    k = k[k["kap"] == "True"]
    k["zaman"] = pd.to_datetime(k["zaman"])
    k["konu"] = k["konu"].fillna("").str.replace("Â", "", regex=False).str.strip()
    sem = (k["kod"].fillna("") + " " + k["diger_kodlar"].fillna("")).str.split()
    k = k.assign(sembol=sem).explode("sembol")
    k = k[k["sembol"].notna() & (k["sembol"] != "")]
    return k[["zaman", "sembol", "konu"]].drop_duplicates().sort_values("zaman").reset_index(drop=True)


def sayac(k: pd.DataFrame, olay: pd.DataFrame, maske: pd.Series, ad: str) -> pd.DataFrame:
    """Her olay ve pencere için maskeye uyan haber sayısı."""
    h = k[maske]
    out = {f"{ad}_{p}": np.zeros(len(olay), dtype=np.int32) for p in PENCERE}
    zaman_gr = {s: g["zaman"].to_numpy() for s, g in h.groupby("sembol")}
    for s, idx in olay.groupby("sembol").indices.items():
        z = zaman_gr.get(s)
        if z is None:
            continue
        d = olay["tarih"].to_numpy()[idx]
        for p, (a, b) in PENCERE.items():
            lo = np.searchsorted(z, d + a.to_timedelta64(), side="left")
            hi = np.searchsorted(z, d + b.to_timedelta64(), side="left")
            out[f"{ad}_{p}"][idx] = hi - lo
    return pd.DataFrame(out, index=olay.index)


def ekle(k: pd.DataFrame, olay: pd.DataFrame, konular: list[str]) -> pd.DataFrame:
    olay = olay.copy()
    olay["tarih"] = pd.to_datetime(olay["tarih"]).dt.normalize()
    parca = [sayac(k, olay, pd.Series(True, index=k.index), "kap_tum")]
    for ad, metin in OZEL.items():
        parca.append(sayac(k, olay, k["konu"].str.contains(metin, regex=False), ad))
    for i, konu in enumerate(konular):
        parca.append(sayac(k, olay, k["konu"] == konu, f"k{i:02d}"))
    return pd.concat([olay] + parca, axis=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kap", type=Path)
    ap.add_argument("olaylar", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--konu-listesi", type=int, default=40)
    ap.add_argument("--konu-donem", default="2021-02-01,2023-12-31", help="konu sıklığı yalnız bu dönemden")
    a = ap.parse_args()
    k = kap_oku(a.kap)
    o = pd.read_parquet(a.olaylar) if a.olaylar.suffix == ".parquet" else pd.read_csv(a.olaylar)
    b0, b1 = a.konu_donem.split(",")
    ozel_desen = "|".join(re.escape(v) for v in OZEL.values())
    gel = k[k["zaman"].between(b0, b1) & ~k["konu"].str.contains(ozel_desen)]
    konular = gel["konu"].value_counts().head(a.konu_listesi).index.tolist()
    konular += [x for x in EK_KONU if x not in konular]
    sonuc = ekle(k, o, konular)
    sonuc.to_parquet(a.cikti, index=False)
    pd.Series(konular, name="konu").rename_axis("no").to_csv(a.cikti.with_suffix(".konular.csv"))
    print(f"{len(k):,} KAP-sembol satırı, {len(o):,} olay, {len(konular)} konu → {a.cikti}")


if __name__ == "__main__":
    main()
