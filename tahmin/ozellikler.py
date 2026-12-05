"""Tavana değme anında bilinen özellikler ve sonuç etiketleri (günlük veriden).

Karar anı: hisse gün içinde tavana İLK değdiği an. O anda bilinenler: önceki günlerin tamamı, bugünün açılış
fiyatı, endeksin açılışı, bugün tavanda açan hisse sayısı ve takvim. Bugünün hacmi, en düşüğü ve kapanışı
BİLİNMEZ, özellik olarak kullanılmaz (geleceği görme hatası).

Kullanım:  python tahmin/ozellikler.py data/gunluk.parquet data/endeks.parquet data/olaylar.parquet
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

MALIYET = 0.0015          # gidiş-dönüş komisyon + vergi + kayma (önceki backtest ile aynı)
BASLANGIC = "2021-02-01"  # bu tarihten önce limit %20 ya da baz fiyat farklı (veriden görülüyor)
HARIC = [("2023-02-01", "2023-02-28")]   # deprem kapanışı ve sonrası farklı kurallar
YAKLASMA = (0.01, 0.02, 0.03)            # erken giriş eşikleri: tavana %1/%2/%3 kala


def _seri(b: pd.Series, grup: pd.Series) -> pd.Series:
    """b True olduğu sürece artan ardışık sayaç (grup içinde)."""
    b = b.astype(bool)
    kes = (~b).groupby(grup).cumsum()
    return b.groupby([grup, kes]).cumsum()


def hazirla(df: pd.DataFrame, endeks: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["sembol", "tarih"]).reset_index(drop=True)
    g = df.groupby("sembol", sort=False)
    ok = df["tutarli"].fillna(False)
    for c in ("degdi", "tavan_kapanis", "taban_kapanis", "acilis_tavanda"):
        df[c] = df[c] & ok
    df["bozuldu"] = df["degdi"] & ~df["tavan_kapanis"]

    # ardışıklık bozulursa (hisse işlem görmediyse) seri sıfırlanır
    ardisik_grup = (~df["onceki_ardisik"].fillna(False)).groupby(df["sembol"]).cumsum()
    anahtar = df["sembol"] + "_" + ardisik_grup.astype(str)
    seri = _seri(df["tavan_kapanis"], anahtar)
    df["seri"] = seri.groupby(df["sembol"]).shift().fillna(0)
    df.loc[~df["onceki_ardisik"].fillna(False), "seri"] = 0
    taban_seri = _seri(df["taban_kapanis"], anahtar)
    df["taban_seri"] = taban_seri.groupby(df["sembol"]).shift().fillna(0)

    def gecmis(c, n):   # önceki n günde toplam (bugün hariç)
        return g[c].transform(lambda s: s.shift().rolling(n, min_periods=1).sum())

    for n in (5, 20):
        df[f"tk{n}"] = gecmis("tavan_kapanis", n)
        df[f"boz{n}"] = gecmis("bozuldu", n)
        df[f"tb{n}"] = gecmis("taban_kapanis", n)
    df["dun_bozuldu"] = g["bozuldu"].shift().astype(float).fillna(0)
    df["dun_degdi"] = g["degdi"].shift().astype(float).fillna(0)

    lc = np.log(df["close"])  # bölünmeye göre düzeltilmiş kapanış
    df["lr"] = lc - g["close"].shift().pipe(np.log)
    gc = df.groupby("sembol", sort=False)
    onceki = gc["close"].shift()
    for n in (1, 5, 20, 60):
        df[f"r{n}"] = np.log(onceki / gc["close"].shift(n + 1))
    df["vol20"] = gc["lr"].transform(lambda s: s.shift().rolling(20, min_periods=10).std())
    yuk20 = gc["high"].transform(lambda s: s.shift().rolling(20, min_periods=5).max())
    yuk250 = gc["high"].transform(lambda s: s.shift().rolling(250, min_periods=20).max())
    dus250 = gc["low"].transform(lambda s: s.shift().rolling(250, min_periods=20).min())
    df["yuk20"] = np.log(onceki / yuk20)
    df["yuk250"] = np.log(onceki / yuk250)
    df["dus250"] = np.log(onceki / dus250)
    df["hacim20"] = np.log1p(gc["hacim_tl"].transform(lambda s: s.shift().rolling(20, min_periods=5).mean()))
    ort_eski = gc["hacim_tl"].transform(lambda s: s.shift(2).rolling(20, min_periods=5).mean())
    df["hacim_dun_oran"] = np.log1p(gc["hacim_tl"].shift() / ort_eski)
    h5 = gc["hacim_tl"].transform(lambda s: s.shift().rolling(5, min_periods=3).mean())
    h60 = gc["hacim_tl"].transform(lambda s: s.shift(6).rolling(60, min_periods=20).mean())
    df["hacim5_oran"] = np.log1p(h5 / h60)
    # dünkü mum: kapanışın gün içi aralıktaki yeri, aralık genişliği, tavana ne kadar yaklaştığı
    oh, ol, ocl = gc["high"].shift(), gc["low"].shift(), gc["close"].shift()
    df["dun_konum"] = ((ocl - ol) / (oh - ol)).where(oh > ol, 1.0)
    df["dun_aralik"] = np.log(oh / ol)
    df["dun_tavan_mesafe"] = np.log(gc["tavan_d"].shift() / oh).clip(lower=0)
    df["fiyat"] = np.log(df["baz"])
    df["yas"] = gc.cumcount().clip(upper=500)
    df["bolunme5"] = gc["bolunme"].transform(lambda s: s.rolling(6, min_periods=1).max()).astype(int)
    df["temettu_gunu"] = (df["temettu"] > 0).astype(int)

    # hissenin geçmiş tavan karakteri (yalnız geçmiş dokunuşlar, genel ortalamaya büzülmüş)
    deg_once = gc["degdi"].transform(lambda s: s.astype(float).shift().fillna(0).cumsum()).astype(float)
    tut_once = gc["tavan_kapanis"].transform(lambda s: s.astype(float).shift().fillna(0).cumsum()).astype(float)
    df["gecmis_dokunus"] = deg_once
    k = 5.0
    df["gecmis_tutma"] = (tut_once + k * 0.68) / (deg_once + k)

    # bugünün açılışı (karar anında biliniyor)
    df["acilis"] = np.log(df["open_g"] / df["baz"])
    df["acilis_tavanda_i"] = df["acilis_tavanda"].astype(int)
    df["acilis_mesafe"] = np.log(df["tavan"] / df["open_g"])

    # piyasa geneli
    pg = df[ok].groupby("tarih").agg(n=("sembol", "size"), tk=("tavan_kapanis", "sum"), dg=("degdi", "sum"),
                                     tb=("taban_kapanis", "sum"), at=("acilis_tavanda", "sum"))
    pg["tk_oran"] = pg.tk / pg.n
    pg["boz_oran"] = np.where(pg.dg > 0, 1 - pg.tk / pg.dg.clip(lower=1), np.nan)
    pg["tb_oran"] = pg.tb / pg.n
    m = pd.DataFrame(index=pg.index)
    m["m_tavan_dun"] = pg["tk_oran"].shift()
    m["m_tavan5"] = pg["tk_oran"].shift().rolling(5, min_periods=1).mean()
    m["m_bozulma_dun"] = pg["boz_oran"].shift()
    m["m_bozulma5"] = pg["boz_oran"].shift().rolling(5, min_periods=1).mean()
    m["m_taban_dun"] = pg["tb_oran"].shift()
    m["m_acilis_tavan"] = pg["at"] / pg["n"]          # bugün tavanda açanlar (açılışta biliniyor)
    e = endeks.reindex(pg.index)
    for ad in ("XU100", "XUTUM"):
        if f"{ad}_close" in e:
            c, o = e[f"{ad}_close"], e[f"{ad}_open"]
            m[f"m_{ad.lower()}_acilis"] = np.log(o / c.shift())
            m[f"m_{ad.lower()}_r1"] = np.log(c.shift() / c.shift(2))
            m[f"m_{ad.lower()}_r5"] = np.log(c.shift() / c.shift(6))
            m[f"m_{ad.lower()}_r20"] = np.log(c.shift() / c.shift(21))
    gunler = pd.Series(pg.index, index=pg.index)
    m["k_gun"] = pg.index.dayofweek
    m["k_tatil_oncesi"] = ((gunler.shift(-1) - gunler).dt.days > 3).astype(int)   # tatil takvimi önceden bilinir
    m["k_ay"] = pg.index.month
    df = df.merge(m, left_on="tarih", right_index=True, how="left")

    # sonuçlar (en son pay cinsinden fiyatlarla)
    df["y"] = df["tavan_kapanis"].astype(int)
    df["R_acilis"] = df["e_open"] / df["tavan_d"] - 1 - MALIYET          # tavandan al, ertesi açılışta sat
    kapanis_d = df["close"]
    df["R_kapanis_bugun"] = kapanis_d / df["tavan_d"] - 1 - MALIYET
    # bozulursa aynı gün kapanışta çık, tutarsa ertesi açılışta sat
    df["R_cikis"] = np.where(df["y"] == 1, df["R_acilis"], df["R_kapanis_bugun"])
    df.loc[df["e_open"].isna() & (df["y"] == 1), "R_cikis"] = np.nan
    return df


OZELLIKLER = [
    "seri", "taban_seri", "tk5", "tk20", "boz5", "boz20", "tb5", "tb20", "dun_bozuldu", "dun_degdi",
    "r1", "r5", "r20", "r60", "dun_konum", "dun_aralik", "dun_tavan_mesafe", "vol20", "yuk20", "yuk250", "dus250", "hacim20", "hacim_dun_oran", "hacim5_oran",
    "fiyat", "yas", "bolunme5", "temettu_gunu", "gecmis_dokunus", "gecmis_tutma",
    "acilis", "acilis_tavanda_i", "acilis_mesafe",
    "m_tavan_dun", "m_tavan5", "m_bozulma_dun", "m_bozulma5", "m_taban_dun", "m_acilis_tavan",
    "m_xu100_acilis", "m_xu100_r1", "m_xu100_r5", "m_xu100_r20", "m_xutum_acilis",
    "k_gun", "k_tatil_oncesi", "k_ay",
]


def donem_filtresi(d: pd.DataFrame) -> pd.Series:
    f = d["tarih"] >= BASLANGIC
    for a, b in HARIC:
        f &= ~d["tarih"].between(a, b)
    return f


def main():
    df = pd.read_parquet(sys.argv[1])
    endeks = pd.read_parquet(sys.argv[2])
    df = hazirla(df, endeks)
    f = donem_filtresi(df) & df["tutarli"]
    # olay kümesi: tavana değen günler + erken giriş eşikleri için tavana yaklaşan günler
    yakin = df["high_g"] >= df["tavan"] * (1 - max(YAKLASMA))
    olay = df[f & yakin].copy()
    for u in YAKLASMA:
        seviye = olay["tavan"] * (1 - u)
        olay[f"yak{int(u*100)}"] = olay["high_g"] >= seviye
        giris_g = np.maximum(olay["open_g"], seviye)            # açılış seviyenin üstündeyse açılıştan
        olay[f"giris{int(u*100)}_d"] = giris_g / olay["carpan"]
    olay.to_parquet(sys.argv[3], index=False)
    d = olay[olay.degdi]
    print(f"olay satırı {len(olay):,}; tavana değen {len(d):,} ({d.tarih.min():%Y-%m-%d} - {d.tarih.max():%Y-%m-%d}), "
          f"tutma oranı {d.y.mean():.3f}, ort. R_acilis {d.R_acilis.mean()*100:.2f}%")


if __name__ == "__main__":
    main()
