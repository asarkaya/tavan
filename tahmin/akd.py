"""AKD para giriş-çıkışı (Matriks PGC arşivi) günlük tutma puanına bilgi katıyor mu?

Girdi: kayıt thread'inin çözdüğü /mnt/project-files/kayit/akd/para_giris_cikis.csv (sembol, tarih, pg5, pg10, pg15).
pgN = en çok net alan N aracı kurumun net alışı − en çok net satan N kurumun net satışı (TL). Bütün kurumların
net toplamı sıfır olduğu için pgN, ilk N alıcı ve ilk N satıcı dışındaki kurumların net akışının eksi işaretlisidir.
Arşiv 2004 - 14 Ağustos 2026; sonrası güncellenmemiş. pg10 tick verisiyle birebir tutmadığı için kullanılmaz.

Özellikler yalnız tavana değme gününden ÖNCEKİ günlerden (günlük toplam AKD gün içinde bilinmez):
  akd5_1   önceki gün pg5 / o günün TL hacmi
  akd5_1o  önceki gün pg5 / önceki 20 günün ortalama TL hacmi
  akd5_5   son 5 günün pg5 toplamı / son 5 günün TL hacmi (akd5_20: 20 gün)
  akd15_1, akd15_5   aynısı pg15 ile
Oranlar [-1, 1] aralığına kırpılır (|pgN| hacmi aşamaz; aşan birkaç gün hacim verisi uyuşmazlığı).

Karşılaştırma: aynı olaylarda (arşivin kapsadığı 2021-02 - 2026-08-14) yıllara göre ileriye dönük test, mevcut 45
özellik ile 45 + AKD. Fark için gün kümeli bootstrap (aynı günün olayları birlikte örneklenir). Ek: örnek dışı taban
puanının üstüne olabilirlik oranı testi, yalnız akd5_5 ile kontrol, tavanda kapananlarda değme günü AKD'si ile
ertesi açılış (gece tutma kararı).

Kullanım:
  python tahmin/akd.py --akd /mnt/project-files/kayit/akd/para_giris_cikis.csv --gunluk data/gunluk.parquet \
      --olaylar data/olaylar.parquet --cikti data/sonuc/akd
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from model import TEST_YILLARI, olay_kumesi, walk_forward
from ozellikler import OZELLIKLER

AKD_SON = "2026-08-14"
AKD = ["akd5_1", "akd5_1o", "akd5_5", "akd5_20", "akd15_1", "akd15_5"]
ESIKLER = {"degdi": (0.70, 0.75, 0.80), "yak1": (0.55, 0.60, 0.65)}


def akd_ozellikleri(akd: pd.DataFrame, gunluk: pd.DataFrame) -> pd.DataFrame:
    p = gunluk[["sembol", "tarih", "hacim_tl"]].merge(akd[["sembol", "tarih", "pg5", "pg15"]], on=["sembol", "tarih"], how="left")
    p = p.sort_values(["sembol", "tarih"]).reset_index(drop=True)
    g = p.groupby("sembol", sort=False)
    h = p["hacim_tl"].where(p["hacim_tl"] > 0)
    hg = h.groupby(p["sembol"])

    def oran(kol, n):
        pay = g[kol].transform(lambda s: s.rolling(n, min_periods=max(1, n // 2)).sum())
        payda = hg.transform(lambda s: s.rolling(n, min_periods=max(1, n // 2)).sum())
        return pay / payda

    f = p[["sembol", "tarih"]].copy()
    f["akd5_1"] = p["pg5"] / h
    f["akd5_1o"] = p["pg5"] / hg.transform(lambda s: s.rolling(20, min_periods=5).mean())
    f["akd5_5"], f["akd5_20"] = oran("pg5", 5), oran("pg5", 20)
    f["akd15_1"] = p["pg15"] / h
    f["akd15_5"] = oran("pg15", 5)
    f[AKD] = f[AKD].clip(-1, 1)
    f[AKD] = f.groupby("sembol", sort=False)[AKD].shift(1)       # yalnız önceki günler
    f.loc[f["tarih"] > pd.Timestamp(AKD_SON), AKD] = np.nan     # arşiv sonrası değer yok (canlıda GetAkdSummary)
    return f


def tek_degiskenli(d: pd.DataFrame) -> pd.DataFrame:
    x = d[d["akd5_1"].notna()].copy()
    satir = []
    for kol in AKD:
        x["dilim"] = pd.qcut(x[kol].rank(method="first"), 5, labels=[1, 2, 3, 4, 5])
        for q, z in x.groupby("dilim", observed=True):
            satir.append({"ozellik": kol, "dilim": int(q), "olay": len(z), "alt": z[kol].min(), "ust": z[kol].max(),
                          "tutma_%": 100 * z["y"].mean(), "R_%": 100 * z["R"].mean()})
    x["isaret"] = np.where(x["akd5_1"] > 0, "dun_pg5>0", "dun_pg5<=0")
    x["dun_tavan"] = np.where(x["seri"] >= 1, "dun_tavan", "dun_tavan_degil")
    for (a, b), z in x.groupby(["dun_tavan", "isaret"]):
        satir.append({"ozellik": "akd5_1 işareti", "dilim": f"{a} / {b}", "olay": len(z),
                      "tutma_%": 100 * z["y"].mean(), "R_%": 100 * z["R"].mean()})
    return pd.DataFrame(satir)


def _auc_farki_bootstrap(t: pd.DataFrame, a: str, b: str, n: int = 1000, tohum: int = 7) -> dict:
    """Gün kümeli bootstrap: AUC(b) - AUC(a)."""
    gunler = t["tarih"].values
    tekil, ters = np.unique(gunler, return_inverse=True)
    sira = np.argsort(ters, kind="stable")
    sinir = np.r_[0, np.cumsum(np.bincount(ters))]
    y, pa, pb = t["y"].values, t[a].values, t[b].values
    rng = np.random.default_rng(tohum)
    fark = []
    for _ in range(n):
        sec = rng.integers(0, len(tekil), len(tekil))
        idx = np.concatenate([sira[sinir[k]:sinir[k + 1]] for k in sec])
        fark.append(roc_auc_score(y[idx], pb[idx]) - roc_auc_score(y[idx], pa[idx]))
    fark = np.array(fark)
    return {"fark": float(roc_auc_score(y, pb) - roc_auc_score(y, pa)),
            "ci95_alt": float(np.quantile(fark, 0.025)), "ci95_ust": float(np.quantile(fark, 0.975)),
            "p_fark_0_alti": float((fark <= 0).mean())}


def ek_bilgi_testi(t: pd.DataFrame, ozellik: list) -> dict:
    """Örnek dışı taban puanının (logit) üstüne AKD özellikleri: olabilirlik oranı testi. AKD katsayıları test
    yıllarında kestirildiği için iyimser bir üst sınırdır; örnek dışı kazanç walk-forward AUC farkındadır."""
    x = t.dropna(subset=ozellik + ["p_taban"])
    z = np.log(x["p_taban"] / (1 - x["p_taban"])).to_numpy().reshape(-1, 1)
    a = x[ozellik].to_numpy()
    a = (a - a.mean(axis=0)) / a.std(axis=0)

    def ll(X):
        m = LogisticRegression(C=1e6, max_iter=5000).fit(X, x["y"])
        p = m.predict_proba(X)[:, 1]
        return float(np.sum(x["y"] * np.log(p) + (1 - x["y"]) * np.log(1 - p))), m

    l0, _ = ll(z)
    l1, m1 = ll(np.hstack([z, a]))
    lr = 2 * (l1 - l0)
    return {"olay": int(len(x)), "LR": lr, "p": float(chi2.sf(lr, len(ozellik))),
            "katsayi_std_basina": dict(zip(ozellik, np.round(m1.coef_[0][1:], 3).tolist()))}


def gece(o: pd.DataFrame, akd: pd.DataFrame, gunluk: pd.DataFrame) -> pd.DataFrame:
    """Tavanda kapananlarda değme gününün AKD'si (kapanışta bilinir) ertesi açılışı ayırıyor mu? Kapanışta satmak
    yerine geceyi tutmanın mantıklı olmadığı bir grup var mı (ertesi açılış ortalaması sıfıra yakın ya da eksi)?"""
    d = olay_kumesi(o, "degdi")
    a = akd.merge(gunluk, on=["sembol", "tarih"])
    a["pg5_hacim"] = (a["pg5"] / a["hacim_tl"].where(a["hacim_tl"] > 0)).clip(-1, 1)
    h = d[(d["y"] == 1) & (d["tarih"] <= pd.Timestamp(AKD_SON))].merge(a[["sembol", "tarih", "pg5_hacim"]], on=["sembol", "tarih"])
    h["dilim"] = pd.qcut(h["pg5_hacim"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5])
    r = h.groupby("dilim", observed=True).agg(olay=("R", "size"), alt=("pg5_hacim", "min"), ust=("pg5_hacim", "max"),
                                              R_ort=("R", "mean"), kazanc=("R", lambda s: (s > 0).mean()))
    r[["R_ort", "kazanc"]] *= 100
    yil = h.groupby(["yil", "dilim"], observed=True)["R"].mean().unstack() * 100
    r["en_kotu_yil_R"] = yil.min()
    r["Q5_ustu_Q1_yil"] = int((yil[5] > yil[1]).sum())
    return r.reset_index()


def karsilastir(o: pd.DataFrame, f: pd.DataFrame, tur: str, akd_ozellik: list = AKD) -> dict:
    d = olay_kumesi(o, tur).merge(f, on=["sembol", "tarih"], how="left")
    d = d[d["tarih"] <= pd.Timestamp(AKD_SON)].copy()
    taban = [c for c in OZELLIKLER if c != "acilis_tavanda_i"]
    d[taban + AKD] = d[taban + AKD].replace([np.inf, -np.inf], np.nan)
    t0 = walk_forward(d, taban)
    t1 = walk_forward(d, taban + akd_ozellik)
    onem = t1.attrs.pop("onem")
    t0.attrs.clear()
    t = t0[["tarih", "sembol", "yil", "y", "R", "acilis", "seri"] + AKD].copy()
    t["p_taban"], t["p_akd"] = t0["p_lgb"], t1["p_lgb"]
    t["p_taban_log"], t["p_akd_log"] = t0["p_log"], t1["p_log"]
    t = t[t["yil"].isin(TEST_YILLARI)].dropna(subset=["p_taban", "p_akd"])
    yillik = t.groupby("yil").apply(lambda z: pd.Series({
        "olay": len(z), "AUC_taban": roc_auc_score(z.y, z.p_taban), "AUC_akd": roc_auc_score(z.y, z.p_akd),
        "AUC_taban_log": roc_auc_score(z.y, z.p_taban_log), "AUC_akd_log": roc_auc_score(z.y, z.p_akd_log)}),
        include_groups=False)
    yillik["fark"] = yillik["AUC_akd"] - yillik["AUC_taban"]
    esik = []
    acilis2 = np.expm1(t["acilis"]) > 0.02
    for model in ("p_taban", "p_akd"):
        for e in ESIKLER[tur]:
            for ad, filtre in (("", t[model] >= e), (" ve açılış>%2", (t[model] >= e) & acilis2)):
                z = t[filtre]
                yl = z.groupby("yil")["R"].mean() * 100
                esik.append({"model": model, "secim": f"puan>={e}{ad}", "yilda_islem": len(z) / t["yil"].nunique(),
                             "tutma_%": 100 * z["y"].mean(), "R_%": 100 * z["R"].mean(),
                             "en_kotu_yil_R_%": yl.min(), "zararli_yil": int((yl < 0).sum())})
    pay = (onem.div(onem.sum()) * 100).mean(axis=1)
    genel = {"tur": tur, "olay": int(len(t)), "donem": f"{t.tarih.min():%Y-%m-%d} - {t.tarih.max():%Y-%m-%d}",
             "akd_dolu_%": float(100 * t["akd5_1"].notna().mean()),
             "AUC_taban": float(roc_auc_score(t.y, t.p_taban)), "AUC_akd": float(roc_auc_score(t.y, t.p_akd)),
             "AUC_taban_log": float(roc_auc_score(t.y, t.p_taban_log)), "AUC_akd_log": float(roc_auc_score(t.y, t.p_akd_log)),
             "bootstrap_lgb": _auc_farki_bootstrap(t, "p_taban", "p_akd"),
             "bootstrap_log": _auc_farki_bootstrap(t, "p_taban_log", "p_akd_log"),
             "akd_onem_payi_%": float(pay[akd_ozellik].sum()), "akd_onem": pay[akd_ozellik].round(2).to_dict(),
             "puan_korelasyonu": float(t["p_taban"].corr(t["p_akd"])),
             "ek_bilgi_testi": ek_bilgi_testi(t, akd_ozellik)}
    return {"genel": genel, "yillik": yillik, "esik": pd.DataFrame(esik), "tahmin": t}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--akd", type=Path, required=True)
    ap.add_argument("--gunluk", type=Path, required=True)
    ap.add_argument("--olaylar", type=Path, required=True)
    ap.add_argument("--cikti", type=Path, required=True)
    ap.add_argument("--olay", nargs="+", default=["degdi", "yak1"])
    a = ap.parse_args()
    a.cikti.mkdir(parents=True, exist_ok=True)
    akd = pd.read_csv(a.akd, parse_dates=["tarih"])
    gunluk = pd.read_parquet(a.gunluk, columns=["sembol", "tarih", "hacim_tl"])
    f = akd_ozellikleri(akd, gunluk)
    o = pd.read_parquet(a.olaylar)
    d = olay_kumesi(o, "degdi").merge(f, on=["sembol", "tarih"], how="left")
    d = d[d["tarih"] <= pd.Timestamp(AKD_SON)]
    tek_degiskenli(d).round(4).to_csv(a.cikti / "tek_degiskenli.csv", index=False)
    taban = [c for c in OZELLIKLER if c != "acilis_tavanda_i"]
    kor = d[taban + AKD].replace([np.inf, -np.inf], np.nan).corr(method="spearman")[AKD].drop(AKD)
    kor.abs().max().round(3).to_csv(a.cikti / "en_yuksek_korelasyon.csv", header=["mutlak_spearman"])
    ozet = {}
    for tur in a.olay:
        s = karsilastir(o, f, tur)
        ozet[tur] = s["genel"]
        s["yillik"].round(4).to_csv(a.cikti / f"{tur}_yillik.csv")
        s["esik"].round(3).to_csv(a.cikti / f"{tur}_esik.csv", index=False)
        print(json.dumps(s["genel"], ensure_ascii=False, indent=1))
        print(s["yillik"].round(4).to_string())
        print(s["esik"].round(2).to_string(index=False))
    # tek değişken: test yıllarında en güçlü görünen akd5_5 (seçim test verisinden: yalnız sağlamlık kontrolü)
    s = karsilastir(o, f, "degdi", ["akd5_5"])
    ozet["degdi_yalniz_akd5_5"] = {k: s["genel"][k] for k in ("AUC_taban", "AUC_akd", "bootstrap_lgb", "bootstrap_log")}
    print(json.dumps(ozet["degdi_yalniz_akd5_5"], ensure_ascii=False, indent=1))
    g = gece(o, akd, gunluk)
    g.round(3).to_csv(a.cikti / "gece_tutma.csv", index=False)
    print(g.round(3).to_string(index=False))
    (a.cikti / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1))
    print(kor.abs().idxmax().to_dict(), kor.abs().max().round(3).to_dict())


if __name__ == "__main__":
    main()
