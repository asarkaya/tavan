"""Kayıt robotunun derinlik + işlem akışı verisinden her tavan kilidi için mikro özellikler.

Amaç: "tavan tutacak mı" hipotezlerini (kuyruk büyüklüğü, erime hızı, satış akışı, aracı kurum yoğunlaşması,
kilit saati, yaklaşma hızı, satış duvarı) her gün aynı tanımla ölçüp biriktirmek. Az veriyle karar VERİLMEZ;
bu dosya yalnız ölçer, test BIRIKMIS veriyle yapılır (bkz. tahmin/HIPOTEZLER.md).

Kullanım:
  python tahmin/mikro.py <gün klasörü> --gunluk data/gunluk.parquet --puan data/puanlar.csv --cikti mikro_olaylar.csv
--gunluk: tahmin/gunluk.py paneli (20 günlük hacim burada hesaplanır) ya da ozellikler.hazirla çıktısı.
Gün klasöründe derinlik*.csv / parca_*.csv ve islem_akisi.jsonl olmalı (C:\\TavanData\\<tarih>\\).
Zamanlar kayıt bilgisayarının saatinde (Europe/Berlin) yazılı; burada İstanbul saatine çevrilir.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

PC_TZ, BORSA_TZ = "Europe/Berlin", "Europe/Istanbul"
SEANS = ("10:00:00", "18:00:00")
EPS = 1e-6


def _istanbul(s: pd.Series) -> pd.Series:
    z = pd.to_datetime(s, format="%Y-%m-%d %H:%M:%S.%f", errors="coerce")
    return z.dt.tz_localize(PC_TZ, ambiguous="NaT", nonexistent="NaT").dt.tz_convert(BORSA_TZ).dt.tz_localize(None)


def derinlik_dosyalari(k: Path) -> list:
    return sorted({*k.glob("derinlik*.csv"), *k.glob("parca_*.csv")})


def oku_derinlik(k: Path, tavan: dict, chunksize: int = 3_000_000) -> pd.DataFrame:
    """Her (zaman, sembol) görüntüsü için: en iyi alış/satış, alış emir sayısı, satış duvarı (TL), toplam alış lotu."""
    parca = []
    for yol in derinlik_dosyalari(k):
        for d in pd.read_csv(yol, sep=";", dtype=str, on_bad_lines="skip", chunksize=chunksize):
            d = d[(d["zaman"] != "zaman") & d["sembol"].isin(tavan.keys())]
            if d.empty:
                continue
            for c in ("kademe", "fiyat", "lot", "emir"):
                d[c] = pd.to_numeric(d[c].str.replace(",", "."), errors="coerce")
            d["tl"] = d["fiyat"] * d["lot"]
            a = d[d.taraf == "A"]
            s = d[d.taraf == "S"]
            a1 = a[a.kademe == 1].groupby(["zaman", "sembol"]).agg(alis=("fiyat", "last"), alis_lot=("lot", "last"), alis_emir=("emir", "last"))
            s1 = s[s.kademe == 1].groupby(["zaman", "sembol"]).agg(satis=("fiyat", "last"), satis_lot=("lot", "last"))
            duvar = s.groupby(["zaman", "sembol"]).agg(duvar_tl=("tl", "sum"), satis_kademe=("kademe", "max"))
            ta = a.groupby(["zaman", "sembol"]).agg(alis_toplam_lot=("lot", "sum"))
            parca.append(a1.join([s1, duvar, ta], how="outer"))
    g = pd.concat(parca)
    g = g.groupby(level=[0, 1]).agg({"alis": "last", "alis_lot": "last", "alis_emir": "last", "satis": "last",
                                     "satis_lot": "last", "duvar_tl": "sum", "satis_kademe": "max", "alis_toplam_lot": "sum"})
    g = g.reset_index()
    g["zaman"] = _istanbul(g["zaman"])
    g = g.dropna(subset=["zaman"]).sort_values(["sembol", "zaman"]).reset_index(drop=True)
    g["tavan"] = g["sembol"].map(tavan)
    satis_bos = g["satis"].isna() | (g["satis_lot"].fillna(0) <= 0)
    g["kilit"] = satis_bos & (g["alis"] >= g["tavan"] - EPS)
    # robot bir hisseyi tavana %5 yaklaşınca kayda alır (seans öncesi 09:40'tan itibaren): hissenin ve günün ilk satırı
    g["hisse_kayit_basi"] = g.groupby("sembol")["zaman"].transform("min")
    g["gun_kayit_basi"] = g["zaman"].min()
    t = g["zaman"].dt.strftime("%H:%M:%S")
    return g[(t >= SEANS[0]) & (t < SEANS[1])].reset_index(drop=True)


def oku_tick(k: Path, semboller) -> pd.DataFrame:
    """islem_akisi.jsonl -> zaman, sembol, fiyat, adet, yon (1 alıcı, 2 satıcı yönlü), alan, satan."""
    satir = []
    with open(k / "islem_akisi.jsonl", encoding="utf-8", errors="replace") as f:
        for s in f:
            try:
                o = json.loads(s)
            except ValueError:
                continue
            d = o.get("d") or {}
            t = d.get("Transaction") or {}
            if not t or d.get("IsRefresh") or t.get("SymbolName") not in semboller:
                continue
            satir.append((o.get("t"), t.get("SymbolName"), t.get("TransactionPrice"), t.get("TransactionSize"),
                          t.get("BidAsk"), (d.get("Buyer") or {}).get("Name"), (d.get("Seller") or {}).get("Name")))
    x = pd.DataFrame(satir, columns=["zaman", "sembol", "fiyat", "adet", "yon", "alan", "satan"])
    x["zaman"] = _istanbul(x["zaman"])
    x = x.dropna(subset=["zaman", "fiyat"])
    x["adet"] = x["adet"].fillna(0).astype(float)
    x["yon"] = x["yon"].fillna(0).astype(int)
    return x.sort_values(["sembol", "zaman"]).reset_index(drop=True)


def _pay(seri: pd.Series, agirlik: pd.Series) -> tuple:
    """En büyük aracı kurumun payı ve HHI (lot ağırlıklı)."""
    if agirlik.sum() <= 0:
        return np.nan, np.nan
    p = agirlik.groupby(seri.fillna("?")).sum() / agirlik.sum()
    return float(p.max()), float((p ** 2).sum())


def kuyruk_dolumu(g: pd.DataFrame, tk: pd.DataFrame, t0, tavan: float, emir_lot: float) -> float:
    """t0'da tavandan verilen emir_lot'luk alış emrinin gün sonuna kadar dolan oranı (0-1).
    Fiyat-zaman önceliği: önümüzdeki lot = t0'daki tavan lotu. Tavandan işlem önce öndekileri tüketir;
    tavandaki lot işlemden fazla azalırsa fark iptal sayılır ve öndekilere orantılı düşülür (strateji.py ile aynı
    varsayım). Kilit bozulup en iyi alış tavanın altına inerse kalan emir dolmuş sayılır (bozulurken dolum)."""
    x = g[g.zaman >= t0]
    if x.empty:
        return np.nan
    on = float(x["alis_lot"].iloc[0]) if x["alis"].iloc[0] >= tavan - EPS else 0.0
    kalan, onceki_lot, son = emir_lot, on, t0
    tt = tk[(tk.zaman > t0) & (np.abs(tk.fiyat - tavan) < EPS)]
    for z, alis, lot in zip(x["zaman"].iloc[1:], x["alis"].iloc[1:], x["alis_lot"].iloc[1:]):
        if not (alis >= tavan - EPS):      # tavandaki alışlar süpürüldü: kalan emir de doldu
            return 1.0
        islem = float(tt.loc[(tt.zaman > son) & (tt.zaman <= z), "adet"].sum())
        tuket = min(islem, on)
        on -= tuket
        dolum = min(islem - tuket, kalan)
        kalan -= dolum
        beklenen = onceki_lot - islem
        iptal = max(beklenen - float(lot), 0.0)
        if iptal > 0 and beklenen > 0:
            on = max(on - iptal * on / beklenen, 0.0)
        onceki_lot, son = float(lot), z
        if kalan <= 0:
            return 1.0
    return 1 - kalan / emir_lot


def olaylar(g: pd.DataFrame, tk: pd.DataFrame, gun: pd.DataFrame, emir_tl: float) -> pd.DataFrame:
    satir = []
    for sembol, x in g.groupby("sembol"):
        x = x.reset_index(drop=True)
        if not x["kilit"].any():
            continue
        info = gun.loc[sembol]
        tavan = float(info["tavan"])
        t = tk[tk.sembol == sembol]
        grup = (x["kilit"] != x["kilit"].shift()).cumsum()
        donem = [(y["zaman"].iloc[0], y["zaman"].iloc[-1]) for _, y in x[x.kilit].groupby(grup[x.kilit])]
        t0 = donem[0][0]
        k0 = x[x.zaman == t0].iloc[0]
        tavanda = t[np.abs(t.fiyat - tavan) < EPS]
        ilk_tavan_islem = tavanda["zaman"].min() if len(tavanda) else pd.NaT

        def lot_at(dk):
            y = x[(x.zaman >= t0 + pd.Timedelta(minutes=dk))]
            if y.empty:
                return np.nan
            return float(y["alis_lot"].iloc[0]) if bool(y["kilit"].iloc[0]) else np.nan

        def satis_akisi(dk):
            y = tavanda[(tavanda.zaman >= t0) & (tavanda.zaman < t0 + pd.Timedelta(minutes=dk)) & (tavanda.yon == 2)]
            return y["adet"].sum()

        ilk_bozulma = next((b for a, b in donem if b < x["zaman"].iloc[-1]), None)
        sonrasi = x[x.zaman > donem[0][1]]
        ilk_kilit_sure = ((sonrasi["zaman"].iloc[0] if len(sonrasi) else x["zaman"].iloc[-1]) - t0).total_seconds() / 60
        # yaklaşma: son işlem fiyatı ilk kez tavana %1 kala seviyeyi geçtiği an ve o andaki satış duvarı
        yak = t[t.fiyat >= tavan * 0.99]
        t_yak = yak["zaman"].min() if len(yak) else pd.NaT
        duvar_yak = np.nan
        if pd.notna(t_yak):
            yy = x[x.zaman <= t_yak]
            duvar_yak = float(yy["duvar_tl"].iloc[-1]) if len(yy) and pd.notna(yy["duvar_tl"].iloc[-1]) else np.nan
        # aracı kurum yoğunlaşması (yalnız karar anına kadar bilinen pencerelerle)
        once = t[(t.zaman >= t0 - pd.Timedelta(minutes=5)) & (t.zaman <= t0) & (t.yon == 1)]
        alici_pay, alici_hhi = _pay(once["alan"], once["adet"])           # kilidi kuran alıcılar
        s5 = tavanda[(tavanda.zaman >= t0) & (tavanda.zaman < t0 + pd.Timedelta(minutes=5)) & (tavanda.yon == 2)]
        s15 = tavanda[(tavanda.zaman >= t0) & (tavanda.zaman < t0 + pd.Timedelta(minutes=15)) & (tavanda.yon == 2)]
        satici_pay5, satici_hhi5 = _pay(s5["satan"], s5["adet"])          # kuyruğa satanlar, ilk 5 dk
        satici_pay15, satici_hhi15 = _pay(s15["satan"], s15["adet"])
        gunluk_tl = max(np.expm1(float(info["hacim20"])), 1.0)
        acilista = (t0 - t0.normalize()) < pd.Timedelta(hours=10, minutes=1)
        # H8 (HIPOTEZLER.md, 6 Aralık): sürekli seanstaki ilk tavan işleminden (t_tv) itibaren tavan fiyatından gerçekleşen
        # bütün işlemlerde en çok alan kurumun lot payı; pencere sonundan önceki son işlem tavanda mı
        saat = tavanda["zaman"] - tavanda["zaman"].dt.normalize()
        tv_seans = tavanda[(saat >= pd.Timedelta(hours=10)) & (saat < pd.Timedelta(hours=18))]
        t_tv = tv_seans["zaman"].min() if len(tv_seans) else pd.NaT

        def alici_tavan(dk):
            if pd.isna(t_tv):
                return np.nan, np.nan, 0
            son = t_tv + pd.Timedelta(minutes=dk) if dk else t_tv.normalize() + pd.Timedelta(hours=18)
            w = tv_seans[(tv_seans.zaman >= t_tv) & (tv_seans.zaman < son)]
            pay, _ = _pay(w["alan"], w["adet"])
            onceki = t[t.zaman < son]
            hala = float(onceki["fiyat"].iloc[-1] >= tavan - EPS) if len(onceki) else np.nan
            return pay, hala, len(w)

        h8_pay5, h8_tavanda5, h8_n5 = alici_tavan(5)     # h8_n5: penceredeki işlem sayısı (tanı amaçlı; az işlemde pay
        h8_pay15, h8_tavanda15, _ = alici_tavan(15)      # mekanik olarak yükselir)
        h8_pay_gun, _, _ = alici_tavan(0)
        hisse_basi = x["hisse_kayit_basi"].iloc[0]
        q0 = float(k0["alis_lot"])
        emir_lot = emir_tl / tavan
        r = {
            "tarih": x["zaman"].iloc[0].date().isoformat(), "sembol": sembol, "tavan": tavan,
            "ilk_kilit": t0.strftime("%H:%M:%S"), "kilit_dk_10dan": (t0 - t0.normalize() - pd.Timedelta(hours=10)).total_seconds() / 60,
            "ilk_tavan_islem": ilk_tavan_islem.strftime("%H:%M:%S") if pd.notna(ilk_tavan_islem) else None,
            "kilit_sayisi": len(donem), "ilk_kilit_sure_dk": round(ilk_kilit_sure, 1),
            "kilitli_dk_toplam": round(sum((b - a).total_seconds() for a, b in donem) / 60, 1),
            "q0_lot": q0, "q0_tl": q0 * tavan, "q0_emir": k0["alis_emir"],
            "q0_ort_emir_tl": q0 * tavan / k0["alis_emir"] if k0["alis_emir"] else np.nan,
            "q0_gunluk_hacim_orani": q0 * tavan / gunluk_tl,
            "q1_q0": lot_at(1) / q0 if q0 else np.nan, "q5_q0": lot_at(5) / q0 if q0 else np.nan,
            "q15_q0": lot_at(15) / q0 if q0 else np.nan,
            "satis_akisi_5dk_q0": satis_akisi(5) / q0 if q0 else np.nan,
            "satis_akisi_15dk_q0": satis_akisi(15) / q0 if q0 else np.nan,
            "q_maks_tl": float(x.loc[x.kilit, "alis_lot"].max()) * tavan,
            "yaklasma_dk": (t0 - t_yak).total_seconds() / 60 if pd.notna(t_yak) else np.nan,
            "duvar_yak_tl": duvar_yak, "duvar_yak_gunluk": duvar_yak / gunluk_tl if pd.notna(duvar_yak) else np.nan,
            "alici_en_buyuk_pay_once5": alici_pay, "alici_hhi_once5": alici_hhi,
            "satici_en_buyuk_pay_5dk": satici_pay5, "satici_hhi_5dk": satici_hhi5,
            "satici_en_buyuk_pay_15dk": satici_pay15, "satici_hhi_15dk": satici_hhi15,
            "bozuldu_5dk": int(ilk_kilit_sure < 5 and len(donem) and donem[0][1] < x["zaman"].iloc[-1]),
            "bozuldu_15dk": int(ilk_kilit_sure < 15 and len(donem) and donem[0][1] < x["zaman"].iloc[-1]),
            "gunluk_tl_20": gunluk_tl, "puan_degme": info.get("puan", np.nan),
            "dolum_ilk_kilit": kuyruk_dolumu(x, t, t0, tavan, emir_lot),
            "dolum_ilk_kilit_250k": kuyruk_dolumu(x, t, t0, tavan, 250_000 / tavan),
            "kapanis_tavanda": int(info["y"]),
            "ertesi_acilis_getiri": float(info["R_acilis"]) if pd.notna(info.get("R_acilis")) else np.nan,
            "kayit_basi": x["zaman"].iloc[0].strftime("%H:%M:%S"),
            # HIPOTEZLER.md: açılışta kilit (10:01'den önce) ve sol sansür birincil testlere girmez. Sol sansür: robot o gün
            # geç başlamış (hissenin kaydı robotun ilk 2 dakikasında açılmış) ve ilk kilit kaydın ilk 2 dakikasında
            # (2 Aralık 16:29 gibi). Sonradan tavana %5 yaklaşıp hızla kilitlenen hisse sansürlü sayılmaz.
            "acilista_kilit": bool(acilista),
            "sol_sansur": bool(not acilista and (t0 - hisse_basi).total_seconds() < 120
                               and (hisse_basi - x["gun_kayit_basi"].iloc[0]).total_seconds() < 120),
            "acilis_tavanda": bool(info.get("acilis_tavanda", False)),
            "ilk_tavan_islem_seans": t_tv.strftime("%H:%M:%S") if pd.notna(t_tv) else None,
            "alici_en_buyuk_pay_tavan5": h8_pay5, "tavanda_5dk_islem": h8_tavanda5, "tavan5_islem_sayisi": h8_n5,
            "h8_pencere_seansta": float(pd.notna(t_tv) and (t_tv - t_tv.normalize()) <= pd.Timedelta(hours=17, minutes=55)),
            "alici_en_buyuk_pay_tavan15": h8_pay15, "tavanda_15dk_islem": h8_tavanda15,
            "alici_en_buyuk_pay_tavan_gun": h8_pay_gun,
        }
        satir.append(r)
    return pd.DataFrame(satir)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("klasor", type=Path)
    ap.add_argument("--gunluk", type=Path, required=True, help="tahmin/gunluk.py paneli ya da ozellikler.hazirla çıktısı (parquet)")
    ap.add_argument("--puan", type=Path, help="isteğe bağlı: tahmin/puanla.py çıktısı (puan_degme sütunu)")
    ap.add_argument("--emir-tl", type=float, default=50_000)
    ap.add_argument("--cikti", type=Path, required=True)
    a = ap.parse_args()
    tarih = pd.Timestamp(a.klasor.name)
    gun = tum = pd.read_parquet(a.gunluk)
    if "hacim20" not in gun:  # ham gunluk.py paneli: ozellikler.py ile aynı tanım (önceki 20 günün ort. TL hacmi)
        gun = gun.sort_values(["sembol", "tarih"])
        gun["hacim20"] = np.log1p(gun.groupby("sembol", sort=False)["hacim_tl"].transform(
            lambda s: s.shift().rolling(20, min_periods=5).mean()))
    gun = gun[gun.tarih == tarih].set_index("sembol")
    if gun.empty:
        raise SystemExit(f"{tarih.date()} günü --gunluk verisinde yok (Yahoo günlük verisi henüz inmemiş olabilir)")
    if "y" not in gun:
        gun["y"] = (gun["tavan_kapanis"] & gun["tutarli"].fillna(False)).astype(int)
    if "R_acilis" not in gun:
        gun["R_acilis"] = gun["e_open"] / gun["tavan_d"] - 1 - 0.0015
    if a.puan and a.puan.exists():
        p = pd.read_csv(a.puan, parse_dates=["tarih"])
        gun = gun.join(p[p.tarih == tarih].set_index("sembol")["puan_degme"].rename("puan"))
    adaylar = gun[gun["high_g"] >= gun["tavan"] * 0.95]
    tavan = adaylar["tavan"].to_dict()
    g = oku_derinlik(a.klasor, tavan)
    tk = oku_tick(a.klasor, set(tavan))
    o = olaylar(g, tk, gun, a.emir_tl)
    if a.cikti.exists():
        eski = pd.read_csv(a.cikti)
        o = pd.concat([eski[eski.tarih != tarih.date().isoformat()], o], ignore_index=True)
    # ertesi açılış, kayıt günü akşamı bilinmez: önceki günlerin boş kalan getirisini bugünkü panelden tamamla
    eksik = o["ertesi_acilis_getiri"].isna()
    if eksik.any() and {"e_open", "tavan_d"} <= set(tum.columns):
        r = (tum["e_open"] / tum["tavan_d"] - 1 - 0.0015).set_axis(
            pd.MultiIndex.from_arrays([tum["tarih"].dt.strftime("%Y-%m-%d"), tum["sembol"]]))
        r = r[~r.index.duplicated()]
        o.loc[eksik, "ertesi_acilis_getiri"] = r.reindex(pd.MultiIndex.from_arrays(
            [o.loc[eksik, "tarih"].astype(str), o.loc[eksik, "sembol"]])).to_numpy()
    o.to_csv(a.cikti, index=False)
    print(o[o.tarih == tarih.date().isoformat()].round(3).to_string())


if __name__ == "__main__":
    main()
