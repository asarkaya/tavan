"""Deney E1 veri tablosu: ilk kilit dakikası ve karar noktalarındaki (t0+5/10/15/30/60 dk) özellikler.

Kullanım: python derin/kilit_olay.py <gecmis klasörü (*_Min.csv)> <olaylar.parquet> <tahminler.parquet>
                                     <kap_sembol.parquet> <çıktı.parquet> --tahmin-kod tahmin/kod
Zaman: çubuk etiketi dakikanın başı (10:00 = 10:00:00-10:00:59). τ = t0 + k anında bilinen çubuklar [t0, τ) aralığıdır.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BAS, SON = "2026-07-16", "2026-12-04"
ACILIS, SUREKLI_SON = 600, 1079          # 10:00, 17:59 (dakika)
KARAR = (5, 10, 15, 30, 60)
MALIYET = 0.0015


def oku_min(yol: Path) -> pd.DataFrame:
    d = pd.read_csv(yol, sep=";")
    d.columns = ["zaman", "o", "h", "l", "c", "v", "vw"]
    d["zaman"] = pd.to_datetime(d["zaman"])
    d["tarih"] = d["zaman"].dt.normalize()
    d["dk"] = d["zaman"].dt.hour * 60 + d["zaman"].dt.minute
    return d


def endeks_oku(yol: Path) -> tuple[dict, pd.Series]:
    e = oku_min(yol)
    gun = {}
    for t, x in e.groupby("tarih"):
        s = pd.Series(x["c"].to_numpy(), index=x["dk"].to_numpy())
        gun[t] = s.reindex(range(ACILIS - 1, 1100)).ffill()
    kap = e.groupby("tarih")["c"].last()
    return gun, kap.shift()          # önceki gün kapanışı


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gecmis", type=Path)
    ap.add_argument("olaylar", type=Path)
    ap.add_argument("tahminler", type=Path)
    ap.add_argument("kap", type=Path)
    ap.add_argument("cikti", type=Path)
    ap.add_argument("--tahmin-kod", type=Path, default=Path("tahmin/kod"))
    a = ap.parse_args()
    sys.path.insert(0, str(a.tahmin_kod))
    from model import olay_kumesi  # noqa: E402

    tum = pd.read_parquet(a.olaylar)
    tum = tum[(tum.tarih >= BAS) & (tum.tarih <= SON)]
    # 20 günlük ortalama TL hacim (bugün hariç): olaylar tablosundaki hacim20 = log1p(ortalama TL)
    ev = olay_kumesi(tum, "degdi")
    ev = ev.merge(pd.read_parquet(a.tahminler)[["sembol", "tarih", "p_lgb"]], on=["sembol", "tarih"], how="left")
    ev["adv_tl"] = np.expm1(ev["hacim20"])
    genis_gun = tum[tum.degdi & tum.tutarli][["sembol", "tarih", "tavan", "tavan_adim"]]   # genişlik için (açılışta tavan dahil)
    kap = pd.read_parquet(a.kap)
    kap_g = {s: g for s, g in kap.groupby("sembol")}
    xu_gun, xu_onceki = endeks_oku(a.gecmis / "XU100_Min.csv")

    satirlar, durum, say = [], {}, {"gun": 0, "ilk_gun": 0, "birim": 0, "kilit_yok": 0}
    evs = {s: g for s, g in ev.groupby("sembol")}
    gens = {s: g for s, g in genis_gun.groupby("sembol")}
    for s in sorted(set(evs) | set(gens)):
        yol = a.gecmis / f"{s}_Min.csv"
        if not yol.exists():
            continue
        m = oku_min(yol)
        ilk = m["tarih"].min()
        gruplar = {t: x for t, x in m.groupby("tarih")}
        # genişlik: tavana değen her gün için dakika dakika "son işlem tavanda" durumu
        for _, r in gens.get(s, pd.DataFrame()).iterrows():
            x = gruplar.get(r.tarih)
            if x is None or r.tarih == ilk:
                continue
            yari = 0.5 * r.tavan_adim
            if abs(x["h"].max() - r.tavan) > yari:
                continue
            st = pd.Series((x["c"] >= r.tavan - yari).to_numpy(), index=x["dk"].to_numpy())
            st = st[~st.index.duplicated(keep="last")].reindex(range(ACILIS, SUREKLI_SON + 1)).ffill().fillna(False)
            durum.setdefault(r.tarih, []).append(st.to_numpy(dtype=bool))
        for _, r in evs.get(s, pd.DataFrame()).iterrows():
            say["gun"] += 1
            x = gruplar.get(r.tarih)
            if x is None or r.tarih == ilk:
                say["ilk_gun"] += 1
                continue
            T, yari = r.tavan, 0.5 * r.tavan_adim
            if abs(x["h"].max() - T) > yari:
                say["birim"] += 1
                continue
            x = x.sort_values("dk")
            kilit = (x["l"] >= T - yari) & (x["h"] <= T + yari)
            sur = x[(x.dk >= ACILIS) & (x.dk <= SUREKLI_SON)]
            ks = sur[kilit.loc[sur.index]]
            if ks.empty:
                say["kilit_yok"] += 1
                continue
            t0 = int(ks["dk"].iloc[0])
            dk = x["dk"].to_numpy()
            tl = (x["v"] * x["vw"]).to_numpy()
            alt = (x["l"] < T - yari).to_numpy()
            once_tl = tl[(dk >= ACILIS) & (dk < t0)].sum()
            kk = kap_g.get(s)
            kz = kk["zaman"].to_numpy() if kk is not None else np.array([], dtype="datetime64[ns]")
            kdevre = kk[kk["konu"].str.contains("Devre Kesici", regex=False)]["zaman"].to_numpy() if kk is not None else kz
            gun0 = np.datetime64(r.tarih)
            devre_once = int(np.sum((kdevre >= gun0) & (kdevre < gun0 + np.timedelta64(t0, "m"))) > 0)
            xu = xu_gun.get(r.tarih)
            xo = xu_onceki.get(r.tarih, np.nan)
            ilk_boz = np.where(alt & (dk >= t0))[0]
            for k in KARAR:
                tau = t0 + k
                if tau > SUREKLI_SON:
                    break
                pen = (dk >= t0) & (dk < tau)
                if alt[pen].any():
                    break                      # τ'dan önce bozuldu: bu ve sonraki karar noktaları yok
                sonra = dk >= tau
                kilit_tl = tl[pen].sum()
                son5 = tl[(dk >= tau - 5) & (dk < tau)].sum()
                son15 = tl[(dk >= max(t0, tau - 15)) & (dk < tau)].sum()
                onceki = tl[(dk >= t0) & (dk < tau - 5)].sum()
                hiz = (son5 / 5) / (onceki / (k - 5)) if k > 5 and onceki > 0 else np.nan
                bar_tau = x[x.dk == tau]
                sat = float(bar_tau["vw"].iloc[0]) if len(bar_tau) else T
                sat_kotu = float(bar_tau["l"].iloc[0]) if len(bar_tau) else T
                bz = np.where(alt & sonra)[0]
                boz_vw = float(x["vw"].iloc[bz[0]]) if len(bz) else np.nan
                boz_c = float(x["c"].iloc[bz[0]]) if len(bz) else np.nan
                boz_l = float(x["l"].iloc[bz[0]]) if len(bz) else np.nan
                satirlar.append({
                    "sembol": s, "tarih": r.tarih, "k": k, "t0": t0, "tau": tau,
                    "y": int(r.y), "boz": int(1 - r.y), "boz_sonra_islem": int(alt[sonra].any()),
                    "R_tut": r.R * 100, "R_sat": (sat / T - 1 - MALIYET) * 100, "R_sat_kotu": (sat_kotu / T - 1 - MALIYET) * 100,
                    "R_boz": ((boz_vw / T - 1 - MALIYET) * 100) if len(bz) else r.R * 100,
                    "R_boz_kapanis": ((boz_c / T - 1 - MALIYET) * 100) if len(bz) else r.R * 100,
                    "R_boz_dusuk": ((boz_l / T - 1 - MALIYET) * 100) if len(bz) else r.R * 100,
                    "boz_dk": int(dk[bz[0]]) if len(bz) else -1,
                    "f_kilit_adv": kilit_tl / r.adv_tl, "f_son5_adv": son5 / r.adv_tl, "f_son15_adv": son15 / r.adv_tl,
                    "f_hiz": hiz, "f_bos": 1 - pen.sum() / k, "f_kilit_oncesi": kilit_tl / once_tl if once_tl > 0 else np.nan,
                    "f_once_adv": once_tl / r.adv_tl, "f_t0": t0 - ACILIS, "f_acg": r.open_g / r.baz - 1,
                    "f_xu_kilit": (xu.loc[tau - 1] / xu.loc[t0 - 1] - 1) if xu is not None else np.nan,
                    "f_xu_gun": (xu.loc[tau - 1] / xo - 1) if xu is not None else np.nan,
                    "f_dun_tavan": int(r.seri >= 1), "f_son20": r.tk20, "f_devre_once": devre_once,
                    "f_kap_kilitte": int(np.sum((kz >= gun0 + np.timedelta64(t0, "m")) & (kz < gun0 + np.timedelta64(tau, "m"))) > 0),
                    "p_lgb": r.p_lgb, "adv_tl": r.adv_tl, "ilk_boz_dk": int(dk[ilk_boz[0]]) if len(ilk_boz) else -1,
                })
    d = pd.DataFrame(satirlar)
    # genişlik: τ-1 dakikasında son işlemi tavanda olan hisse sayısı (kendisi hariç)
    gen = {t: np.sum(np.vstack(v), axis=0) for t, v in durum.items()}
    d["f_genislik"] = [gen[t][min(tau - 1, SUREKLI_SON) - ACILIS] - 1 if t in gen else np.nan for t, tau in zip(d.tarih, d.tau)]
    d.to_parquet(a.cikti, index=False)
    o = d[d.k == 5]
    print(say, f"→ karar satırı {len(d):,}, k=5'te olay {len(o):,}, bozulma {o.boz.mean():.3f}")
    print(d.groupby("k").agg(n=("boz", "size"), boz=("boz", "mean")).round(3).to_string())


if __name__ == "__main__":
    main()
