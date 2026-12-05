"""Matriks 1 dakikalık mum geçmişinden (TavanGecmis çıktısı) gün içi tavan olaylarını çıkarır.

Kullanım:  python kayit/gecmis_olaylar.py <gecmis klasörü> <çıktı.csv>

Her (hisse, gün) için bir satır; yalnızca gün içinde tavana değen günler yazılır.
- baz: önceki işlem gününün kapanışı (son mum = kapanış seansı). Temettü günleri düzeltilmez;
  tutarsız günler (en yüksek > tavan) atılır.
- tavan: baz x 1,10, BIST fiyat adımına aşağı yuvarlanır (tahmin/kod/gunluk.py ile aynı kural).
- Tam gün piyasa düzeyinde belirlenir (o gün herhangi bir hissede 18:00+ mum varsa); kapanış =
  son mumun kapanışı (kapanış seansında işlem görmeyen kilitli hisseler dahil).
- Sürekli seans 10:00-18:00 (mum saati İstanbul). 10:00 mumu açılış seansını, 18:00 sonrası mum
  kapanış seansını içerir.
- "Kilitli dakika": mumun en düşüğü tavanda (o dakikada tavan altında işlem yok).
  İşlem olmayan dakikalar mum üretmez; iki kilitli mum arasındaki boşluk kilitli sayılır.
- "Bozulma": ilk değmeden sonra tavanın altında işlem görülen mum.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

_SINIR = np.array([20, 50, 100, 250, 500, 1000, 2500], dtype=float)
_ADIM = np.array([0.01, 0.02, 0.05, 0.10, 0.25, 0.50, 1.00, 2.50])


def adim(p):
    return _ADIM[np.searchsorted(_SINIR, np.asarray(p, dtype=float), side="right")]


def tavan_fiyati(baz):
    ham = np.asarray(baz, dtype=float) * 1.10
    t = adim(ham)
    return np.round(np.floor(ham / t + 1e-4) * t, 4)


def oku(yol: Path) -> pd.DataFrame:
    d = pd.read_csv(yol, sep=";")
    d["zaman"] = pd.to_datetime(d["zaman"])
    d["gun"] = d["zaman"].dt.normalize()
    d["dk"] = d["zaman"].dt.hour * 60 + d["zaman"].dt.minute
    return d.sort_values("zaman").reset_index(drop=True)


def tam_gunler(dosyalar) -> set:
    """Piyasa düzeyinde tam günler: herhangi bir hissede 18:00 sonrası mum olan günler.
    Kapanışa kadar kilitli kalıp kapanış seansında işlem görmeyen hisse günleri böylece atılmaz."""
    gunler = set()
    for f in dosyalar:
        z = pd.to_datetime(pd.read_csv(f, sep=";", usecols=["zaman"])["zaman"])
        gunler.update(z[z.dt.hour >= 18].dt.normalize().unique())
    return gunler


def hisse_olaylari(sembol: str, d: pd.DataFrame, tam: set | None = None) -> list[dict]:
    gunler = d.groupby("gun", sort=True)
    ozet = gunler.agg(acilis=("acilis", "first"), yuksek=("yuksek", "max"), dusuk=("dusuk", "min"),
                      kapanis=("kapanis", "last"), hacim=("hacim", "sum"), son_dk=("dk", "max"))
    ozet["baz"] = ozet["kapanis"].shift(1)
    ozet["e_acilis"] = ozet["acilis"].shift(-1)
    ozet["e_kapanis"] = ozet["kapanis"].shift(-1)
    ozet["e_yuksek"] = ozet["yuksek"].shift(-1)
    ozet["hacim_ort20"] = ozet["hacim"].shift(1).rolling(20, min_periods=5).mean()
    ozet = ozet.iloc[1:]
    ozet = ozet[ozet["baz"] > 0]
    if tam is None:
        ozet = ozet[ozet["son_dk"] >= 18 * 60]
    else:
        ozet = ozet[ozet.index.isin(list(tam))]       # piyasa düzeyinde tam gün
    tv = tavan_fiyati(ozet["baz"].values)
    yari = 0.5 * adim(tv)
    ozet = ozet.assign(tavan=tv, yari=yari)
    ozet = ozet[ozet["tavan"] > 0]
    ozet = ozet[(ozet["yuksek"] <= ozet["tavan"] + ozet["yari"] + 1e-9)
                & (ozet["yuksek"] >= ozet["tavan"] - ozet["yari"])]
    satirlar = []
    for gun, o in ozet.iterrows():
        x = d[d["gun"] == gun]
        t, y = o["tavan"], o["yari"]
        tavanda = x["yuksek"].values >= t - y           # mum içinde tavana değdi
        kilitli = x["dusuk"].values >= t - y            # mum tamamen tavanda
        dk = x["dk"].values
        surekli = (dk >= 600) & (dk < 1080)
        acilis_tavanda = bool(x["acilis"].iloc[0] >= t - y)
        idx = np.flatnonzero(tavanda & surekli)
        if len(idx) == 0 and not acilis_tavanda:
            continue                                     # yalnızca kapanış seansında değdi
        i0 = int(idx[0]) if len(idx) else 0
        ilk_dk = int(dk[i0])
        # ilk değmeden sonraki sürekli seans mumları
        sonra = np.arange(i0, len(x))
        sonra = sonra[surekli[sonra]]
        bozuk = sonra[(~kilitli[sonra]) & (sonra > i0)]   # değme mumunun kendisi bozulma sayılmaz
        # ilk kilit süresi: ilk değmeden ilk bozulmaya (ya da 18:00'e) kadar
        ilk_boz_dk = int(dk[bozuk[0]]) if len(bozuk) else 1080
        # tavanın altına düşüş sayısı: kilitli -> kilitsiz geçişleri
        k = kilitli[sonra]
        bozulma_sayisi = int(((~k[1:]) & k[:-1]).sum()) if len(k) > 1 else 0
        # kapanışa kadar kesintisiz kilit: sondan geriye
        son_kilit_bas = None
        for j in sonra[::-1]:
            if kilitli[j]:
                son_kilit_bas = int(dk[j])
            else:
                break
        kapanis_tavanda = bool(o["kapanis"] >= t - y)
        kilitli_dk = 0
        prev = None
        for j in sonra:
            if kilitli[j]:
                kilitli_dk += (int(dk[j]) - prev) if prev is not None else 1
                prev = int(dk[j])
            else:
                prev = None
        # değme öncesi davranış
        once = x[(x["dk"] < ilk_dk) & (x["dk"] >= ilk_dk - 30)]
        once15 = x[x["dk"] <= ilk_dk - 15]
        fiyat15 = float(once15["kapanis"].iloc[-1]) if len(once15) else float(o["acilis"])
        tavan_hacim = float(x.loc[x["kapanis"] >= t - y, "hacim"].sum())
        hacim_once30 = float(once["hacim"].sum())
        satirlar.append({
            "sembol": sembol, "tarih": gun.date().isoformat(), "baz": o["baz"], "tavan": t,
            "acilis": o["acilis"], "acilis_getiri": round(100 * (o["acilis"] / o["baz"] - 1), 2),
            "acilis_tavanda": acilis_tavanda,
            "ilk_deg": f"{ilk_dk // 60:02d}:{ilk_dk % 60:02d}", "ilk_deg_dk": ilk_dk,
            "ilk_kilit_sure_dk": ilk_boz_dk - ilk_dk,
            "bozulma_sayisi": bozulma_sayisi,
            "kilitli_dk": kilitli_dk,
            "son_kilit_bas": (f"{son_kilit_bas // 60:02d}:{son_kilit_bas % 60:02d}" if son_kilit_bas else ""),
            "kapanis": o["kapanis"], "kapanis_tavanda": kapanis_tavanda,
            "dusuk_sonra": float(x["dusuk"].values[i0:].min()),
            "dusuk_sonra_yuzde": round(100 * (x["dusuk"].values[i0:].min() / t - 1), 2),
            "once15_yuzde": round(100 * (fiyat15 / o["baz"] - 1), 2),
            "hacim_once30": hacim_once30, "hacim_gun": o["hacim"], "hacim_ort20": o["hacim_ort20"],
            "hacim_kat": round(o["hacim"] / o["hacim_ort20"], 2) if o["hacim_ort20"] and o["hacim_ort20"] > 0 else None,
            "tavan_hacim_tl": round(tavan_hacim * t),
            "e_acilis": o["e_acilis"], "e_kapanis": o["e_kapanis"],
            "e_acilis_getiri": round(100 * (o["e_acilis"] / t - 1), 2) if pd.notna(o["e_acilis"]) else None,
            "e_kapanis_getiri": round(100 * (o["e_kapanis"] / t - 1), 2) if pd.notna(o["e_kapanis"]) else None,
            "e_yuksek_getiri": round(100 * (o["e_yuksek"] / t - 1), 2) if pd.notna(o["e_yuksek"]) else None,
        })
    return satirlar


def main():
    klasor, cikti = Path(sys.argv[1]), Path(sys.argv[2])
    tum = []
    dosyalar = sorted(klasor.glob("*_Min.csv"))
    tam = tam_gunler(dosyalar)
    for i, f in enumerate(dosyalar):
        s = f.name.rsplit("_", 1)[0]
        try:
            tum += hisse_olaylari(s, oku(f), tam)
        except Exception as e:
            print("hata", s, e, file=sys.stderr)
    df = pd.DataFrame(tum).sort_values(["tarih", "ilk_deg_dk"])
    df.to_csv(cikti, index=False)
    print(f"{len(dosyalar)} hisse, {len(df)} tavan olayı -> {cikti}")


if __name__ == "__main__":
    main()
