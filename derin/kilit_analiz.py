"""Deney E1 analizi: geliştirme (gün gruplu çapraz doğrulama) → doğrulama (Ekim) → kapalı test (Kasım-4 Aralık).

Kullanım: python derin/kilit_analiz.py <kilit_karar.parquet> <çıktı klasörü> [--kapali MODEL]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

GEL = ("2026-07-16", "2026-09-30")
DOG = ("2026-10-01", "2026-10-31")
KAP = ("2026-11-01", "2026-12-04")
OZ = ["f_kilit_adv", "f_son5_adv", "f_son15_adv", "f_hiz", "f_kilit_oncesi", "f_t0", "f_acg", "f_xu_kilit",
      "f_xu_gun", "f_genislik", "f_dun_tavan", "f_son20", "f_devre_once", "f_kap_kilitte", "k"]
LOG1P = ["f_kilit_adv", "f_son5_adv", "f_son15_adv", "f_kilit_oncesi", "f_hiz"]
LGB_P = dict(objective="binary", num_leaves=7, min_child_samples=50, n_estimators=300, learning_rate=0.03,
             subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, random_state=1)
UYARI_ORANI = 0.10


def hazirla(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    for c in LOG1P:
        d[c] = np.log1p(d[c].clip(lower=0))
    return d


def donem(d, a, b):
    return d[(d.tarih >= a) & (d.tarih <= b)]


class Lojistik:
    def fit(self, X, y):
        self.med = X.median()
        self.m = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=3000)).fit(X.fillna(self.med), y)
        return self

    def predict(self, X):
        return self.m.predict_proba(X.fillna(self.med))[:, 1]


class LGB:
    def fit(self, X, y):
        self.m = lgb.LGBMClassifier(**LGB_P).fit(X, y)
        return self

    def predict(self, X):
        return self.m.predict_proba(X)[:, 1]


class TekDegisken:
    """Geliştirmede en yüksek AUC'li tek özellik (yönü ile)."""
    def fit(self, X, y):
        best = None
        for c in X.columns:
            x = X[c].fillna(X[c].median())
            if x.nunique() < 2:
                continue
            a = roc_auc_score(y, x)
            s = max(a, 1 - a)
            if best is None or s > best[0]:
                best = (s, c, 1 if a >= 0.5 else -1, X[c].median())
        _, self.c, self.yon, self.med = best
        return self

    def predict(self, X):
        x = X[self.c].fillna(self.med).to_numpy(float) * self.yon
        return pd.Series(x).rank(pct=True).to_numpy()


MODELLER = {"tek": TekDegisken, "lojistik": Lojistik, "lgb": LGB}


def cv_tahmin(d, oz, model, kat=5, seed=3):
    gunler = np.array(sorted(d.tarih.unique()))
    rng = np.random.default_rng(seed)
    rng.shuffle(gunler)
    p = np.full(len(d), np.nan)
    for i in range(kat):
        te_g = set(gunler[i::kat])
        te = d.tarih.isin(te_g).to_numpy()
        m = MODELLER[model]().fit(d.loc[~te, oz], d.loc[~te, "boz"])
        p[te] = m.predict(d.loc[te, oz])
    return p


def auc_ga(y, p, gun, B=2000, seed=5):
    df = pd.DataFrame({"y": y, "p": p, "g": gun}).reset_index(drop=True)
    idx = df.groupby("g").indices
    gl = list(idx)
    rng = np.random.default_rng(seed)
    f = []
    for _ in range(B):
        ii = np.concatenate([idx[g] for g in rng.choice(gl, len(gl))])
        x = df.iloc[ii]
        if x.y.nunique() == 2:
            f.append(roc_auc_score(x.y, x.p))
    return roc_auc_score(df.y, df.p), np.percentile(f, 2.5), np.percentile(f, 97.5)


def esik_bul(d, p, oran=UYARI_ORANI):
    """Olayların `oran`'ı en az bir uyarı alacak eşik (olay başı en büyük olasılığın üst yüzdeliği)."""
    mx = pd.Series(p, index=d.index).groupby([d.sembol, d.tarih]).max()
    return float(np.quantile(mx, 1 - oran))


def kural(d, p, esik):
    """Olay başına getiri: ilk uyarıda sat, yoksa tut; ayrıca bozulmada sat ve birleşik kural."""
    x = d.assign(p=p).sort_values(["sembol", "tarih", "k"])
    out = []
    for (s, t), g in x.groupby(["sembol", "tarih"], sort=False):
        if g.k.iloc[0] != 5:
            continue
        u = g[g.p >= esik]
        r_tut = g.R_tut.iloc[0]
        r_boz = g.R_boz.iloc[0]
        if len(u):
            r_k, r_kk, r_kb, uk = u.R_sat.iloc[0], u.R_sat_kotu.iloc[0], u.R_sat.iloc[0], int(u.k.iloc[0])
        else:
            r_k, r_kk, r_kb, uk = r_tut, r_tut, r_boz, 0
        out.append({"sembol": s, "tarih": t, "boz": g.boz.iloc[0], "uyari_k": uk, "R_tut": r_tut, "R_boz": r_boz,
                    "R_kural": r_k, "R_kural_kotu": r_kk, "R_kural_boz": r_kb})
    return pd.DataFrame(out)


def fark_ga(a, b, gun, B=2000, seed=9):
    df = pd.DataFrame({"f": np.asarray(a) - np.asarray(b), "g": np.asarray(gun)})
    s = df.groupby("g")["f"].agg(["sum", "size"]).to_numpy(float)
    rng = np.random.default_rng(seed)
    W = rng.multinomial(len(s), np.full(len(s), 1 / len(s)), size=B)
    fb = (W @ s[:, 0]) / (W @ s[:, 1])
    return df.f.mean(), np.percentile(fb, 2.5), np.percentile(fb, 97.5), (np.sum(fb <= 0) + 1) / (B + 1)


def ozet_kural(r: pd.DataFrame) -> dict:
    o = {"olay": len(r), "uyari_orani": (r.uyari_k > 0).mean(), "uyarida_boz": r.boz[r.uyari_k > 0].mean(),
         "uyarisiz_boz": r.boz[r.uyari_k == 0].mean()}
    for c in ("R_tut", "R_boz", "R_kural", "R_kural_kotu", "R_kural_boz"):
        o[c] = r[c].mean()
    for c in ("R_kural", "R_kural_kotu", "R_kural_boz", "R_boz"):
        f, lo, hi, p = fark_ga(r[c], r.R_tut, r.tarih)
        o[f"{c}-tut"], o[f"{c}-tut_ga"], o[f"{c}-tut_p"] = f, (round(lo, 3), round(hi, 3)), p
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tablo", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--kapali", choices=list(MODELLER))
    a = ap.parse_args()
    a.cikti.mkdir(parents=True, exist_ok=True)
    d = hazirla(pd.read_parquet(a.tablo)).reset_index(drop=True)
    g, v = donem(d, *GEL).copy(), donem(d, *DOG).copy()
    pd.set_option("display.width", 250)

    if a.kapali is None:
        print(f"geliştirme: {g[['sembol','tarih']].drop_duplicates().shape[0]} olay / {len(g)} satır, "
              f"doğrulama: {v[['sembol','tarih']].drop_duplicates().shape[0]} olay / {len(v)} satır")
        tek = []
        for c in OZ + ["p_lgb", "f_bos", "f_once_adv"]:
            x = g[c].fillna(g[c].median())
            tek.append({"ozellik": c, "auc_gel": roc_auc_score(g.boz, x), "ort_boz": g[c][g.boz == 1].median(),
                        "ort_tut": g[c][g.boz == 0].median()})
        tek = pd.DataFrame(tek).sort_values("auc_gel", key=lambda s: -abs(s - 0.5))
        tek.to_csv(a.cikti / "tek_degisken_gelistirme.csv", index=False)
        print(tek.round(3).to_string())
        sonuc, kurallar = [], {}
        for ad in MODELLER:
            for oz_ad, oz in (("dakika", OZ), ("dakika+puan", OZ + ["p_lgb"])):
                pcv = cv_tahmin(g, oz, ad)
                esik = esik_bul(g, pcv)
                m = MODELLER[ad]().fit(g[oz], g.boz)
                pv = m.predict(v[oz])
                a_cv = roc_auc_score(g.boz, pcv)
                a_v, lo, hi = auc_ga(v.boz.to_numpy(), pv, v.tarih.to_numpy())
                per_k = {f"auc_k{k}": roc_auc_score(v.boz[v.k == k], pv[(v.k == k).to_numpy()])
                         for k in (5, 10, 15, 30, 60) if v.boz[v.k == k].nunique() == 2}
                r = kural(v, pv, esik)
                kurallar[(ad, oz_ad)] = r
                oz_k = ozet_kural(r)
                sonuc.append({"model": ad, "ozellik": oz_ad, "secilen": getattr(m, "c", ""), "auc_gel_cv": a_cv,
                              "auc_dog": a_v, "auc_dog_ga": (round(lo, 3), round(hi, 3)), **per_k, "esik": esik, **oz_k})
        # yalnız günlük puan (karşılaştırma)
        pv = v.p_lgb.fillna(v.p_lgb.median()).to_numpy() * -1
        a_v, lo, hi = auc_ga(v.boz.to_numpy(), pv, v.tarih.to_numpy())
        sonuc.append({"model": "yalniz_puan", "ozellik": "p_lgb", "auc_dog": a_v, "auc_dog_ga": (round(lo, 3), round(hi, 3))})
        s = pd.DataFrame(sonuc)
        s.to_csv(a.cikti / "dogrulama_ekim.csv", index=False)
        print(s.T.to_string())
    else:
        gv = pd.concat([g, v])
        oz = OZ
        k = donem(d, *KAP).copy()
        pcv = cv_tahmin(gv, oz, a.kapali)
        esik = esik_bul(gv, pcv)
        m = MODELLER[a.kapali]().fit(gv[oz], gv.boz)
        pk = m.predict(k[oz])
        a_k, lo, hi = auc_ga(k.boz.to_numpy(), pk, k.tarih.to_numpy())
        r = kural(k, pk, esik)
        o = {"model": a.kapali, "auc_kapali": a_k, "ga": (lo, hi), "esik": esik, **ozet_kural(r)}
        r.to_csv(a.cikti / "kapali_kural.csv", index=False)
        (a.cikti / "kapali_ozet.json").write_text(json.dumps(o, indent=1, default=str))
        print(json.dumps(o, indent=1, default=str))


if __name__ == "__main__":
    main()
