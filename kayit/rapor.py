"""Gün sonu raporu: TavanKayit kayıtlarından tavan kilitlerini çıkarır.

Kullanım:  python kayit/rapor.py C:\\TavanData\\2026-12-02 [--pc-tz Europe/Berlin]

Çıktılar (aynı klasöre):
  tavan_ozet.csv       her hisse için bir satır
  kilit_donemleri.csv  her kilit dönemi için bir satır (başlangıç, bitiş, lot ve emir seyri)
  rapor.md             okunabilir özet

Kilit: sürekli seansta (10:00-18:00, İstanbul) satış tarafı boş ve en iyi alış tavanda.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

import veri


def kilit_donemleri(g: pd.DataFrame, islem: pd.DataFrame) -> pd.DataFrame:
    satirlar = []
    for sembol, x in g.groupby("sembol"):
        x = x.reset_index(drop=True)
        # Ardışık kilitli görüntüleri tek döneme topla
        grup = (x["kilit"] != x["kilit"].shift()).cumsum()
        isl = islem[islem.sembol == sembol] if not islem.empty else islem
        for _, y in x[x.kilit].groupby(grup[x.kilit]):
            bas, son_kilitli = y["zaman"].iloc[0], y["zaman"].iloc[-1]
            sonraki = x[x["zaman"] > son_kilitli]
            bozuldu = not sonraki.empty
            bitis = sonraki["zaman"].iloc[0] if bozuldu else son_kilitli
            son5 = y[y["zaman"] >= son_kilitli - pd.Timedelta(minutes=5)]
            tavandaki = isl[(isl.zaman >= bas) & (isl.zaman <= bitis)] if not isl.empty else isl
            if not tavandaki.empty:
                tavandaki = tavandaki[(tavandaki.son_fiyat - y["alis_fiyat"].iloc[0]).abs() < 1e-9]
            satirlar.append({
                "sembol": sembol,
                "tavan": y["alis_fiyat"].iloc[0],
                "baslangic": bas.strftime("%H:%M:%S"),
                "bitis": bitis.strftime("%H:%M:%S"),
                "sure_dk": round((bitis - bas).total_seconds() / 60, 1),
                "bitis_sekli": "bozuldu" if bozuldu else "seans sonuna kadar",
                "lot_bas": int(y["alis_lot"].iloc[0]),
                "lot_maks": int(y["alis_lot"].max()),
                "lot_son": int(y["alis_lot"].iloc[-1]),
                "emir_bas": _int(y["alis_emir"].iloc[0]),
                "emir_son": _int(y["alis_emir"].iloc[-1]),
                # Bozulmadan önceki 5 dakikada tavandaki lot zirveye göre ne kadar eridi
                "son5dk_erime_yuzde": round(100 * (1 - son5["alis_lot"].iloc[-1] / son5["alis_lot"].max()), 1)
                if son5["alis_lot"].max() > 0 else None,
                "tavanda_islem_adet": int(tavandaki["adet_artis"].sum()) if not tavandaki.empty else 0,
            })
    return pd.DataFrame(satirlar)


def _int(v):
    return int(v) if pd.notna(v) else None


def hisse_ozeti(g: pd.DataFrame, donem: pd.DataFrame, islem: pd.DataFrame) -> pd.DataFrame:
    satirlar = []
    for sembol, x in donem.groupby("sembol", sort=False):
        gs = g[g.sembol == sembol]
        isl = islem[islem.sembol == sembol] if not islem.empty else islem
        satirlar.append({
            "sembol": sembol,
            "tavan": x["tavan"].iloc[0],
            "ilk_kilit": x["baslangic"].iloc[0],
            "kilit_sayisi": len(x),
            "bozulma": int((x["bitis_sekli"] == "bozuldu").sum()),
            "kilitli_dk": round(x["sure_dk"].sum(), 1),
            "kapanista_kilitli": bool(gs["kilit"].iloc[-1]) if not gs.empty else False,
            "tavan_lot_maks": int(x["lot_maks"].max()),
            "tavan_lot_son": int(x["lot_son"].iloc[-1]),
            "tavan_emir_son": x["emir_son"].iloc[-1],
            "gun_hacmi_adet": int(isl["toplam_adet"].max()) if not isl.empty and isl["toplam_adet"].notna().any() else None,
        })
    o = pd.DataFrame(satirlar)
    return o.sort_values("ilk_kilit").reset_index(drop=True) if not o.empty else o


def tablo(df: pd.DataFrame) -> str:
    """tabulate gerektirmeyen basit markdown tablo."""
    bas = "| " + " | ".join(map(str, df.columns)) + " |"
    ayr = "|" + "---|" * len(df.columns)
    govde = ["| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join([bas, ayr] + govde)


def markdown(klasor: Path, d: pd.DataFrame, ozet: pd.DataFrame, donem: pd.DataFrame) -> str:
    sat = [f"# Tavan raporu: {klasor.name}", ""]
    if d.empty:
        return "\n".join(sat + ["Derinlik kaydı yok."])
    sat.append(f"{d.attrs.get('satir', len(d)):,} derinlik satırı, {d.sembol.nunique()} hisse kayda alındı "
               f"({d.zaman.min():%H:%M} - {d.zaman.max():%H:%M}, İstanbul saati).")
    sat.append("")
    if ozet.empty:
        return "\n".join(sat + ["Sürekli seansta tavana kilitlenen hisse olmadı."])
    tutan = ozet[ozet.kapanista_kilitli]
    sat += [f"**{len(ozet)} hisse tavana kilitlendi, {len(tutan)} tanesi kapanışta hâlâ kilitliydi, "
            f"{int(ozet.bozulma.sum())} kez kilit bozuldu.**", "", "## Hisseler", "",
            tablo(ozet), "", "## Kilit dönemleri", "", tablo(donem), ""]
    return "\n".join(sat)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("klasor", type=Path)
    p.add_argument("--pc-tz", default=veri.PC_SAAT_DILIMI, help="Kayıt bilgisayarının saat dilimi")
    a = p.parse_args()

    d = veri.oku_derinlik(a.klasor, a.pc_tz)
    islem = veri.oku_islem(a.klasor, a.pc_tz)
    tavanlar = veri.tavan_fiyatlari(d, islem)
    g = veri.seans_ici(veri.anlik_goruntuler(d, tavanlar))
    donem = kilit_donemleri(g, islem) if not g.empty else pd.DataFrame()
    ozet = hisse_ozeti(g, donem, islem) if not donem.empty else pd.DataFrame()

    if not ozet.empty:
        ozet.to_csv(a.klasor / "tavan_ozet.csv", index=False)
        donem.to_csv(a.klasor / "kilit_donemleri.csv", index=False)
    md = markdown(a.klasor, d, ozet, donem)
    (a.klasor / "rapor.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
