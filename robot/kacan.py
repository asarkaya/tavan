"""Kaçan tavanlar: D günü tavanda kapanıp robotun girmediği hisseler ve nedenleri.

D günü tavanda kapanış, D+1 günün puanlar.csv'sindeki baz fiyatının D tavanına eşit (±%0,5) olmasıyla bulunur; bu yüzden
D'nin raporu D+1 akşamı (robotun D+1 çıktıları gelince) üretilir. D+1 açılış getirisi de aynı dosyadan gelir.
Nedenler: girdik / tavanda acti / acilis<=%2 / puan dusuk / aday: uyum kurali / aday: kuyruk dolmadi /
aday: sinir (gunluk, acik, DUR, zarar, veri kaybi, fren) / aday: sinyal olusmadi (erken kosulu yok, kuyruk puani yetmedi).
Bu tablo yalnız tutanları sayar; aynı gruplarda bozulup zarar ettirenler görünmez.

Kullanım:
  python robot/kacan.py --canli /mnt/project-files/robot/canli --gun 2026-12-10 [--birikim /mnt/project-files/robot/canli/kacan.csv]
Çıktı: stdout markdown; --birikim verilirse satırlar biriken CSV'ye eklenir (aynı gün yeniden yazılır).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def sonraki_gun(canli: Path, gun: str) -> str | None:
    gunler = sorted(p.name for p in canli.iterdir() if p.is_dir() and len(p.name) == 10 and p.name[4] == "-")
    sonra = [g for g in gunler if g > gun and (canli / g / "puanlar.csv").exists()]
    return sonra[0] if sonra else None


def neden(r, olay: list[str], girilen: set[str]) -> str:
    s = r.sembol
    if s in girilen:
        return "girdik"
    if r.tavanda_acti == 1:
        return "tavanda acti"
    if r.acilis_yuzde <= 2:
        return "acilis<=%2"
    if not (r.kuyruk_aday == 1 or r.erken_aday == 1):
        return "puan dusuk"
    satir = [x for x in olay if f" {s} " in f" {x} " or f" {s}(" in x]
    metin = " | ".join(satir)
    if "uyum kurali" in metin and "SANAL ALIS" not in metin:
        return "aday: uyum kurali"
    if "SANAL IPTAL" in metin or ("SANAL ALIS" in metin and "DOLUM" not in metin):
        return "aday: kuyruk dolmadi"
    for k in ("siniri doldu", "DUR dosyasi", "zarar siniri", "veri kaybi", "giris freni"):
        if k in metin:
            return "aday: sinir (" + k + ")"
    if r.erken_aday == 1 and r.kuyruk_aday != 1:
        return "aday: sinyal olusmadi (yalniz erken aday)"
    return "aday: sinyal olusmadi"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--canli", type=Path, default=Path("/mnt/project-files/robot/canli"))
    ap.add_argument("--gun", required=True)
    ap.add_argument("--birikim", type=Path)
    a = ap.parse_args()
    g1 = sonraki_gun(a.canli, a.gun)
    if g1 is None:
        print(f"{a.gun}: sonraki günün puanlar.csv'si yok, kaçanlar hesaplanamadı.")
        return
    p0 = pd.read_csv(a.canli / a.gun / "puanlar.csv", sep=";")
    p1 = pd.read_csv(a.canli / g1 / "puanlar.csv", sep=";")
    p0 = p0.drop_duplicates("sembol", keep="first")
    x = p0.merge(p1[["sembol", "baz", "acilis"]].drop_duplicates("sembol"), on="sembol", suffixes=("", "_d1"))
    t = x[(x.baz_d1 - x.tavan).abs() <= 0.005 * x.tavan].copy()
    olay_yol = a.canli / a.gun / "olaylar.txt"
    olay = olay_yol.read_text(encoding="utf-8", errors="replace").splitlines() if olay_yol.exists() else []
    girilen = set()
    se = a.canli / a.gun / "sanal_emirler.csv"
    if se.exists():
        e = pd.read_csv(se, sep=";")
        girilen = set(e[(e.tur.isin(["ALIS", "DOLUM"])) & (e.zaman.str[:10] == a.gun)].sembol)
        dolan = set(e[(e.tur == "DOLUM") | ((e.tur == "ALIS") & (e.lot > 0))].sembol)
        girilen = girilen & dolan
    t["neden"] = [neden(r, olay, girilen) for r in t.itertuples()]
    t["d1_acilis_yuzde"] = ((t.acilis_d1 / t.tavan - 1) * 100).round(2)
    t["gun"] = a.gun
    cols = ["gun", "sembol", "neden", "acilis_yuzde", "puan_degme", "puan_yak1", "d1_acilis_yuzde"]
    t = t[cols].sort_values(["neden", "sembol"])
    oz = t.groupby("neden").agg(adet=("sembol", "size"), d1_ort=("d1_acilis_yuzde", "mean")).round(2)
    print(f"## Kaçan tavanlar: {a.gun} (D+1 = {g1})\n")
    print(f"Tavanda kapanan {len(t)} hisse; girdiğimiz {int((t.neden == 'girdik').sum())}. Yalnız tutanlar sayılır.\n")
    print("| Neden | Adet | D+1 açılış ort. % |\n|---|---|---|")
    for k, r in oz.iterrows():
        print(f"| {k} | {int(r.adet)} | {r.d1_ort:+.2f} |")
    ad = t[t.neden.str.startswith("aday")]
    if len(ad):
        print("\nAday olup girilmeyenler: " + ", ".join(f"{r.sembol} ({r.neden[6:]}, D+1 {r.d1_acilis_yuzde:+.1f}%)" for r in ad.itertuples()))
    if a.birikim:
        if a.birikim.exists():
            b = pd.read_csv(a.birikim)
            b = b[b.gun != a.gun]
            t = pd.concat([b, t], ignore_index=True)
        t.to_csv(a.birikim, index=False)


if __name__ == "__main__":
    main()
