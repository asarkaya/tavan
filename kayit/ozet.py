"""TavanKayit algosunun ürettiği günlük derinlik kaydını özetler.

Kullanım:  python kayit/ozet.py C:\\TavanData\\2026-12-02
Her sembol için tavana kilitlenme (satış tarafı boş, alış 1. kademe dolu) sürelerini,
tavandaki lot ve emir sayısının seyrini ve kilidin kaç kez bozulduğunu yazar.
"""
import sys
from pathlib import Path

import pandas as pd


def oku(klasor: Path) -> pd.DataFrame:
    d = pd.read_csv(klasor / "derinlik.csv", sep=";", parse_dates=["zaman"])
    for c in ("fiyat", "lot", "emir"):
        d[c] = pd.to_numeric(d[c].astype(str).str.replace(",", "."), errors="coerce")
    return d


def anlik_goruntuler(d: pd.DataFrame) -> pd.DataFrame:
    """Her (zaman, sembol) için en iyi alış/satış ve kilit durumunu çıkarır."""
    a1 = d[(d.taraf == "A") & (d.kademe == 1)].set_index(["zaman", "sembol"])[["fiyat", "lot", "emir"]]
    s1 = d[(d.taraf == "S") & (d.kademe == 1)].set_index(["zaman", "sembol"])[["fiyat", "lot"]]
    g = a1.join(s1, rsuffix="_satis", how="left").reset_index()
    g["kilit"] = g["fiyat_satis"].isna() | (g["lot_satis"].fillna(0) == 0)
    return g.sort_values(["sembol", "zaman"])


def ozetle(g: pd.DataFrame) -> pd.DataFrame:
    satirlar = []
    for sembol, x in g.groupby("sembol"):
        x = x.reset_index(drop=True)
        sure = x["zaman"].shift(-1) - x["zaman"]
        kilitli = x[x.kilit]
        if kilitli.empty:
            continue
        bozulma = int(((x.kilit.shift(1, fill_value=False)) & (~x.kilit)).sum())
        satirlar.append({
            "sembol": sembol,
            "tavan_fiyat": kilitli["fiyat"].max(),
            "ilk_kilit": kilitli["zaman"].min().time(),
            "kilitli_dk": round(sure[x.kilit].sum().total_seconds() / 60, 1),
            "bozulma": bozulma,
            "kapanista_kilitli": bool(x.kilit.iloc[-1]),
            "tavan_lot_maks": int(kilitli["lot"].max()),
            "tavan_lot_son": int(kilitli["lot"].iloc[-1]),
            "tavan_emir_son": int(kilitli["emir"].iloc[-1]) if pd.notna(kilitli["emir"].iloc[-1]) else None,
        })
    return pd.DataFrame(satirlar).sort_values("ilk_kilit") if satirlar else pd.DataFrame()


def main():
    klasor = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    d = oku(klasor)
    print(f"{len(d):,} derinlik satırı, {d.sembol.nunique()} sembol, {d.zaman.min()} - {d.zaman.max()}")
    o = ozetle(anlik_goruntuler(d))
    if o.empty:
        print("Tavana kilitlenen sembol yok.")
    else:
        print(o.to_string(index=False))
        o.to_csv(klasor / "tavan_ozet.csv", index=False)


if __name__ == "__main__":
    main()
