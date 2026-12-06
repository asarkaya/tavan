"""Saatlik veriyle (Yahoo, son ~2 yıl) tavana ilk değme saati ve o ana kadar bilinen gün içi özellikler.

Yahoo saatlik çubukları: 09:30 (açılış seansı + 10:00-10:30), 10:30, ..., 17:30 (17:30-18:00 + kapanış seansı).
Çubuk 0 = 10:30'a kadar, çubuk 8 = 17:30 sonrası. Fiyatlar günlük veriyle aynı ölçeğe günün AÇILIŞ oranıyla
getirilir (bölünme düzeltmesi saatlik veride farklı olabiliyor). Kapanış oranı kullanılmaz: saatlik son kapanış
kapanış seansı fiyatından farklı olabiliyor ve bu, bozulan tavanları seçerek düşürüyordu.

Kullanım:  python tahmin/saatlik.py data/ham/1h data/olaylar.parquet data/saatlik_olaylar.parquet
           python tahmin/saatlik.py data/ham/1h data/olaylar.parquet data/saatlik_olaylar.parquet data/sonuc/saatlik  (tablolar)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TZ = "Europe/Istanbul"
BAR = {"09:30": 0, "10:30": 1, "11:30": 2, "12:30": 3, "13:30": 4, "14:30": 5, "15:30": 6, "16:30": 7,
       "17:30": 8, "18:00": 8}
BAR_ETIKET = ["10:00-10:30", "10:30-11:30", "11:30-12:30", "12:30-13:30", "13:30-14:30", "14:30-15:30",
              "15:30-16:30", "16:30-17:30", "17:30-kapanış"]


def oku(klasor: Path) -> pd.DataFrame:
    parcalar = []
    for yol in sorted(Path(klasor).glob("*.json")):
        j = json.loads(yol.read_text())
        if not j or not j.get("timestamp"):
            continue
        ts = pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert(TZ).tz_localize(None)
        q = j["indicators"]["quote"][0]
        h = pd.DataFrame({"zaman": ts, "open": q.get("open"), "high": q.get("high"), "low": q.get("low"),
                          "close": q.get("close"), "volume": q.get("volume")}).dropna(subset=["close"])
        h["bar"] = h["zaman"].dt.strftime("%H:%M").map(BAR)
        h = h.dropna(subset=["bar"])
        h["tarih"] = h["zaman"].dt.normalize()
        h = h.groupby(["tarih", "bar"]).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                            close=("close", "last"), volume=("volume", "sum")).reset_index()
        h.insert(0, "sembol", yol.stem)
        parcalar.append(h)
    s = pd.concat(parcalar, ignore_index=True)
    s["bar"] = s["bar"].astype(int)
    return s


def olay_ozellikleri(saat: pd.DataFrame, olay: pd.DataFrame) -> pd.DataFrame:
    """Her tavana değme olayı için ilk değme çubuğu ve o ana kadarki gün içi özellikler."""
    endeks = saat[saat.sembol == "XU100"].set_index(["tarih", "bar"])["close"]
    hs = saat[~saat.sembol.isin(["XU100", "XUTUM", "XU030"])]
    o = olay[["sembol", "tarih", "tavan_d", "tavan_adim", "carpan", "baz", "close", "high", "open", "hacim20"]].copy()
    o["baz_d"] = o["baz"] / o["carpan"]
    hs = hs.merge(o, on=["sembol", "tarih"], how="inner", suffixes=("", "_g"))
    ilk = hs.sort_values("bar").groupby(["sembol", "tarih"])["open"].transform("first")
    hs["olcek"] = hs["open_g"] / ilk
    for c in ("open", "high", "low", "close"):
        hs[c] = hs[c] * hs["olcek"]
    tol = 0.5 * hs["tavan_adim"] / hs["carpan"]
    hs["tavanda_kapanis_bar"] = hs["close"] >= hs["tavan_d"] - tol
    hs["degdi_bar"] = hs["high"] >= hs["tavan_d"] - tol
    hs["tl"] = hs["close"] * hs["volume"]
    satir = []
    for (s, t), x in hs.groupby(["sembol", "tarih"], sort=False):
        x = x.sort_values("bar")
        d = x[x["degdi_bar"]]
        if d.empty or abs(x["high"].max() / x["high_g"].iloc[0] - 1) > 0.003:
            continue
        b = int(d["bar"].iloc[0])
        once = x[x["bar"] < b]
        r = {"sembol": s, "tarih": t, "saat_bar": b,
             "once_hacim_oran": once["tl"].sum() / max(np.expm1(x["hacim20"].iloc[0]), 1.0),
             "once_dip": np.log(min(once["low"].min() if len(once) else x["open_g"].iloc[0], x["open_g"].iloc[0]) / x["baz_d"].iloc[0]),
             "once_kapanis_mesafe": np.log(x["tavan_d"].iloc[0] / once["close"].iloc[-1]) if len(once) else np.nan,
             "bar_sonu_tavanda": bool(d["tavanda_kapanis_bar"].iloc[0])}
        # endeksin o ana kadarki getirisi (önceki çubuğun kapanışı; çubuk 0'da açılış özelliği zaten var)
        r["endeks_o_ana"] = np.nan
        if b > 0 and (t, b - 1) in endeks.index:
            r["endeks_o_ana_kapanis"] = endeks.loc[(t, b - 1)]
        # sonraki çubuk kapanışlarında tavanda mı (hayatta kalma eğrisi için)
        for k in range(9):
            y = x[x["bar"] == k]
            r[f"tavanda_{k}"] = bool(y["tavanda_kapanis_bar"].iloc[0]) if len(y) else np.nan
        satir.append(r)
    f = pd.DataFrame(satir)
    # endeksin günlük önceki kapanışına göre o ana kadarki getirisi
    ek = saat[saat.sembol == "XU100"].sort_values(["tarih", "bar"]).groupby("tarih")["close"].last()
    onceki = ek.shift().rename("endeks_onceki")
    f = f.merge(onceki, left_on="tarih", right_index=True, how="left")
    f["endeks_o_ana"] = np.log(f["endeks_o_ana_kapanis"] / f["endeks_onceki"])
    f = f.drop(columns=["endeks_o_ana_kapanis", "endeks_onceki"])
    # piyasa ısısı: aynı gün daha önceki çubuklarda tavana değen hisse sayısı
    sira = f[["tarih", "saat_bar"]].copy()
    f["once_degen_sayi"] = [int(((sira.tarih == t) & (sira.saat_bar < b)).sum()) for t, b in zip(f.tarih, f.saat_bar)]
    return f


def main():
    saat = oku(Path(sys.argv[1]))
    olay = pd.read_parquet(sys.argv[2])
    olay = olay[olay["degdi"]]
    olay = olay[olay["tarih"] >= saat["tarih"].min()]
    f = olay_ozellikleri(saat, olay)
    f.to_parquet(sys.argv[3], index=False)
    print(f"{len(f):,} olay için saat bilgisi bulundu (toplam {len(olay):,} tavana değme)")


if __name__ == "__main__" and len(sys.argv) == 4:
    main()


def tablolar(f: pd.DataFrame, olay: pd.DataFrame, cikti: Path) -> None:
    """Değme saatine göre tutma ve 'değdiği saatin/sonraki saatlerin sonunda hâlâ tavanda' tabloları."""
    d = f.merge(olay[["sembol", "tarih", "y", "acilis_tavanda_i", "R_acilis", "e_tutarli"]], on=["sembol", "tarih"])
    x = d[(d.acilis_tavanda_i == 0) & d.e_tutarli.fillna(False).astype(bool) & d.R_acilis.between(-0.3, 0.15)]
    t = x.groupby("saat_bar").agg(olay=("y", "size"), tutma_yuzde=("y", "mean"), R_acilis_yuzde=("R_acilis", "mean"),
                                  saat_sonu_tavanda_yuzde=("bar_sonu_tavanda", "mean"))
    t[["tutma_yuzde", "R_acilis_yuzde", "saat_sonu_tavanda_yuzde"]] *= 100
    t.index = [BAR_ETIKET[i] for i in t.index]
    t.round(2).to_csv(cikti / "saat_tutma.csv", index_label="ilk_degme_saati")
    satir = []
    for k in range(9):
        z = x[x.saat_bar <= k]
        a, b = z[z[f"tavanda_{k}"] == True], z[z[f"tavanda_{k}"] == False]
        satir.append({"saat": BAR_ETIKET[k].split("-")[-1], "hala_tavanda": len(a), "kapanista_tavanda_yuzde": a.y.mean() * 100,
                      "R_yuzde": a.R_acilis.mean() * 100, "tavanda_degil": len(b), "sonra_tavanda_kapanan_yuzde": b.y.mean() * 100})
    pd.DataFrame(satir).round(2).to_csv(cikti / "saat_hayatta_kalma.csv", index=False)
    print(t.round(2).to_string())


if __name__ == "__main__" and len(sys.argv) > 4:
    tablolar(pd.read_parquet(sys.argv[3]), pd.read_parquet(sys.argv[2]), Path(sys.argv[4]))
