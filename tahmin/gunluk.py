"""Yahoo ham JSON'larından düzeltilmemiş (gerçek) günlük fiyat paneli kurar ve tavan/taban bayraklarını işaretler.

Yahoo'nun OHLC verisi bölünme/bedelsiz için geriye dönük düzeltilmiştir; tavan fiyatı ise o günün gerçek
baz fiyatından ve fiyat adımından hesaplanır. Bu yüzden her gün, o günden SONRAKİ bölünmelerin çarpanıyla
gerçek fiyata çevrilir. Baz fiyat = önceki işlem gününün kapanışı (temettü günü brüt temettü düşülür).
Tavan = baz x 1,10, fiyat adımına aşağı yuvarlanır (BIST kuralı). Tutarsız günler (en yüksek > tavan,
en düşük < taban: kayıtsız sermaye artırımı, veri hatası) atılır.

Kullanım:  python tahmin/gunluk.py data/ham/1d data/gunluk.parquet
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TZ = "Europe/Istanbul"
LIMIT = 0.10
ENDEKSLER = ("XU100", "XUTUM", "XU030")
_SINIR = np.array([20, 50, 100, 250, 500, 1000, 2500], dtype=float)
_ADIM = np.array([0.01, 0.02, 0.05, 0.10, 0.25, 0.50, 1.00, 2.50])


def adim(p):
    """BIST pay piyasası fiyat adımı."""
    return _ADIM[np.searchsorted(_SINIR, np.asarray(p, dtype=float), side="right")]


def tavan_fiyati(baz):
    ham = np.asarray(baz, dtype=float) * (1 + LIMIT)
    t = adim(ham)
    return np.round(np.floor(ham / t + 1e-4) * t, 4)


def taban_fiyati(baz):
    ham = np.asarray(baz, dtype=float) * (1 - LIMIT)
    t = adim(ham)
    return np.round(np.ceil(ham / t - 1e-4) * t, 4)


def oku(yol: Path) -> pd.DataFrame | None:
    j = json.loads(yol.read_text())
    if not j or not j.get("timestamp"):
        return None
    ts = pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert(TZ).tz_localize(None).normalize()
    q = j["indicators"]["quote"][0]
    d = pd.DataFrame({"tarih": ts, "open": q.get("open"), "high": q.get("high"), "low": q.get("low"),
                      "close": q.get("close"), "volume": q.get("volume")})
    d = d.drop_duplicates("tarih", keep="last").sort_values("tarih").reset_index(drop=True)
    ev = j.get("events") or {}
    # bölünme çarpanı: o günden sonraki bütün bölünmelerin oranlarının çarpımı
    carpan = np.ones(len(d))
    for s in (ev.get("splits") or {}).values():
        g = pd.Timestamp(s["date"], unit="s", tz="UTC").tz_convert(TZ).tz_localize(None).normalize()
        oran = float(s["numerator"]) / float(s["denominator"])
        if oran > 0:
            carpan[(d["tarih"] < g).to_numpy()] *= oran
    d["carpan"] = carpan
    d["bolunme"] = False
    for s in (ev.get("splits") or {}).values():
        g = pd.Timestamp(s["date"], unit="s", tz="UTC").tz_convert(TZ).tz_localize(None).normalize()
        d.loc[d["tarih"] == g, "bolunme"] = True
    d["temettu"] = 0.0  # en son pay cinsinden (Yahoo bölünmeye göre düzeltir)
    for v in (ev.get("dividends") or {}).values():
        g = pd.Timestamp(v["date"], unit="s", tz="UTC").tz_convert(TZ).tz_localize(None).normalize()
        d.loc[d["tarih"] == g, "temettu"] += float(v["amount"])
    return d


def panel(klasor: Path) -> pd.DataFrame:
    parcalar = []
    for yol in sorted(Path(klasor).glob("*.json")):
        d = oku(yol)
        if d is None:
            continue
        d.insert(0, "sembol", yol.stem)
        parcalar.append(d)
    return pd.concat(parcalar, ignore_index=True)


def hazirla(df: pd.DataFrame) -> pd.DataFrame:
    """Piyasa işlem günleri, gerçek fiyatlar, baz/tavan/taban ve bayraklar."""
    df = df.dropna(subset=["open", "high", "low", "close"]).copy()
    df = df[(df.open > 0) & (df.high > 0) & (df.low > 0) & (df.close > 0)]
    # Yahoo'nun son gün çubuğunda en yüksek/en düşük bazen kapanış seansını içermiyor
    df["high"] = df[["high", "open", "close"]].max(axis=1)
    df["low"] = df[["low", "open", "close"]].min(axis=1)
    endeks = df[df.sembol.isin(ENDEKSLER)].copy()
    df = df[~df.sembol.isin(ENDEKSLER)]
    df = df[df.volume.fillna(0) > 0]
    # piyasa işlem günü: o gün en az 30 hissede işlem olmuş (Yahoo'nun tatil satırlarını eler)
    say = df.groupby("tarih").size()
    gunler = pd.Index(sorted(say[say >= 30].index))
    df = df[df.tarih.isin(gunler)]
    gun_no = pd.Series(np.arange(len(gunler)), index=gunler)
    df["gun_no"] = df.tarih.map(gun_no).astype(int)
    df = df.sort_values(["sembol", "tarih"]).reset_index(drop=True)

    g = df.groupby("sembol", sort=False)
    for c in ("open", "high", "low", "close"):
        df[c + "_g"] = (df[c] * df["carpan"]).round(4)  # o günün gerçek fiyatı (float32 gürültüsü atılır)
    onceki_kapanis = g["close"].shift()                   # en son pay cinsinden
    df["onceki_ardisik"] = (df["gun_no"] - g["gun_no"].shift()) == 1
    df["baz"] = ((onceki_kapanis - df["temettu"]) * df["carpan"]).round(4)
    df["tavan"] = tavan_fiyati(df["baz"].fillna(1))
    df["taban"] = taban_fiyati(df["baz"].fillna(1))
    df.loc[df["baz"].isna(), ["tavan", "taban"]] = np.nan
    tv_adim = adim(df["tavan"].fillna(1))
    tb_adim = adim(df["taban"].fillna(1))
    df["tavan_adim"] = tv_adim
    yari = 0.5 * tv_adim
    df["tutarli"] = (df["onceki_ardisik"] & df["baz"].notna()
                     & (df["high_g"] <= df["tavan"] + yari + 1e-6)
                     & (df["low_g"] >= df["taban"] - 0.5 * tb_adim - 1e-6))
    df["degdi"] = df["high_g"] >= df["tavan"] - yari
    df["tavan_kapanis"] = df["close_g"] >= df["tavan"] - yari
    df["acilis_tavanda"] = df["open_g"] >= df["tavan"] - yari
    df["tum_gun_kilit"] = df["low_g"] >= df["tavan"] - yari
    df["taban_kapanis"] = df["close_g"] <= df["taban"] + 0.5 * tb_adim
    df["tabana_degdi"] = df["low_g"] <= df["taban"] + 0.5 * tb_adim
    # en son pay cinsinden tavan (getiri hesapları için)
    df["tavan_d"] = df["tavan"] / df["carpan"]
    df["getiri"] = df["close_g"] / df["baz"] - 1
    df["hacim_tl"] = df["close"] * df["volume"]  # Yahoo hacmi de bölünmeye göre düzeltilmiş: çarpım değişmez
    # ertesi işlem günü (piyasanın bir sonraki günü olmalı)
    df["e_ardisik"] = (g["gun_no"].shift(-1) - df["gun_no"]) == 1
    df["e_open"] = g["open"].shift(-1) + g["temettu"].shift(-1)   # temettüyü geri ekle
    df["e_close"] = g["close"].shift(-1) + g["temettu"].shift(-1)
    df["e_high"] = g["high"].shift(-1)
    df["e_tavan_kapanis"] = g["tavan_kapanis"].shift(-1)
    df["e_tutarli"] = g["tutarli"].shift(-1)
    df.loc[~df["e_ardisik"], ["e_open", "e_close", "e_high", "e_tavan_kapanis"]] = np.nan

    endeks = endeks[endeks.tarih.isin(gunler)].sort_values(["sembol", "tarih"])
    e = endeks.pivot_table(index="tarih", columns="sembol", values=["open", "close", "high", "low"])
    e.columns = [f"{s}_{c}" for c, s in e.columns]
    df.attrs["endeks"] = e
    return df


def main():
    kaynak, hedef = Path(sys.argv[1]), Path(sys.argv[2])
    df = hazirla(panel(kaynak))
    e = df.attrs.pop("endeks")
    df.to_parquet(hedef, index=False)
    e.to_parquet(hedef.with_name("endeks.parquet"))
    t = df[df.tutarli]
    print(f"{df.sembol.nunique()} hisse, {len(df):,} hisse-gün, tutarlı {len(t):,} ({len(t)/len(df):.1%})")
    print(f"tavana değen {int(t.degdi.sum()):,}, tavanda kapanan {int(t.tavan_kapanis.sum()):,}")


if __name__ == "__main__":
    main()
