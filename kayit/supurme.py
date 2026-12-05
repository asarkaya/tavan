"""Süpürme analizi: tavana en erken ve doğru giriş noktası nerede? (emir GÖNDERMEZ)

Üç soru:
  1) Erken girişte satış duvarı eşiği sabit TL yerine hisseye göre ölçeklenirse ne olur?
     (duvar_mod: tl / hacim = 20 günlük ort. günlük hacmin binde kaçı / sure = son 30 sn alıcı akışıyla kaç sn'de süpürülür)
  2) Kilitte kuyruğa girince önümüzde ne kadar lot var ve bu, dolumu ve sonucu nasıl etkiliyor?
  3) İlk kilitten önceki 5 dk / 2 dk / 1 dk / 30 sn / 10 sn'de sinyaller, kilidi tutan ve bozulan hisselerde nasıl farklı?
Aşırı uyuma karşı: kural seçimi günler arası çapraz doğrulamayla (bir günü dışarıda bırak) yapılır.

Kullanım (strateji.hazirla çıktıları pickle olarak):
  python kayit/supurme.py --gun 2026-12-02=H1202.pkl --gun 2026-12-03=H1203.pkl ... \\
      --gunluk tahmin/data/gunluk.parquet --cikti sonuc/
"""
from __future__ import annotations

import argparse
import itertools
import pickle
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

import strateji as S

ONCE_SN = (300, 120, 60, 30, 10)


def kurallar() -> list[S.Kural]:
    b = S.Kural(giris="erken", zaman_sn=600)
    duvarlar = ([("tl", dict(duvar=d)) for d in (250e3, 1e6, 5e6, 1e12)]
                + [("hacim", dict(duvar_oran=o)) for o in (1, 3, 10, 30)]
                + [("sure", dict(supurme_sn=s)) for s in (15, 60, 240)])
    K = []
    for u, hz, (mod, prm), cikis in itertools.product((0.5, 1, 2, 3), (0.0, 0.3, 1.0), duvarlar,
                                                       ("yok", "bozulma,stop,zaman")):
        etiket = {"tl": lambda: f"tl{prm['duvar'] / 1e6:g}M" if prm["duvar"] < 1e12 else "tlsiz",
                  "hacim": lambda: f"hacim{prm['duvar_oran']:g}‰", "sure": lambda: f"sure{prm['supurme_sn']:g}sn"}[mod]()
        K.append(replace(b, ad=f"u{u} h{hz} {etiket}|{cikis}", u=u, h=hz, duvar_mod=mod, cikis=cikis, **prm))
    K.append(replace(S.Kural(), ad="kilit|yok", giris="kilit", cikis="yok"))
    return K


def gun_hacim(gunluk: pd.DataFrame, tarih: str) -> tuple[dict, dict]:
    g = gunluk[gunluk.tarih < pd.Timestamp(tarih)].sort_values("tarih")
    h20 = g.groupby("sembol").hacim_tl.apply(lambda x: x.tail(20).mean()).to_dict()
    bugun = gunluk[gunluk.tarih == pd.Timestamp(tarih)]
    return h20, dict(zip(bugun.sembol, bugun.e_open))


def _gun_calis(arg):
    tarih, pkl, h20, acilis = arg
    H = pickle.load(open(pkl, "rb"))
    satir = []
    for k in kurallar():
        for h in H:
            a = acilis.get(h.sembol)
            r = S.calistir(h, k, a if a and np.isfinite(a) else None, {"hacim20_tl": h20.get(h.sembol)})
            if r:
                r["tarih"] = tarih
                r["hacim20_tl"] = h20.get(h.sembol)
                satir.append(r)
    return pd.DataFrame(satir), _kilit_oncesi(H, tarih, h20, acilis)


def _ozellik(h: S.Hisse, t, h20):
    j = h.zaman.searchsorted(t, side="right") - 1
    if j < 0:
        return None
    son, once = S._son_fiyat(h, t), S._son_fiyat(h, t - np.timedelta64(30, "s"))
    duvar = sum(p * l for p, l in h.asks[j] if p <= h.tavan + S.EPS)
    sl = S._tick_aralik(h, t - np.timedelta64(30, "s"), t)
    alici = float((h.t_fiyat[sl] * h.t_adet[sl])[h.t_yon[sl] == 1].sum())
    return {"uz": (h.tavan - son) / h.tavan * 100, "hiz": (son - once) / h.tavan * 100, "duvar_tl": duvar,
            "duvar_binde": duvar / h20 * 1000 if h20 else np.nan,
            "supurme_sn": duvar / (alici / 30) if alici > 0 else np.inf, "kilitli": bool(h.kilit[j])}


def _kilit_oncesi(H, tarih, h20, acilis) -> pd.DataFrame:
    """İlk kilitten (yoksa tavana en yaklaşılan andan) önceki sinyal değerleri."""
    satir = []
    for h in H:
        if len(h.t_zaman) == 0:
            continue
        kl = np.flatnonzero(h.kilit)
        if len(kl):
            t0, tur = h.zaman[kl[0]], "kilitlendi"
        else:
            i = int(np.argmax(h.t_fiyat))
            if h.t_fiyat[i] < h.tavan * 0.99:
                continue  # tavana %1'den fazla yaklaşmadı
            t0, tur = h.t_zaman[i], "yaklaştı, kilitlenmedi"
        a = acilis.get(h.sembol)
        sonuc = ("tavanda kapandı" if h.kilit[-1] else "bozuldu") if tur == "kilitlendi" else tur
        for sn in ONCE_SN:
            f = _ozellik(h, t0 - np.timedelta64(sn, "s"), h20.get(h.sembol))
            if f is None or f["kilitli"]:
                continue
            satir.append({"tarih": tarih, "sembol": h.sembol, "sonuc": sonuc, "an": pd.Timestamp(t0).strftime("%H:%M:%S"),
                          "once_sn": sn, "ertesi_acilis_getiri": (a / h.tavan - 1) * 100 if a and np.isfinite(a) else np.nan,
                          **{x: f[x] for x in ("uz", "hiz", "duvar_tl", "duvar_binde", "supurme_sn")}})
    return pd.DataFrame(satir)


def capraz_dogrulama(o: pd.DataFrame, gunler: list, min_dolum: int = 5) -> pd.DataFrame:
    """Her gün için: kalan günlerde en iyi kuralı seç, dışarıdaki günde sonucunu yaz."""
    p = o.pivot_table(index="kural", columns="tarih", values="toplam_tl", aggfunc="sum").fillna(0)
    n = o.pivot_table(index="kural", columns="tarih", values="dolan", aggfunc="sum").fillna(0)
    satir = []
    for g in gunler:
        diger = [x for x in gunler if x != g]
        aday = p.index[n[diger].sum(axis=1) >= min_dolum]
        aday = [k for k in aday if k.endswith("bozulma,stop,zaman")]
        en_iyi = p.loc[aday, diger].sum(axis=1).idxmax()
        satir.append({"dışarıdaki gün": g, "seçilen kural": en_iyi, "seçimde (diğer günler) TL": p.loc[en_iyi, diger].sum(),
                      "dışarıdaki günde TL": p.loc[en_iyi, g], "dışarıdaki günde dolum": n.loc[en_iyi, g]})
    return pd.DataFrame(satir)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gun", action="append", required=True, help="TARIH=hisseler.pkl")
    ap.add_argument("--gunluk", type=Path, required=True)
    ap.add_argument("--cikti", type=Path, required=True)
    a = ap.parse_args()
    a.cikti.mkdir(parents=True, exist_ok=True)
    gunluk = pd.read_parquet(a.gunluk, columns=["sembol", "tarih", "hacim_tl", "e_open"])
    gunluk["tarih"] = pd.to_datetime(gunluk.tarih)
    isler = []
    for g in a.gun:
        tarih, pkl = g.split("=")
        h20, acilis = gun_hacim(gunluk, tarih)
        isler.append((tarih, pkl, h20, acilis))
    with ProcessPoolExecutor(len(isler)) as ex:
        sonuc = list(ex.map(_gun_calis, isler))
    isl = pd.concat([s[0] for s in sonuc], ignore_index=True)
    once = pd.concat([s[1] for s in sonuc], ignore_index=True)
    isl.to_csv(a.cikti / "supurme_islemler.csv", index=False)
    once.to_csv(a.cikti / "kilit_oncesi.csv", index=False)
    isl["dolan"] = isl.alinan_lot > 0
    o = isl.groupby(["kural", "tarih"]).agg(sinyal=("sembol", "size"), dolan=("dolan", "sum"),
                                            toplam_tl=("sonuc_tl", "sum"), girilen_tl=("giris_tl", "sum")).reset_index()
    o.to_csv(a.cikti / "supurme_ozet_gunluk.csv", index=False)
    gunler = sorted(isl.tarih.unique())
    capraz_dogrulama(o, gunler).to_csv(a.cikti / "capraz_dogrulama.csv", index=False)
    print("bitti", len(isl), len(once))


if __name__ == "__main__":
    main()
