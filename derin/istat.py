"""Ortak istatistik araçları: gün kümeli bootstrap, kümeli lojistik regresyon."""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import norm


def kume_fark(y, grup, gun, B: int = 2000, seed: int = 7, yon: int = 1) -> dict:
    """grup=1 ile grup=0 arasındaki ortalama farkı; gün kümeli bootstrap güven aralığı ve tek yönlü p.

    yon=+1: H1 fark > 0, yon=-1: H1 fark < 0, yon=0: çift yönlü.
    """
    d = pd.DataFrame({"y": np.asarray(y, float), "g": np.asarray(grup).astype(bool), "gun": np.asarray(gun)})
    d = d.dropna(subset=["y"])
    a = d.groupby("gun").apply(lambda x: pd.Series({
        "n1": x.g.sum(), "s1": x.y[x.g].sum(), "n0": (~x.g).sum(), "s0": x.y[~x.g].sum()}), include_groups=False)
    A = a.to_numpy(float)
    fark = A[:, 1].sum() / A[:, 0].sum() - A[:, 3].sum() / A[:, 2].sum()
    rng = np.random.default_rng(seed)
    W = rng.multinomial(len(A), np.full(len(A), 1 / len(A)), size=B).astype(float)
    S = W @ A
    with np.errstate(invalid="ignore", divide="ignore"):
        fb = S[:, 1] / S[:, 0] - S[:, 3] / S[:, 2]
    fb = fb[np.isfinite(fb)]
    se = fb.std(ddof=1)
    if yon == 1:
        p = (np.sum(fb <= 0) + 1) / (len(fb) + 1)
    elif yon == -1:
        p = (np.sum(fb >= 0) + 1) / (len(fb) + 1)
    else:
        p = 2 * min(np.sum(fb <= 0) + 1, np.sum(fb >= 0) + 1) / (len(fb) + 1)
    z = fark / se if se > 0 else np.nan
    p_z = norm.sf(z) if yon == 1 else (norm.cdf(z) if yon == -1 else 2 * norm.sf(abs(z)))
    return {"n1": int(A[:, 0].sum()), "n0": int(A[:, 2].sum()),
            "ort1": A[:, 1].sum() / A[:, 0].sum(), "ort0": A[:, 3].sum() / A[:, 2].sum(),
            "fark": fark, "ga_alt": np.percentile(fb, 2.5), "ga_ust": np.percentile(fb, 97.5),
            "se": se, "p_boot": min(p, 1.0), "p_z": float(p_z)}


def kume_logit(y, X: pd.DataFrame, gun) -> pd.DataFrame:
    """Gün kümeli standart hatalı lojistik regresyon; katsayı tablosu."""
    Xc = sm.add_constant(X.astype(float), has_constant="add")
    m = sm.Logit(np.asarray(y, float), Xc).fit(disp=0, cov_type="cluster",
                                               cov_kwds={"groups": pd.factorize(np.asarray(gun))[0]})
    return pd.DataFrame({"katsayi": m.params, "se": m.bse, "z": m.tvalues, "p": m.pvalues})


def holm(p: dict, alfa: float = 0.05) -> dict:
    """Holm düzeltmesi: {ad: p} → {ad: (düzeltilmiş p, reddedildi mi)}."""
    s = sorted(p.items(), key=lambda kv: kv[1])
    m, onceki, out = len(s), 0.0, {}
    for i, (k, v) in enumerate(s):
        adj = min(1.0, max(onceki, (m - i) * v))
        onceki = adj
        out[k] = (adj, adj < alfa)
    return out


def bh(p: pd.Series) -> pd.Series:
    """Benjamini-Hochberg q değerleri."""
    p = p.dropna().sort_values()
    m = len(p)
    q = (p * m / np.arange(1, m + 1))[::-1].cummin()[::-1].clip(upper=1)
    return q.reindex(p.index)


def kume_ort(f, gun, B: int = 2000, seed: int = 23) -> dict:
    """Tek örneklem ortalaması (ör. iki kural farkı) için gün kümeli bootstrap: GA ve çift/tek yönlü p."""
    df = pd.DataFrame({"f": np.asarray(f, float), "g": np.asarray(gun)}).dropna()
    s = df.groupby("g")["f"].agg(["sum", "size"]).to_numpy(float)
    rng = np.random.default_rng(seed)
    W = rng.multinomial(len(s), np.full(len(s), 1 / len(s)), size=B)
    fb = (W @ s[:, 0]) / (W @ s[:, 1])
    lo, hi = (np.sum(fb <= 0) + 1) / (B + 1), (np.sum(fb >= 0) + 1) / (B + 1)
    return {"n": len(df), "gun": len(s), "ort": df.f.mean(), "ga_alt": np.percentile(fb, 2.5),
            "ga_ust": np.percentile(fb, 97.5), "p_cift": min(1.0, 2 * min(lo, hi)), "p_pozitif": lo, "p_negatif": hi}
