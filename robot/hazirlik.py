"""Canlı robot (TavanRobot.cs) için akşam hazırlığı: ertesi işlem gününün puan özellikleri ve modeller.

Günlük tutma puanının 46 özelliğinden yalnız 5'i o günün açılışına bağlı (acilis, acilis_mesafe, m_acilis_tavan,
m_xu100_acilis, m_xutum_acilis). Bu betik akşam diğer 41'ini ertesi gün için hesaplar ve iki LightGBM modelini
(puan_degme, puan_yak1) düz bir düğüm tablosuna çevirir. Robot 10:00'da açılış fiyatlarıyla eksik 5 özelliği
doldurup ağaçları kendisi değerlendirir; gün içinde buluta bağımlı değildir.

Çıktılar (klasöre):
  hazirlik_<tarih>.csv        sembol, onceki_kapanis, baz, tavan, adv_tl + özellikler (açılışa bağlı 5'i boş)
  hazirlik_<tarih>_bilgi.txt  anahtar;değer (tarih, eğitim sonu, özellik sırası, endeks önceki kapanışları ...)
  model_degme_<tarih>.csv     düğüm tablosu: agac;dugum;ozellik;esik;varsayilan_sol;eksik;sol;sag;deger
  model_yak1_<tarih>.csv

Kullanım:
  python robot/hazirlik.py --gunluk data/gunluk.parquet --endeks data/endeks.parquet --olaylar data/olaylar.parquet \\
      --tahmin-kod tahmin/kod --cikti cikti/ [--tarih 2026-12-07]
  Doğrulama (geçmiş bir gün için, o günün gerçek açılışlarıyla tam panel puanına karşı):
  python robot/hazirlik.py ... --dogrula 2026-12-04
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ACILIS_OZ = ["acilis", "acilis_mesafe", "m_acilis_tavan", "m_xu100_acilis", "m_xutum_acilis"]
# Borsa İstanbul tam gün tatilleri (hafta içine denk gelenler). Dini bayram tarihleri yaklaşık: her yıl kontrol et.
TATIL = {
    "2027-01-01", "2027-04-23", "2027-05-19", "2027-07-15", "2027-08-30", "2027-10-29",
    "2027-03-09", "2027-03-10", "2027-03-11",      # Ramazan Bayramı (yaklaşık)
    "2027-05-17", "2027-05-18",                     # Kurban Bayramı (yaklaşık)
}


def tatil_mi(d: date) -> bool:
    return d.weekday() >= 5 or d.isoformat() in TATIL


def sonraki_is_gunu(d: date) -> date:
    d = d + timedelta(days=1)
    while tatil_mi(d):
        d += timedelta(days=1)
    return d


def sentetik_gun(gun: pd.DataFrame, hedef: pd.Timestamp, M) -> pd.DataFrame:
    """Son işlem gününde işlem gören her hisse için hedef güne boş bir satır ekler (özellikler yalnız geçmişten)."""
    son = gun.tarih.max()
    s = gun[gun.tarih == son].copy()
    s = s[s.close_g.notna() & (s.close_g > 0)]
    y = pd.DataFrame({"sembol": s.sembol.values})
    y["tarih"] = hedef
    for c in ("open", "high", "low", "close", "volume", "open_g", "high_g", "low_g", "close_g", "getiri", "hacim_tl",
              "e_open", "e_close", "e_high"):
        y[c] = np.nan
    y["carpan"] = 1.0
    y["bolunme"] = 0 if gun["bolunme"].dtype.kind in "iub" else 0.0
    y["temettu"] = 0.0
    y["gun_no"] = int(gun.gun_no.max()) + 1
    y["onceki_ardisik"] = True
    y["baz"] = s.close_g.round(4).values
    y["tavan"] = M.tavan_fiyati(y["baz"])
    y["taban"] = M.taban_fiyati(y["baz"])
    if "tavan_adim" in gun:
        y["tavan_adim"] = M.adim(y["tavan"])
    for c in ("tutarli",):
        y[c] = True
    for c in ("degdi", "tavan_kapanis", "acilis_tavanda", "tum_gun_kilit", "taban_kapanis", "tabana_degdi"):
        y[c] = False
    y["tavan_d"] = y["tavan"]
    for c in ("e_ardisik", "e_tavan_kapanis", "e_tutarli"):
        y[c] = np.nan
    for c in gun.columns:
        if c not in y:
            y[c] = np.nan
    y = y[gun.columns]
    for c in gun.columns:
        if gun[c].dtype == bool:
            y[c] = y[c].fillna(False).astype(bool)
    return pd.concat([gun, y], ignore_index=True)


def model_tablo(booster) -> pd.DataFrame:
    """LightGBM modelini düğüm tablosuna çevirir. Yapraklarda ozellik=-1. Düğüm numaraları ağaç içinde 0'dan."""
    d = booster.dump_model()
    satir = []
    for ti, t in enumerate(d["tree_info"]):
        sayac = [0]

        def gez(n):
            i = sayac[0]
            sayac[0] += 1
            if "leaf_value" in n and "split_feature" not in n:
                satir.append([ti, i, -1, 0.0, 0, 0, -1, -1, float(n["leaf_value"])])
                return i
            assert n["decision_type"] == "<=", n["decision_type"]
            kayit = [ti, i, int(n["split_feature"]), float(n["threshold"]), int(bool(n["default_left"])),
                     {"None": 0, "Zero": 1, "NaN": 2}[n["missing_type"]], -1, -1, 0.0]
            satir.append(kayit)
            kayit[6] = gez(n["left_child"])
            kayit[7] = gez(n["right_child"])
            return i

        gez(t["tree_structure"])
    tab = pd.DataFrame(satir, columns=["agac", "dugum", "ozellik", "esik", "varsayilan_sol", "eksik", "sol", "sag", "deger"])
    return tab


def tablo_yaz(tab: pd.DataFrame, yol: Path):
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write(";".join(tab.columns) + "\n")
        for r in tab.itertuples(index=False):
            f.write(f"{r.agac};{r.dugum};{r.ozellik};{repr(float(r.esik))};{r.varsayilan_sol};{r.eksik};{r.sol};{r.sag};"
                    f"{repr(float(r.deger))}\n")


def agac_tahmin(tab: pd.DataFrame, X: np.ndarray) -> np.ndarray:
    """C# değerlendiricinin birebir Python karşılığı (LightGBM NumericalDecision kuralları)."""
    agaclar = []
    for _, t in tab.groupby("agac", sort=True):
        t = t.sort_values("dugum")
        agaclar.append((t.ozellik.to_numpy(), t.esik.to_numpy(), t.varsayilan_sol.to_numpy(), t.eksik.to_numpy(),
                        t.sol.to_numpy(), t.sag.to_numpy(), t.deger.to_numpy()))
    ham = np.zeros(len(X))
    for k in range(len(X)):
        x = X[k]
        s = 0.0
        for oz, es, vs, ek, sl, sg, dg in agaclar:
            i = 0
            while oz[i] >= 0:
                v = x[oz[i]]
                if np.isnan(v) and ek[i] != 2:
                    v = 0.0
                if (ek[i] == 1 and -1e-35 <= v <= 1e-35) or (ek[i] == 2 and np.isnan(v)):
                    i = sl[i] if vs[i] else sg[i]
                elif v <= es[i]:
                    i = sl[i]
                else:
                    i = sg[i]
            s += dg[i]
        ham[k] = s
    return 1 / (1 + np.exp(-ham))


def hazirla(gun, endeks, olaylar, hedef: pd.Timestamp, son: pd.Timestamp, M, O, P):
    """hedef gün için özellik tablosu (açılışa bağlı 5'i boş) ve son tarihine kadar eğitilmiş iki model."""
    gun = gun[gun.tarih <= son]
    endeks = endeks[endeks.index <= son]
    olaylar = olaylar[olaylar.tarih <= son]
    m_deg, m_yak = P.egit(olaylar, "degdi", son), P.egit(olaylar, "yak1", son)
    genis = sentetik_gun(gun, hedef, M)
    e2 = endeks.reindex(endeks.index.append(pd.DatetimeIndex([hedef])))
    panel = O.hazirla(genis, e2)
    x = panel[(panel.tarih == hedef) & panel.onceki_ardisik.fillna(False) & panel.baz.notna()].copy()
    x["k_tatil_oncesi"] = int((sonraki_is_gunu(hedef.date()) - hedef.date()).days > 3)
    # D+1 çıkışındaki likidite eşiği için 20 günlük ortalama TL hacim (robot.py ile aynı: kapanış × hacim)
    g = gun.sort_values(["sembol", "tarih"])
    g["tl"] = g.close * g.volume
    adv = g.groupby("sembol").tail(20).groupby("sembol").tl.mean()
    onceki = gun[gun.tarih == gun.tarih.max()].set_index("sembol").close_g
    x["onceki_kapanis"] = x.sembol.map(onceki)
    x["adv_tl"] = x.sembol.map(adv)
    for c in ACILIS_OZ:
        x[c] = np.nan
    return x, m_deg, m_yak, endeks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gunluk", type=Path, required=True)
    ap.add_argument("--endeks", type=Path, required=True)
    ap.add_argument("--olaylar", type=Path, required=True)
    ap.add_argument("--tahmin-kod", type=Path, default=Path("tahmin/kod"))
    ap.add_argument("--cikti", type=Path, required=True)
    ap.add_argument("--tarih", help="hazırlanacak işlem günü (varsayılan: verideki son günden sonraki iş günü)")
    ap.add_argument("--zorla", action="store_true", help="endeks/piyasa özelliği eksik olsa da hazırlığı yaz")
    ap.add_argument("--dogrula", help="geçmiş bir gün: o güne kadarki veriyle hazırla, gerçek açılışla puanla, karşılaştır")
    a = ap.parse_args()
    sys.path.insert(0, str(a.tahmin_kod))
    import gunluk as M  # noqa: E402
    import ozellikler as O  # noqa: E402
    import puanla as P  # noqa: E402

    gun = pd.read_parquet(a.gunluk)
    endeks = pd.read_parquet(a.endeks)
    olaylar = pd.read_parquet(a.olaylar)
    a.cikti.mkdir(parents=True, exist_ok=True)
    OZ = P.OZ

    if a.dogrula:
        hedef = pd.Timestamp(a.dogrula)
        son = gun[gun.tarih < hedef].tarih.max()
        x, m_deg, m_yak, _ = hazirla(gun, endeks, olaylar, hedef, son, M, O, P)
        # gerçek panel (tam veriyle) ve aynı modellerle referans puan
        panel = O.hazirla(gun[gun.tarih <= hedef], endeks[endeks.index <= hedef])
        ref = panel[(panel.tarih == hedef) & panel.onceki_ardisik.fillna(False) & panel.baz.notna()].set_index("sembol")
        x = x.set_index("sembol").loc[lambda d: d.index.isin(ref.index)]
        r = ref.loc[x.index]
        # robotun 10:00'da yapacağı: açılışa bağlı 5 özellik (gerçek açılışlardan)
        x["acilis"] = np.log(r.open_g / x.baz)
        x["acilis_mesafe"] = np.log(x.tavan / r.open_g)
        x["m_acilis_tavan"] = float(r.acilis_tavanda.sum()) / len(x)
        for ad in ("XU100", "XUTUM"):
            e = endeks.loc[:hedef]
            x[f"m_{ad.lower()}_acilis"] = np.log(e[f"{ad}_open"].iloc[-1] / e[f"{ad}_close"].iloc[-2])
        Xr = r[OZ].astype(float).replace([np.inf, -np.inf], np.nan)
        Xh = x[OZ].astype(float).replace([np.inf, -np.inf], np.nan)
        p_ref = m_deg.predict_proba(Xr)[:, 1]
        tab = model_tablo(m_deg.booster_)
        p_lgb_h = m_deg.predict_proba(Xh)[:, 1]
        p_agac_h = agac_tahmin(tab, Xh.to_numpy())
        print(f"{hedef.date()}: {len(x)} hisse, eğitim sonu {son.date()}, {tab.agac.nunique()} ağaç")
        print(f"  ağaç tablosu = LightGBM (aynı girdi): en büyük fark {np.abs(p_agac_h - p_lgb_h).max():.2e}")
        f = np.abs(p_lgb_h - p_ref)
        print(f"  hazırlık + açılış vs tam panel: ort. fark {f.mean():.4f}, en büyük {f.max():.4f}, "
              f">0,01 olan {int((f > 0.01).sum())} hisse")
        fark_oz = (Xh - Xr).abs()
        cok = fark_oz.columns[(fark_oz > 1e-9).any()]
        for c in cok:
            n = int((fark_oz[c] > 1e-9).sum())
            print(f"    özellik farkı: {c}: {n} hisse (örnek {fark_oz[c].idxmax()}: {Xh[c].max():.4g} / {Xr[c].max():.4g})")
        dg = r.degdi & ~r.acilis_tavanda
        print(f"  tavana değenler ({int(dg.sum())}): puan_degme hazırlık / panel")
        print(pd.DataFrame({"hazirlik": p_lgb_h[dg.values], "panel": p_ref[dg.values]}, index=x.index[dg.values]).round(4).to_string())
        return

    son = gun.tarih.max()
    # Endeks verisi hisselerle aynı güne kadar dolu olmalı; yoksa m_xu100_* gibi piyasa özellikleri tüm hisselerde
    # boş çıkar (24 Ara: Yahoo XU100 1d boş döndü). Bu durumda hazırlık yazılmaz, akşam görevi endeksi yeniden indirir.
    eksik = [k for k in ("XU100_close", "XUTUM_close")
             if k not in endeks.columns or son not in endeks.index or not np.isfinite(endeks.loc[son, k])]
    if eksik and not a.zorla:
        sys.exit(f"HATA: endeks verisi {son.date()} için eksik ({', '.join(eksik)}). veri_indir'i endeksler için yeniden "
                 f"çalıştır (Yahoo boş dönmüş olabilir); yine olmazsa --zorla ile yaz ve Ali'ye not düş.")
    hedef = pd.Timestamp(a.tarih) if a.tarih else pd.Timestamp(sonraki_is_gunu(son.date()))
    x, m_deg, m_yak, endeks_s = hazirla(gun, endeks, olaylar, hedef, son, M, O, P)
    # Piyasa geneli özellik (m_*) tüm hisselerde boşsa aynı sorun başka yoldan gelmiştir
    bos = [c for c in OZ if c.startswith("m_") and c not in ACILIS_OZ and x[c].isna().all()]
    if bos and not a.zorla:
        sys.exit(f"HATA: piyasa özellikleri tüm hisselerde boş: {', '.join(bos)}. Endeks/olay verisini yeniden indir; "
                 f"yine olmazsa --zorla ile yaz ve Ali'ye not düş.")
    t = hedef.strftime("%Y-%m-%d")
    kol = ["sembol", "onceki_kapanis", "baz", "tavan", "adv_tl"] + OZ
    out = x[kol].copy()
    with open(a.cikti / f"hazirlik_{t}.csv", "w", encoding="utf-8", newline="\n") as f:
        f.write(";".join(kol) + "\n")
        for r in out.itertuples(index=False):
            f.write(";".join([r[0]] + ["" if (v is None or (isinstance(v, float) and not np.isfinite(v))) else repr(float(v))
                                       for v in r[1:]]) + "\n")
    tablo_yaz(model_tablo(m_deg.booster_), a.cikti / f"model_degme_{t}.csv")
    tablo_yaz(model_tablo(m_yak.booster_), a.cikti / f"model_yak1_{t}.csv")
    bilgi = {
        "tarih": t, "egitim_sonu": son.strftime("%Y-%m-%d"), "hisse": len(out), "ozellikler": ",".join(OZ),
        "acilisa_bagli": ",".join(ACILIS_OZ),
        "xu100_onceki_kapanis": repr(float(endeks_s["XU100_close"].dropna().iloc[-1])),
        "xutum_onceki_kapanis": repr(float(endeks_s["XUTUM_close"].dropna().iloc[-1])),
        "olusturma": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    (a.cikti / f"hazirlik_{t}_bilgi.txt").write_text("".join(f"{k};{v}\n" for k, v in bilgi.items()), encoding="utf-8")
    print(f"{t} için hazırlık: {len(out)} hisse, eğitim sonu {son.date()} → {a.cikti}")


if __name__ == "__main__":
    main()
