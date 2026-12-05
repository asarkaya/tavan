"""Tavan kuyruğu simülatörü (kağıt üstünde işlem, emir göndermez).

Soru: "Bu hisse tavana kilitlendiğinde tavandan alış emri girseydik kuyrukta kaçıncı olurduk,
emrimiz gerçekleşir miydi, ertesi gün açılışta satsaydık ne kazanırdık?"

Kullanım:
  python kayit/simulator.py C:\\TavanData\\2026-12-02 --ertesi C:\\TavanData\\2026-12-03 \\
      --tutar 50000 --min-kilit-sn 60 --min-tavan-tl 5000000 --iptal-modeli orantili

Kuyruk modeli (fiyat-zaman önceliği):
  * Giriş anında tavandaki tüm alış lotu önümüzdedir; sonradan gelen emirler arkamıza girer.
  * Tavan fiyatından gerçekleşen her işlem önce önümüzdeki lotu, sonra bizim emrimizi tüketir.
  * Tavandaki lot, işlem adedinden fazla azaldıysa fark iptal kabul edilir:
      orantili  -> iptaller kuyruğa eşit dağılır, önümüzdeki lot da o oranda azalır
      arkadan   -> iptaller hep arkamızdan gelir (kötümser: sıramız iptallerle ilerlemez)
  * Tavanda emrimiz dururken fiyat tavanın altına inemez; en iyi alış tavanın altına düştüyse ve
    emrimizi iptal etmediysek kalan emrimiz tavandan gerçekleşmiş sayılır (kilit bozulurken dolum).
  * --bozulunca-iptal: kilit bozulduğu ilk görüntüde (satış tarafı açıldığında), o aralıktaki
    işlemler uygulandıktan sonra kalan emir iptal edilir.
Çıkış: ertesi gün 10:00 ve sonrasındaki ilk işlem fiyatı (açılış). Ertesi gün kaydı yoksa günün son
fiyatıyla değerlenir ve öyle işaretlenir.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

import veri

KAPANIS_SEANSI_SONU = "18:10"


def giris_ani(x: pd.DataFrame, min_kilit_sn: float, min_tavan_tl: float, son_giris: str):
    """İlk uygun giriş görüntüsünün indeksi: en az min_kilit_sn kesintisiz kilit ve
    tavandaki alış lotunun TL karşılığı en az min_tavan_tl."""
    kilit_bas = None
    for idx, r in x.iterrows():
        if r.zaman.strftime("%H:%M") >= son_giris:
            return None
        if not r.kilit:
            kilit_bas = None
            continue
        if kilit_bas is None:
            kilit_bas = r.zaman
        if (r.zaman - kilit_bas).total_seconds() >= min_kilit_sn and r.alis_lot * r.alis_fiyat >= min_tavan_tl:
            return idx
    return None


def sembol_simule(x: pd.DataFrame, isl: pd.DataFrame, tavan: float, a) -> dict | None:
    x = x.reset_index(drop=True)
    gi = giris_ani(x, a.min_kilit_sn, a.min_tavan_tl, a.son_giris)
    if gi is None:
        return None
    t0 = x.loc[gi, "zaman"]
    lot = int(a.tutar // tavan)
    if lot <= 0:
        return None
    onumuzde = float(x.loc[gi, "alis_lot"])
    onumuzde_bas = onumuzde
    dolan, dolum_zamani, iptal, iptal_zamani = 0.0, None, False, None

    tavandan = isl[(isl.zaman > t0) & ((isl.son_fiyat - tavan).abs() < 1e-9)] if not isl.empty else isl

    # Tavandan işlem adetlerinin kümülatif toplamı: aralık toplamı searchsorted ile O(log n)
    zamanlar = tavandan["zaman"].to_numpy() if not tavandan.empty else None
    kum = tavandan["adet_artis"].fillna(0).cumsum().to_numpy() if not tavandan.empty else None

    def aralik_adet(bas, son):
        if zamanlar is None:
            return 0.0
        i0 = zamanlar.searchsorted(bas.to_datetime64(), side="right")
        i1 = zamanlar.searchsorted(son.to_datetime64(), side="right")
        if i1 <= i0:
            return 0.0
        return float(kum[i1 - 1] - (kum[i0 - 1] if i0 > 0 else 0.0))

    def isleri_uygula(bas, son):
        nonlocal onumuzde, dolan, dolum_zamani
        adet = aralik_adet(bas, son)
        if adet <= 0:
            return 0.0
        tuk = min(onumuzde, adet)
        onumuzde -= tuk
        kalan = adet - tuk
        if kalan > 0 and dolan < lot:
            dolan = min(lot, dolan + kalan)
            if dolum_zamani is None:
                dolum_zamani = son
        return adet

    onceki = x.loc[gi]
    for j in range(gi + 1, len(x)):
        r = x.loc[j]
        adet = isleri_uygula(onceki.zaman, r.zaman)
        if dolan >= lot:
            break
        alis_tavanda = abs(r.alis_fiyat - tavan) < 1e-9
        if alis_tavanda and abs(onceki.alis_fiyat - tavan) < 1e-9:
            iptal_lot = onceki.alis_lot - r.alis_lot - adet
            if iptal_lot > 0 and a.iptal_modeli == "orantili" and onceki.alis_lot > 0:
                onumuzde = max(0.0, onumuzde - iptal_lot * min(1.0, onumuzde / onceki.alis_lot))
        if not r.kilit and a.bozulunca_iptal:
            iptal, iptal_zamani = True, r.zaman
            break
        if not alis_tavanda:
            # Tavandaki alışlar bitti: emrimiz duruyorsa kalanı tavandan doldu.
            dolan, dolum_zamani = lot, dolum_zamani or r.zaman
            break
        onceki = r
    else:
        # Sürekli seans bitti: kapanış seansındaki tavan işlemleri de kuyruğu tüketir.
        if not tavandan.empty:
            isleri_uygula(onceki.zaman, tavandan.zaman.max())

    kapanis_kilitli = bool(x["kilit"].iloc[-1])
    return {
        "sembol": x.loc[gi, "sembol"],
        "giris": t0.strftime("%H:%M:%S"),
        "tavan": tavan,
        "emir_lot": lot,
        "onumuzde_lot": int(onumuzde_bas),
        "onumuzde_tl": round(onumuzde_bas * tavan),
        "dolan_lot": int(dolan),
        "dolum_orani": round(dolan / lot, 2),
        "dolum_zamani": dolum_zamani.strftime("%H:%M:%S") if dolum_zamani is not None else "",
        "iptal_zamani": iptal_zamani.strftime("%H:%M:%S") if iptal else "",
        "kapanista_kilitli": kapanis_kilitli,
    }


def cikis_fiyati(sembol: str, ertesi: pd.DataFrame | None, bugun: pd.DataFrame, acilislar: dict | None = None):
    if acilislar and sembol in acilislar:
        return float(acilislar[sembol]), "ertesi gün resmi açılış"
    if ertesi is not None and not ertesi.empty:
        # Kayıt yalnızca tavana yaklaşan hisseleri tutar; ilk kayıt 10:00-10:05 arasında değilse
        # açılış fiyatı değildir (hisse gün içinde sonradan kayda alınmıştır).
        hhmm = ertesi.zaman.dt.strftime("%H:%M")
        e = ertesi[(ertesi.sembol == sembol) & (hhmm >= "10:00")]
        e = e[e.son_fiyat > 0]
        if not e.empty and e.zaman.iloc[0].strftime("%H:%M") <= "10:05":
            return float(e.son_fiyat.iloc[0]), "ertesi gün açılış (kayıttan)"
    b = bugun[(bugun.sembol == sembol) & (bugun.son_fiyat > 0)] if not bugun.empty else bugun
    if not b.empty:
        return float(b.son_fiyat.iloc[-1]), "bugün kapanış (ertesi gün verisi yok)"
    return None, "fiyat yok"


def simule(a) -> pd.DataFrame:
    d = veri.oku_derinlik(a.klasor, a.pc_tz)
    isl = veri.oku_islem(a.klasor, a.pc_tz)
    ertesi = veri.oku_islem(a.ertesi, a.pc_tz) if a.ertesi else None
    tavanlar = veri.tavan_fiyatlari(d, isl)
    acilislar = None
    if a.acilis:
        ac = pd.read_csv(a.acilis)
        acilislar = dict(zip(ac["sembol"], ac["acilis"]))
    g = veri.seans_ici(veri.anlik_goruntuler(d, tavanlar))
    isl_k = isl[isl.zaman.dt.strftime("%H:%M") < KAPANIS_SEANSI_SONU] if not isl.empty else isl

    satirlar = []
    for sembol, x in g.groupby("sembol"):
        if sembol not in tavanlar:
            continue
        s = sembol_simule(x, isl_k[isl_k.sembol == sembol] if not isl_k.empty else isl_k, tavanlar[sembol], a)
        if s is None:
            continue
        fiyat, kaynak = cikis_fiyati(sembol, ertesi, isl, acilislar)
        s["cikis_fiyat"], s["cikis_kaynagi"] = fiyat, kaynak
        if fiyat and s["dolan_lot"] > 0:
            brut = (fiyat / s["tavan"] - 1) * 100
            s["getiri_yuzde"] = round(brut - 2 * a.komisyon * 100, 2)
            s["kar_tl"] = round(s["dolan_lot"] * (fiyat - s["tavan"]) - a.komisyon * s["dolan_lot"] * (fiyat + s["tavan"]), 2)
        else:
            s["getiri_yuzde"], s["kar_tl"] = None, 0.0
        satirlar.append(s)
    return pd.DataFrame(satirlar)


def main():
    p = argparse.ArgumentParser(description="Tavan kuyruğu kağıt üstü simülasyonu")
    p.add_argument("klasor", type=Path, help="Simüle edilecek gün klasörü")
    p.add_argument("--ertesi", type=Path, help="Ertesi gün klasörü (açılıştan satış için)")
    p.add_argument("--acilis", type=Path, help="Ertesi gün resmi açılış fiyatları (sembol,acilis CSV)")
    p.add_argument("--tutar", type=float, default=50_000, help="Hisse başına emir tutarı, TL")
    p.add_argument("--min-kilit-sn", type=float, default=0, help="Girişten önce kesintisiz kilit süresi")
    p.add_argument("--min-tavan-tl", type=float, default=0, help="Tavandaki alış lotunun en az TL karşılığı")
    p.add_argument("--son-giris", default="17:30", help="Bu saatten sonra yeni giriş yok (İstanbul)")
    p.add_argument("--iptal-modeli", choices=["orantili", "arkadan"], default="orantili")
    p.add_argument("--bozulunca-iptal", action="store_true", help="Kilit bozulunca kalan emri iptal et")
    p.add_argument("--komisyon", type=float, default=0.0005, help="Tek yön komisyon oranı (0.0005 = binde 0,5)")
    p.add_argument("--pc-tz", default=veri.PC_SAAT_DILIMI)
    a = p.parse_args()

    s = simule(a)
    if s.empty:
        print("Giriş koşulunu sağlayan hisse yok.")
        return
    pd.set_option("display.width", 200)
    print(s.to_string(index=False))
    print()
    print(kapanis_ozeti(s, a.komisyon))
    s.to_csv(a.klasor / "simulasyon.csv", index=False)


def kapanis_ozeti(s: pd.DataFrame, komisyon: float) -> str:
    """Toplam yatırılan para ve gün sonunda elde olan değer (dolan emirler üzerinden)."""
    d = s[(s.dolan_lot > 0) & s.cikis_fiyat.notna()]
    girilen = float((d.dolan_lot * d.tavan).sum())
    alis_kom = girilen * komisyon
    deger = float((d.dolan_lot * d.cikis_fiyat).sum())
    satis_kom = deger * komisyon
    elde = deger - satis_kom
    net = elde - girilen - alis_kom
    oran = 100 * net / girilen if girilen else 0.0
    kaynak = ", ".join(sorted(d.cikis_kaynagi.unique())) if not d.empty else "-"
    return "\n".join([
        "## Kapanış özeti",
        f"- Giriş denemesi: {len(s)} hisse, emri dolan: {len(d)} hisse",
        f"- Toplam girilen para: {girilen:,.0f} TL (+ alış komisyonu {alis_kom:,.0f} TL)",
        f"- Gün sonu elde olan: {elde:,.0f} TL (satış komisyonu düşülmüş; değerleme: {kaynak})",
        f"- Net kâr/zarar: {net:+,.0f} TL ({oran:+.2f}%)",
    ])


if __name__ == "__main__":
    main()
