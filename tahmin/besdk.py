"""5 dakikalık veriyle (Yahoo, son ~60 gün) tavana değdikten sonra "kilit X dakika dayanırsa kapanışta tavanda
olma olasılığı" ve "tavana %1 kala gelip X dakikada değmezse sonra tavanda kapanma olasılığı".

Kullanım:  python tahmin/besdk.py data/ham/5m data/son_gunler.parquet data/sonuc/besdk
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TZ = "Europe/Istanbul"
SURELER = [5, 10, 15, 20, 30, 45, 60, 90, 120]


def oku(klasor: Path) -> pd.DataFrame:
    parca = []
    for yol in sorted(Path(klasor).glob("*.json")):
        j = json.loads(yol.read_text())
        if not j or not j.get("timestamp"):
            continue
        ts = pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert(TZ).tz_localize(None)
        q = j["indicators"]["quote"][0]
        h = pd.DataFrame({"zaman": ts, "open": q.get("open"), "high": q.get("high"), "low": q.get("low"),
                          "close": q.get("close"), "volume": q.get("volume")}).dropna(subset=["close"])
        # açılış seansı çubukları (10:00 öncesi) 10:00 çubuğuna katılır
        h["dk"] = ((h["zaman"] - h["zaman"].dt.normalize()).dt.total_seconds() // 60 - 600).clip(lower=0)
        h["tarih"] = h["zaman"].dt.normalize()
        h = h.groupby(["tarih", "dk"]).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                           close=("close", "last")).reset_index()
        h.insert(0, "sembol", yol.stem)
        parca.append(h)
    return pd.concat(parca, ignore_index=True)


def analiz(b: pd.DataFrame, gun: pd.DataFrame):
    g = gun[(gun.tarih >= b.tarih.min()) & gun.tutarli & (gun.acilis_tavanda == False)]
    g = g[g.high_g >= g.tavan * 0.99][["sembol", "tarih", "tavan_d", "tavan_adim", "carpan", "open", "high", "y", "R_acilis", "degdi"]]
    x = b.merge(g, on=["sembol", "tarih"], suffixes=("", "_g"))
    ilk = x.sort_values("dk").groupby(["sembol", "tarih"])["open"].transform("first")
    olcek = x["open_g"] / ilk
    for c in ("open", "high", "low", "close"):
        x[c] = x[c] * olcek
    tol = 0.5 * x["tavan_adim"] / x["carpan"]
    x["ust"] = x["high"] >= x["tavan_d"] - tol            # çubukta tavana değdi
    x["alt_tavanda"] = x["low"] >= x["tavan_d"] - tol     # çubuk boyunca tavanda (kesintisiz)
    x["kap_tavanda"] = x["close"] >= x["tavan_d"] - tol
    x["yak"] = x["high"] >= x["tavan_d"] * 0.99 - tol
    kilit, yaklasma = [], []
    for (s, t), z in x.groupby(["sembol", "tarih"], sort=False):
        z = z.sort_values("dk")
        if abs(z["high"].max() / z["high_g"].iloc[0] - 1) > 0.003:
            continue
        y, R = int(z["y"].iloc[0]), z["R_acilis"].iloc[0]
        d = z[z["ust"]]
        if len(d):
            t0 = d["dk"].iloc[0]
            r = {"sembol": s, "tarih": t, "t0": t0, "y": y, "R": R}
            sonra = z[z["dk"] > t0]
            for k in SURELER:
                w = sonra[sonra["dk"] <= t0 + k]
                tamam = (t0 + k) <= z["dk"].max()
                r[f"kesintisiz_{k}"] = bool(len(w) and w["alt_tavanda"].all()) if tamam else np.nan
                son = sonra[sonra["dk"] <= t0 + k]
                r[f"tavanda_{k}"] = bool(son["kap_tavanda"].iloc[-1]) if (tamam and len(son)) else np.nan
            kilit.append(r)
        a = z[z["yak"]]
        if len(a):
            ty = a["dk"].iloc[0]
            r = {"sembol": s, "tarih": t, "ty": ty, "y": y, "degdi": bool(z["ust"].any())}
            for k in SURELER:
                w = z[(z["dk"] >= ty) & (z["dk"] <= ty + k)]
                r[f"degdi_{k}"] = bool(w["ust"].any()) if (ty + k) <= z["dk"].max() else np.nan
            yaklasma.append(r)
    return pd.DataFrame(kilit), pd.DataFrame(yaklasma)


def main():
    b = oku(Path(sys.argv[1]))
    gun = pd.read_parquet(sys.argv[2])
    cikti = Path(sys.argv[3]); cikti.mkdir(parents=True, exist_ok=True)
    k, y = analiz(b, gun)
    k.to_csv(cikti / "kilit_olaylari.csv", index=False)
    y.to_csv(cikti / "yaklasma_olaylari.csv", index=False)
    satir = []
    for kk in SURELER:
        a = k[k[f"kesintisiz_{kk}"] == True]
        c = k[k[f"tavanda_{kk}"] == False]
        satir.append({"dakika": kk, "kesintisiz_kilitli": len(a), "kapanista_tavanda_%": a.y.mean() * 100,
                      "R_%": a.R.mean() * 100, "o_an_tavanda_degil": len(c), "yine_de_tavanda_kapanan_%": c.y.mean() * 100})
    t1 = pd.DataFrame(satir)
    satir = []
    for kk in SURELER:
        n = y[y[f"degdi_{kk}"] == False]
        satir.append({"dakika": kk, "degmeyen": len(n), "sonra_tavanda_kapanan_%": n.y.mean() * 100,
                      "sonra_degen_%": n.degdi.mean() * 100})
    t2 = pd.DataFrame(satir)
    t1.round(2).to_csv(cikti / "kilit_dayanma.csv", index=False)
    t2.round(2).to_csv(cikti / "yaklasma_bekleme.csv", index=False)
    print(f"{len(k)} tavana değme (gün içi), {len(y)} tavana %1 yaklaşma; {b.tarih.min():%Y-%m-%d} - {b.tarih.max():%Y-%m-%d}")
    print(f"değme sonrası kapanışta tavanda: %{k.y.mean()*100:.1f}; yaklaşanlardan tavanda kapanan: %{y.y.mean()*100:.1f}")
    print(t1.round(2).to_string()); print(t2.round(2).to_string())


if __name__ == "__main__":
    main()
