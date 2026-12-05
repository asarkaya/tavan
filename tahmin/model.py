"""Tavanın tutup tutmayacağını tahmin eden model: yıllara göre ileriye dönük (walk-forward) test.

Her test yılı için model yalnız o yıldan ÖNCEKİ olaylarla eğitilir, o yılın olayları üzerinde puanlanır.
Böylece sonuçlar "geçmişi bilerek geleceği tahmin etme" koşulunda ölçülür.

Kullanım:
  python tahmin/model.py data/olaylar.parquet data/sonuc [--olay degdi|yak1|yak2|yak3]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss, log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ozellikler import OZELLIKLER, MALIYET

TEST_YILLARI = [2022, 2023, 2024, 2025, 2026]
LGB_PARAM = dict(objective="binary", learning_rate=0.03, num_leaves=15, min_child_samples=150,
                 subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_lambda=5.0,
                 n_estimators=2000, verbose=-1)


def olay_kumesi(o: pd.DataFrame, tur: str) -> pd.DataFrame:
    if tur == "degdi":
        d = o[o["degdi"] & (o["acilis_tavanda_i"] == 0)].copy()
        d["giris_d"] = d["tavan_d"]
    else:
        u = int(tur[3:])
        # tavana %u kala alış; açılış zaten seviyenin üstündeyse (tavanda açanlar hariç) açılıştan
        d = o[o[tur] & (o["acilis_tavanda_i"] == 0)].copy()
        d["giris_d"] = d[f"giris{u}_d"]
    d["R"] = d["e_open"] / d["giris_d"] - 1 - MALIYET
    d["R_cikis_k"] = np.where(d["y"] == 1, d["R"], d["close"] / d["giris_d"] - 1 - MALIYET)
    # ertesi gün verisi tutarsızsa (kayıtsız sermaye artırımı, Yahoo hatası) getiri güvenilmez
    d = d[d["e_open"].notna() & d["e_tutarli"].fillna(False).astype(bool) & d["R"].between(-0.30, 0.15)]
    d["yil"] = d["tarih"].dt.year
    return d


def egit_lgb(X, y, tarih):
    # eğitim döneminin son %15'i erken durdurma için
    kes = tarih.quantile(0.85)
    a, b = tarih <= kes, tarih > kes
    m = lgb.LGBMClassifier(**LGB_PARAM)
    m.fit(X[a], y[a], eval_set=[(X[b], y[b])], callbacks=[lgb.early_stopping(100, verbose=False)])
    n = max(50, int((m.best_iteration_ or 200) * 1.1))
    son = lgb.LGBMClassifier(**{**LGB_PARAM, "n_estimators": n})
    son.fit(X, y)
    return son


def _doldur(X, med):
    return X.replace([np.inf, -np.inf], np.nan).fillna(med).fillna(0)


def egit_lojistik(X, y):
    m = make_pipeline(StandardScaler(), LogisticRegression(C=0.05, max_iter=2000))
    m.fit(_doldur(X, X.median()), y)
    return m


def walk_forward(d: pd.DataFrame, ozellik: list) -> pd.DataFrame:
    d = d.copy()
    d["p_lgb"] = np.nan
    d["p_log"] = np.nan
    onem = []
    for yil in TEST_YILLARI:
        tr, te = d["yil"] < yil, d["yil"] == yil
        if te.sum() == 0:
            continue
        X, y = d.loc[tr, ozellik], d.loc[tr, "y"]
        m = egit_lgb(X, y, d.loc[tr, "tarih"])
        d.loc[te, "p_lgb"] = m.predict_proba(d.loc[te, ozellik])[:, 1]
        onem.append(pd.Series(m.booster_.feature_importance("gain"), index=ozellik, name=yil))
        med = X.replace([np.inf, -np.inf], np.nan).median()
        lo = egit_lojistik(X, y)
        d.loc[te, "p_log"] = lo.predict_proba(_doldur(d.loc[te, ozellik], med))[:, 1]
    d.attrs["onem"] = pd.concat(onem, axis=1) if onem else pd.DataFrame()
    return d


def ozet_tablolari(t: pd.DataFrame, p: str = "p_lgb") -> dict:
    t = t.dropna(subset=[p])
    yillik = t.groupby("yil").apply(lambda x: pd.Series({
        "olay": len(x), "tutma_%": x.y.mean() * 100,
        "AUC_lgb": roc_auc_score(x.y, x.p_lgb), "AUC_lojistik": roc_auc_score(x.y, x.p_log),
        "hepsi_R_%": x.R.mean() * 100,
        "ust20_tutma_%": x[x[p] >= x[p].quantile(0.8)].y.mean() * 100,
        "ust20_R_%": x[x[p] >= x[p].quantile(0.8)].R.mean() * 100,
        "alt20_R_%": x[x[p] <= x[p].quantile(0.2)].R.mean() * 100,
    }), include_groups=False)
    t = t.assign(dilim=pd.qcut(t[p].rank(method="first"), 10, labels=range(1, 11)))
    dilim = t.groupby("dilim", observed=True).agg(
        olay=("y", "size"), tahmin_ort=(p, "mean"), gercek_tutma=("y", "mean"),
        R_ort=("R", "mean"), R_medyan=("R", "median"), kazanc=("R", lambda r: (r > 0).mean()),
        R_cikis_k=("R_cikis_k", "mean"))
    for c in ("tahmin_ort", "gercek_tutma", "kazanc"):
        dilim[c] *= 100
    for c in ("R_ort", "R_medyan", "R_cikis_k"):
        dilim[c] *= 100
    esik = []
    for e in (0.0, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9):
        x = t[t[p] >= e]
        if len(x) < 20:
            continue
        yl = x.groupby("yil").R.mean() * 100
        esik.append({"esik": e, "islem": len(x), "yilda_islem": len(x) / t.yil.nunique(),
                     "tutma_%": x.y.mean() * 100, "R_ort_%": x.R.mean() * 100, "kazanc_%": (x.R > 0).mean() * 100,
                     "R_cikis_k_%": x.R_cikis_k.mean() * 100,
                     "en_kotu_yil_R_%": yl.min(), "zararli_yil": int((yl < 0).sum())})
    genel = {"olay": int(len(t)), "AUC_lgb": float(roc_auc_score(t.y, t.p_lgb)),
             "AUC_lojistik": float(roc_auc_score(t.y, t.p_log)),
             "brier_lgb": float(brier_score_loss(t.y, t.p_lgb)), "brier_taban": float(brier_score_loss(t.y, np.full(len(t), t.y.mean()))),
             "logloss_lgb": float(log_loss(t.y, t.p_lgb)), "tutma_%": float(t.y.mean() * 100), "R_ort_%": float(t.R.mean() * 100)}
    return {"yillik": yillik, "dilim": dilim, "esik": pd.DataFrame(esik), "genel": genel}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("olaylar", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--olay", default="degdi")
    a = ap.parse_args()
    a.cikti.mkdir(parents=True, exist_ok=True)
    o = pd.read_parquet(a.olaylar)
    d = olay_kumesi(o, a.olay)
    ozellik = [c for c in OZELLIKLER if c != "acilis_tavanda_i"]
    d[ozellik] = d[ozellik].replace([np.inf, -np.inf], np.nan)
    t = walk_forward(d, ozellik)
    s = ozet_tablolari(t[t.yil.isin(TEST_YILLARI)])
    on = a.cikti / a.olay
    on.mkdir(exist_ok=True)
    s["yillik"].round(3).to_csv(on / "yillik.csv")
    s["dilim"].round(3).to_csv(on / "dilim.csv")
    s["esik"].round(3).to_csv(on / "esik.csv", index=False)
    onem = t.attrs.pop("onem")
    (onem.div(onem.sum()) * 100).mean(axis=1).sort_values(ascending=False).round(2).to_csv(on / "onem.csv", header=["pay_%"])
    t[["tarih", "sembol", "y", "R", "R_cikis_k", "p_lgb", "p_log"] + ozellik].to_parquet(on / "tahminler.parquet", index=False)
    (on / "genel.json").write_text(json.dumps(s["genel"], indent=1))
    pd.set_option("display.width", 220)
    print(json.dumps(s["genel"], indent=1))
    print(s["yillik"].round(3).to_string())
    print(s["dilim"].round(2).to_string())
    print(s["esik"].round(2).to_string())
    print((onem.div(onem.sum()) * 100).mean(axis=1).sort_values(ascending=False).round(1).head(20).to_string())


if __name__ == "__main__":
    main()
