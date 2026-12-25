"""Deney D3: kırılmada al (DENEYLER.md). Geliştirme 16 Tem → 31 Ekim, kapalı test 1 Kas → 4 Ara.

Kullanım: python derin/kirilma_d3.py <gecmis klasörü> <kilit_karar.parquet> <olaylar.parquet> <çıktı klasörü> [--kapali]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from kilit_olay import MALIYET, oku_min  # noqa: E402

GEL = ("2026-07-16", "2026-10-31")
KAP = ("2026-11-01", "2026-12-04")
SON_BOZ = 1065   # 17:45
BIRLESIM = [(L, f) for L in (5, 15, 30) for f in (False, True)]


def islemler(gecmis: Path, karar: pd.DataFrame, olay: pd.DataFrame) -> pd.DataFrame:
    e = karar[karar.k == 5][["sembol", "tarih", "t0", "ilk_boz_dk", "y", "R_tut", "p_lgb"]]
    e = e[(e.ilk_boz_dk > 0) & (e.ilk_boz_dk <= SON_BOZ)]
    e = e.merge(olay[["sembol", "tarih", "tavan", "tavan_adim"]], on=["sembol", "tarih"], how="left")
    out = []
    for s, g in e.groupby("sembol"):
        m = oku_min(gecmis / f"{s}_Min.csv")
        gr = {t: x.sort_values("dk") for t, x in m.groupby("tarih")}
        for _, r in g.iterrows():
            x = gr[r.tarih]
            sonra = x[x.dk > r.ilk_boz_dk]
            sonra = sonra[sonra.dk <= 1079]
            if sonra.empty:
                continue
            p_e, p_kotu = float(sonra.o.iloc[0]), float(sonra.h.iloc[0])
            kapanis = float(x.c.iloc[-1])
            boz_bar = x[x.dk == r.ilk_boz_dk].iloc[0]
            eacilis_oran = r.R_tut / 100 + 1 + MALIYET          # e_open / tavan
            if r.y == 1:
                R = (eacilis_oran * r.tavan / p_e - 1 - MALIYET) * 100
                Rk = (eacilis_oran * r.tavan / p_kotu - 1 - MALIYET) * 100
            else:
                R = (kapanis / p_e - 1 - MALIYET) * 100
                Rk = (kapanis / p_kotu - 1 - MALIYET) * 100
            out.append({"sembol": s, "tarih": r.tarih, "t0": r.t0, "boz_dk": r.ilk_boz_dk, "kilit_sure": r.ilk_boz_dk - r.t0,
                        "giris_dk": int(sonra.dk.iloc[0]), "giris_tavana_uzaklik": (p_e / r.tavan - 1) * 100,
                        "boz_bar_dusuk": (float(boz_bar.l) / r.tavan - 1) * 100, "y": r.y, "p_lgb": r.p_lgb,
                        "R": R, "R_kotu": Rk})
    return pd.DataFrame(out)


def ozet(x: pd.DataFrame, kol="R", seed=21) -> dict:
    if len(x) == 0:
        return {"islem": 0}
    s = x.groupby("tarih")[kol].agg(["sum", "size"]).to_numpy(float)
    rng = np.random.default_rng(seed)
    W = rng.multinomial(len(s), np.full(len(s), 1 / len(s)), size=2000)
    fb = (W @ s[:, 0]) / (W @ s[:, 1])
    return {"islem": len(x), "gun": len(s), "tutma": x.y.mean(), "R_ort": x[kol].mean(), "R_medyan": x[kol].median(),
            "ga_alt": np.percentile(fb, 2.5), "ga_ust": np.percentile(fb, 97.5), "p_tek": (np.sum(fb <= 0) + 1) / 2001,
            "kazanan": (x[kol] > 0).mean(), "giris_uzaklik": x.giris_tavana_uzaklik.mean()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gecmis", type=Path)
    ap.add_argument("karar", type=Path)
    ap.add_argument("olaylar", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--kapali", action="store_true")
    a = ap.parse_args()
    a.cikti.mkdir(parents=True, exist_ok=True)
    tum = islemler(a.gecmis, pd.read_parquet(a.karar), pd.read_parquet(a.olaylar))
    tum.to_parquet(a.cikti / "d3_islemler.parquet", index=False)
    pd.set_option("display.width", 250)
    g = tum[(tum.tarih >= GEL[0]) & (tum.tarih <= GEL[1])]
    tab = []
    for L, f in BIRLESIM:
        x = g[(g.kilit_sure >= L) & ((g.p_lgb >= 0.60) if f else True)]
        tab.append({"L": L, "puan_filtresi": f, **ozet(x), "R_kotu_ort": x.R_kotu.mean() if len(x) else np.nan})
    t = pd.DataFrame(tab)
    t.to_csv(a.cikti / "d3_gelistirme.csv", index=False)
    print(f"geliştirme (16 Tem → 31 Eki): {len(g)} bozulma işlemi")
    print(t.round(3).to_string())
    aday = t[t.islem >= 60].sort_values("R_ort", ascending=False).iloc[0]
    print(f"seçilen: L={int(aday.L)}, puan filtresi={bool(aday.puan_filtresi)}")
    (a.cikti / "d3_secim.json").write_text(json.dumps({"L": int(aday.L), "puan_filtresi": bool(aday.puan_filtresi)}))
    if a.kapali:
        k = tum[(tum.tarih >= KAP[0]) & (tum.tarih <= KAP[1])]
        res = []
        for L, f in BIRLESIM:
            x = k[(k.kilit_sure >= L) & ((k.p_lgb >= 0.60) if f else True)]
            res.append({"L": L, "puan_filtresi": f, "secilen": (L == aday.L and f == aday.puan_filtresi), **ozet(x),
                        "R_kotu_ort": x.R_kotu.mean() if len(x) else np.nan})
        r = pd.DataFrame(res)
        r.to_csv(a.cikti / "d3_kapali.csv", index=False)
        print(f"\nKAPALI TEST (1 Kas → 4 Ara): {len(k)} bozulma işlemi")
        print(r.round(3).to_string())


if __name__ == "__main__":
    main()
