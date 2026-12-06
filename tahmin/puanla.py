"""Günlük "tavan tutma puanı": bir gün için bütün hisselere iki olasılık verir.

  puan_degme  P(kapanışta tavanda | gün içinde tavana değerse)     -> tavandan alış kararı için
  puan_yak1   P(kapanışta tavanda | tavana %1 kala seviyeye gelirse) -> erken giriş kararı için

Puan yalnız karar anında bilinen bilgiyle hesaplanır: önceki günler + bugünün açılışı (10:00'da belli olur).
Model, --egitim-sonu tarihine kadarki olaylarla eğitilir (puanlanan gün eğitimde YOK).

Kullanım:
  python tahmin/puanla.py --olaylar data/olaylar.parquet --gunluk data/gunluk.parquet --endeks data/endeks.parquet \\
      --tarih 2026-12-03 --egitim-sonu 2026-11-30 --cikti puanlar.csv [--model-kaydet modeller/]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

import model as M
import ozellikler as O

OZ = [c for c in O.OZELLIKLER if c != "acilis_tavanda_i"]


def egit(o: pd.DataFrame, tur: str, son: pd.Timestamp) -> lgb.LGBMClassifier:
    d = M.olay_kumesi(o, tur)
    d = d[d["tarih"] <= son]
    d[OZ] = d[OZ].replace([np.inf, -np.inf], np.nan)
    return M.egit_lgb(d[OZ], d["y"], d["tarih"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--olaylar", type=Path, required=True)
    ap.add_argument("--gunluk", type=Path, required=True)
    ap.add_argument("--endeks", type=Path, required=True)
    ap.add_argument("--tarih", nargs="+", required=True, help="puanlanacak gün(ler)")
    ap.add_argument("--egitim-sonu", required=True)
    ap.add_argument("--cikti", type=Path, required=True)
    ap.add_argument("--model-kaydet", type=Path)
    a = ap.parse_args()
    son = pd.Timestamp(a.egitim_sonu)
    o = pd.read_parquet(a.olaylar)
    m_deg, m_yak = egit(o, "degdi", son), egit(o, "yak1", son)
    if a.model_kaydet:
        a.model_kaydet.mkdir(parents=True, exist_ok=True)
        m_deg.booster_.save_model(str(a.model_kaydet / "tutma_degme.txt"))
        m_yak.booster_.save_model(str(a.model_kaydet / "tutma_yak1.txt"))
        (a.model_kaydet / "ozellikler.json").write_text(json.dumps({"ozellikler": OZ, "egitim_sonu": a.egitim_sonu}, indent=1))
    panel = O.hazirla(pd.read_parquet(a.gunluk), pd.read_parquet(a.endeks))
    gunler = [pd.Timestamp(t) for t in a.tarih]
    x = panel[panel["tarih"].isin(gunler) & panel["onceki_ardisik"].fillna(False) & panel["baz"].notna()].copy()
    X = x[OZ].astype(float).replace([np.inf, -np.inf], np.nan)
    x["puan_degme"] = m_deg.predict_proba(X)[:, 1]
    x["puan_yak1"] = m_yak.predict_proba(X)[:, 1]
    cols = ["tarih", "sembol", "baz", "tavan", "open_g", "puan_degme", "puan_yak1", "acilis_tavanda", "degdi",
            "tavan_kapanis", "seri", "acilis", "vol20", "hacim20", "gecmis_tutma", "r20", "m_tavan_dun"]
    x = x[cols].rename(columns={"open_g": "acilis_fiyati", "tavan_kapanis": "kapanista_tavanda"})
    x["tarih"] = x["tarih"].dt.date
    x = x.sort_values(["tarih", "puan_degme"], ascending=[True, False])
    x.round(4).to_csv(a.cikti, index=False)
    for t, z in x.groupby("tarih"):
        dg = z[z.degdi & ~z.acilis_tavanda]
        print(f"{t}: {len(z)} hisse puanlandı; gün içi tavana değen {len(dg)}, bunların puan ort. "
              f"tutan {dg[dg.kapanista_tavanda].puan_degme.mean():.3f} / bozulan {dg[~dg.kapanista_tavanda].puan_degme.mean():.3f}")
        print(dg[["sembol", "puan_degme", "puan_yak1", "kapanista_tavanda", "seri", "acilis"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
