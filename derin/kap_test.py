"""Deney K: önceden kayıtlı hipotezler K1-K3 (DENEYLER.md). Test dönemi 2021-02 → 2026-06 (K2: saatlik dönem).

Kullanım: python derin/kap_test.py <olay_kap.parquet> <tahminler.parquet> <kap_sembol.parquet> <çıktı klasörü>
          [--saatlik saatlik_olaylar.parquet] [--tahmin-kod tahmin/kod klasörü]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from istat import holm, kume_fark, kume_logit  # noqa: E402

TEST_SON = "2026-06-30"
BAR_BAS = ["09:40", "10:30", "11:30", "12:30", "13:30", "14:30", "15:30", "16:30", "17:30"]
BAR_SON = ["10:30", "11:30", "12:30", "13:30", "14:30", "15:30", "16:30", "17:30", "18:10"]


def devre_bayragi(o: pd.DataFrame, kap: pd.DataFrame) -> pd.Series:
    """K2: 1 = değme çubuğundan önce aynı gün devre kesici, 0 = yok, NaN = yalnız değme çubuğunda (belirsiz)."""
    dk = kap[kap["konu"].str.contains("Devre Kesici Uygulaması", regex=False)]
    zg = {s: g["zaman"].to_numpy() for s, g in dk.groupby("sembol")}
    out = np.zeros(len(o))
    for i, (s, t, b) in enumerate(zip(o["sembol"], o["tarih"], o["saat_bar"].astype(int))):
        z = zg.get(s)
        if z is None:
            continue
        gun = np.datetime64(pd.Timestamp(t).normalize())
        bas = gun + np.timedelta64(int(BAR_BAS[b][:2]) * 60 + int(BAR_BAS[b][3:]), "m")
        son = gun + np.timedelta64(int(BAR_SON[b][:2]) * 60 + int(BAR_SON[b][3:]), "m")
        once = np.sum((z >= gun) & (z < bas))
        icinde = np.sum((z >= bas) & (z < son))
        out[i] = 1 if once > 0 else (np.nan if icinde > 0 else 0)
    return pd.Series(out, index=o.index)


def satir(ad, d, bayrak, yon, sonuc="y"):
    r = kume_fark(d[sonuc], d[bayrak], d["tarih"], yon=yon)
    return {"hipotez": ad, "sonuc": sonuc, **r}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("olay_kap", type=Path)
    ap.add_argument("tahminler", type=Path)
    ap.add_argument("kap", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--saatlik", type=Path)
    ap.add_argument("--tahmin-kod", type=Path, default=Path("tahmin/kod"))
    a = ap.parse_args()
    sys.path.insert(0, str(a.tahmin_kod))
    from model import olay_kumesi  # noqa: E402

    a.cikti.mkdir(parents=True, exist_ok=True)
    o = pd.read_parquet(a.olay_kap)
    d = olay_kumesi(o, "degdi")
    d = d[d["tarih"] <= TEST_SON].copy()
    t = pd.read_parquet(a.tahminler)[["sembol", "tarih", "p_lgb"]]
    d = d.merge(t, on=["sembol", "tarih"], how="left")
    d["R100"] = d["R"] * 100
    d["K1"] = d["bistech_7g"] > 0
    d["K3"] = d["sermaye_7g"] > 0
    yon = {"K1": 1, "K2": -1, "K3": -1}
    tablo, p_birincil = [], {}
    for k in ("K1", "K3"):
        r = satir(k, d, k, yon[k])
        tablo.append(r)
        p_birincil[k] = r["p_boot"]
        tablo.append(satir(k, d, k, yon[k], "R100"))
    yillik = []
    for k in ("K1", "K3"):
        for y, x in d.groupby(d["tarih"].dt.year):
            if x[k].sum() >= 10:
                yillik.append({"hipotez": k, "yil": y, "n1": int(x[k].sum()), "tut1": x.y[x[k]].mean(),
                               "tut0": x.y[~x[k]].mean(), "fark": x.y[x[k]].mean() - x.y[~x[k]].mean()})
    kontrol = []
    dk = d.dropna(subset=["p_lgb"]).copy()
    dk["puan_logit"] = np.log(dk.p_lgb / (1 - dk.p_lgb))
    for k in ("K1", "K3"):
        c = kume_logit(dk["y"], dk[[k, "puan_logit"]].astype(float), dk["tarih"])
        kontrol.append({"hipotez": k, "n": len(dk), "katsayi": c.loc[k, "katsayi"], "se": c.loc[k, "se"],
                        "p_cift": c.loc[k, "p"]})
    # açılışta tavanda olanlar dahil (sağlamlık)
    tum = o[o["degdi"] & o["e_open"].notna() & (o["tarih"] <= TEST_SON)].copy()
    tum["K1"], tum["K3"] = tum["bistech_7g"] > 0, tum["sermaye_7g"] > 0
    tum = tum[tum["e_tutarli"].fillna(False).astype(bool)]
    for k in ("K1", "K3"):
        r = satir(k + "_acilis_dahil", tum, k, yon[k])
        tablo.append(r)

    if a.saatlik is not None and a.saatlik.exists():
        kap = pd.read_parquet(a.kap)
        s = pd.read_parquet(a.saatlik)[["sembol", "tarih", "saat_bar"]]
        d2 = d.merge(s, on=["sembol", "tarih"], how="inner")
        d2["K2_ham"] = devre_bayragi(d2, kap)
        bel = d2["K2_ham"].isna()
        d2b = d2[~bel].copy()
        d2b["K2"] = d2b["K2_ham"] == 1
        r = satir("K2", d2b, "K2", yon["K2"])
        r["belirsiz_cikarilan"] = int(bel.sum())
        r["donem"] = f"{d2.tarih.min():%Y-%m-%d} → {d2.tarih.max():%Y-%m-%d}"
        tablo.append(r)
        p_birincil["K2"] = r["p_boot"]
        tablo.append(satir("K2", d2b, "K2", yon["K2"], "R100"))
        d2["K2s"] = d2["K2_ham"] == 1          # belirsizler kontrol grubunda
        tablo.append(satir("K2_belirsiz_kontrolde", d2, "K2s", yon["K2"]))
        d2k = d2b.dropna(subset=["p_lgb"]).copy()
        d2k["puan_logit"] = np.log(d2k.p_lgb / (1 - d2k.p_lgb))
        c = kume_logit(d2k["y"], d2k[["K2", "puan_logit"]].astype(float), d2k["tarih"])
        kontrol.append({"hipotez": "K2", "n": len(d2k), "katsayi": c.loc["K2", "katsayi"], "se": c.loc["K2", "se"],
                        "p_cift": c.loc["K2", "p"]})
    h = holm(p_birincil)
    tab = pd.DataFrame(tablo)
    tab["holm_p"] = [h[x["hipotez"]][0] if (x["hipotez"] in h and x["sonuc"] == "y") else np.nan for _, x in tab.iterrows()]
    tab.to_csv(a.cikti / "hipotez_testleri.csv", index=False)
    pd.DataFrame(yillik).to_csv(a.cikti / "hipotez_yillik.csv", index=False)
    pd.DataFrame(kontrol).to_csv(a.cikti / "hipotez_kontrollu.csv", index=False)
    pd.set_option("display.width", 250)
    print(f"olay {len(d):,} ({d.tarih.min():%Y-%m-%d} → {d.tarih.max():%Y-%m-%d}), tutma {d.y.mean():.3f}")
    print(tab.round(4).to_string())
    print(pd.DataFrame(yillik).round(3).to_string())
    print(pd.DataFrame(kontrol).round(4).to_string())
    (a.cikti / "holm.json").write_text(json.dumps({k: {"holm_p": v[0], "red": bool(v[1])} for k, v in h.items()}, indent=1))


if __name__ == "__main__":
    main()
