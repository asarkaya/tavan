"""Robot kural kitabının (KURALLAR.md) günlük/saatlik veriyle geçmiş performansı (betimleyici).

İki bacak: erken (tavana %1 kala, puan_yak1 ≥ 0,60) ve kuyruk (tavanda, puan_degme ≥ 0,75); ikisi de açılış > %2.
Aynı hisse-günde ikisi de uygunsa erken bacak (önce tetiklenir). Eski çıkış: tutan → D+1 açılış, bozulan → D kapanış.
Yeni çıkış: KURALLAR.md bölüm 3. Ani sıçrama filtresi ve erken bacağın hız/duvar koşulu günlük veride uygulanamaz.
Dönem: saatlik verinin olduğu 2024-12-09 → son gün.

Kullanım: python robot/gecmis.py <olaylar.parquet> <gunluk.parquet> <degdi tahminler> <yak1 tahminler> <çıktı klasörü>
          --tahmin-kod tahmin/kod --saatlik-ham data/ham/1h --derin-kod derin
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

LIKIDITE_TL = 30e6
MALIYET = 0.0015


def main():
    ap = argparse.ArgumentParser()
    for x in ("olaylar", "gunluk", "t_degdi", "t_yak1", "cikti"):
        ap.add_argument(x, type=Path)
    ap.add_argument("--tahmin-kod", type=Path, default=Path("tahmin/kod"))
    ap.add_argument("--derin-kod", type=Path, default=Path("derin"))
    ap.add_argument("--saatlik-ham", type=Path, required=True)
    ap.add_argument("--bas", default="2024-12-09")
    a = ap.parse_args()
    sys.path.insert(0, str(a.tahmin_kod))
    sys.path.insert(0, str(a.derin_kod))
    from cikis_d2 import ileri  # noqa: E402
    from istat import kume_ort  # noqa: E402
    from model import olay_kumesi  # noqa: E402
    from saatlik import oku  # noqa: E402

    a.cikti.mkdir(parents=True, exist_ok=True)
    o = pd.read_parquet(a.olaylar)
    o = o[o.tarih >= a.bas]
    k = olay_kumesi(o, "degdi").merge(pd.read_parquet(a.t_degdi)[["sembol", "tarih", "p_lgb"]], on=["sembol", "tarih"])
    e = olay_kumesi(o, "yak1").merge(pd.read_parquet(a.t_yak1)[["sembol", "tarih", "p_lgb"]], on=["sembol", "tarih"])
    acg = lambda d: d.open_g / d.baz - 1  # noqa: E731
    e = e[(e.p_lgb >= 0.60) & (acg(e) > 0.02)].assign(bacak="erken")
    k = k[(k.p_lgb >= 0.75) & (acg(k) > 0.02)].assign(bacak="kuyruk")
    k = k[~k.set_index(["sembol", "tarih"]).index.isin(e.set_index(["sembol", "tarih"]).index)]
    d = pd.concat([e, k], ignore_index=True)
    d = d.merge(ileri(pd.read_parquet(a.gunluk)), on=["sembol", "tarih"], how="left")
    d = d[d.o1.notna() & d.tut1.fillna(False).astype(bool)].copy()
    h = oku(a.saatlik_ham)
    b0 = h[h.bar == 0][["sembol", "tarih", "open", "close"]].rename(columns={"tarih": "tarih1", "open": "h_o0", "close": "h_c0"})
    d = d.merge(b0, on=["sembol", "tarih1"], how="left")
    bayrak = lambda s: s.fillna(False).astype(bool)  # noqa: E731
    v2_ok = bayrak(d.tk1) & d.o2.notna() & bayrak(d.tut2)
    # D+1 tavanda açıp kapanan ama D+2 verisi henüz olmayan (son günler) olaylar çıkarılır
    d = d[~((d.y == 1) & bayrak(d.at1) & bayrak(d.tk1) & ~v2_ok)].copy()
    tut, at1 = d.y == 1, bayrak(d.at1)
    v2_ok = bayrak(d.tk1) & d.o2.notna() & bayrak(d.tut2)
    # 10:00-10:30 satışı yalnız likit hissede; saatlik çubuk yoksa ya da tutarsızsa açılış fiyatı
    ok = (d.h_o0 > 0) & (d.h_c0 > 0) & (d.h_c0 / d.h_o0).between(0.85, 1.15)
    likit = np.expm1(d.hacim20) >= LIKIDITE_TL
    oran = np.where(ok & likit, d.h_c0 / d.h_o0, 1.0)
    g = d.giris_d
    eski = np.where(tut, d.o1 / g, d.close / g) - 1 - MALIYET
    v2 = np.where(v2_ok, d.o2 / g, d.c1 / g)
    yeni = np.where(tut, np.where(at1, v2, (d.o1 / g) * oran), d.close / g) - 1 - MALIYET
    d["R_eski"], d["R_yeni"] = eski * 100, yeni * 100
    yil = (d.tarih.max() - d.tarih.min()).days / 365.25
    satir = []
    for ad, x in (("robot (iki bacak)", d), ("erken", d[d.bacak == "erken"]), ("kuyruk", d[d.bacak == "kuyruk"])):
        r = kume_ort(x.R_yeni - x.R_eski, x.tarih)
        rh, rb, p = x.R_yeni[x.y == 1].mean(), x.R_yeni[x.y == 0].mean(), x.y.mean()
        satir.append({"bacak": ad, "islem": len(x), "yillik_islem": len(x) / yil,
                      "gunluk_ort": len(x) / x.tarih.nunique(), "gunluk_maks": int(x.groupby("tarih").size().max()),
                      "yillik_islem_8_sinirli": x.groupby("tarih").size().clip(upper=8).sum() / yil,
                      "tutma": p, "R_eski": x.R_eski.mean(), "R_yeni": x.R_yeni.mean(), "fark": r["ort"],
                      "fark_ga": (round(r["ga_alt"], 2), round(r["ga_ust"], 2)),
                      "basa_bas_dolum_tutanlarda": -(1 - p) * rb / (p * rh) if rh > 0 else np.nan})
    t = pd.DataFrame(satir)
    t.to_csv(a.cikti / "gecmis_performans.csv", index=False)
    d["yil"] = d.tarih.dt.year
    y = d.groupby(["yil", "bacak"]).agg(islem=("R_yeni", "size"), tutma=("y", "mean"), R_eski=("R_eski", "mean"),
                                        R_yeni=("R_yeni", "mean")).round(3)
    y.to_csv(a.cikti / "gecmis_yillik.csv")
    c = d.groupby(d.tarih.dt.to_period("Q")).agg(islem=("R_yeni", "size"), R_yeni=("R_yeni", "mean"))
    c.to_csv(a.cikti / "gecmis_ceyrek.csv")
    pd.set_option("display.width", 250)
    print(t.round(3).to_string())
    print(y.to_string())
    print(c.round(2).T.to_string())


if __name__ == "__main__":
    main()
