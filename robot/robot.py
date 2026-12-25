"""Tavan robotu, kâğıt üstü (emir GÖNDERMEZ). Kurallar: robot/KURALLAR.md.

Her akşam: (1) günün simülatör işlemlerinden (kayit/strateji.py, puan filtreli iki temel kural) robotun gireceği
pozisyonları kural kitabındaki filtreler ve risk sınırlarıyla seçer, (2) önceki günlerden açık kalan pozisyonları
Yahoo fiyatlarıyla yeni çıkış kurallarına göre kapatır, (3) defteri ve günlük raporu yazar.

Kullanım:
  python robot/robot.py --tarih 2026-12-04 --strateji /mnt/project-files/strateji/2026-12-04/strateji_islemler.csv \
      --kayit /mnt/user-data/uploads/TavanData/2026-12-04 --kayit-kod /mnt/project-files/kayit \
      --klasor /mnt/project-files/robot/kagit
  --strateji verilmezse yalnız açık pozisyonlar güncellenir. --kayit (islem_akisi.jsonl) yoksa ani sıçrama
  filtresi uygulanamaz ve raporda belirtilir.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests

AYAR = {
    "kural_erken": "erken u1 h0.3 d5000k|yok P0.6",   # simülatörde puan_yak1 ≥ 0,60 filtreli erken giriş
    "kural_kuyruk": "kilit0s|yok P0.75",               # simülatörde puan_degme ≥ 0,75 filtreli kilit girişi
    "min_acilis": 0.02,             # gün içi açılış / baz − 1
    "tavanda_acani_al": False,      # tavanda açan hisseler bütün kanıtların dışında (tahmin/model.py olay_kumesi)
    "ani_sicrama_filtre": False,    # yalnız kaydedilir: açılış > %2 adaylarda etkisi küçük (bkz. KURALLAR.md)
    "likidite_tl": 30e6,            # 20 günlük ort. TL hacim: üstündeyse D+1 10:00-10:30 satış, altındaysa açılış
    "satis_saati": "10:25",         # Yahoo 5 dk çubuğu (10:25-10:30) kapanışı = 10:30 fiyatı
    "gunluk_maks": 8,
    "acik_maks": 12,
    "maliyet_taraf": 0.00075,       # alış ve satışta ayrı ayrı (gidiş-dönüş %0,15)
}
ILERI_BAS = "2026-12-07"   # kurallar 6 Aralık'ta donduruldu; öncesindeki girişler geriye dönük deneme
TZ = "Europe/Istanbul"
_SINIR = np.array([20, 50, 100, 250, 500, 1000, 2500], dtype=float)
_ADIM = np.array([0.01, 0.02, 0.05, 0.10, 0.25, 0.50, 1.00, 2.50])
KOLON = ["id", "tarih", "bacak", "sembol", "giris_saat", "giris_fiyat", "lot", "giris_tl", "tavan", "acilis_yuzde",
         "adv_tl", "kapanista_kilitli", "durum", "cikis_tarih", "cikis_fiyat", "cikis_nedeni", "cikis_tl", "maliyet_tl",
         "sonuc_tl", "getiri_yuzde", "not"]


def adim(p: float) -> float:
    return float(_ADIM[np.searchsorted(_SINIR, p, side="right")])


def tavan_fiyati(baz: float) -> float:
    ham = baz * 1.10
    t = adim(ham)
    return round(np.floor(ham / t + 1e-4) * t, 4)


# ------------------------------------------------------------------ Yahoo

_OTURUM = requests.Session()
_OTURUM.headers["User-Agent"] = "Mozilla/5.0"
_ONBELLEK: dict = {}


def _grafik(sembol: str, aralik: str, bas: date, son: date) -> dict | None:
    anahtar = (sembol, aralik, bas, son)
    if anahtar in _ONBELLEK:
        return _ONBELLEK[anahtar]
    p1 = int(datetime(bas.year, bas.month, bas.day).timestamp()) - 6 * 3600
    p2 = int(datetime(son.year, son.month, son.day).timestamp()) + 30 * 3600
    for deneme in range(5):
        try:
            r = _OTURUM.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sembol}.IS", timeout=30,
                            params={"period1": p1, "period2": p2, "interval": aralik, "events": "div,splits"})
        except requests.RequestException:
            time.sleep(2 * (deneme + 1))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(5 * (deneme + 1))
            continue
        j = r.json().get("chart", {}).get("result") if r.ok else None
        _ONBELLEK[anahtar] = j[0] if j else None
        return _ONBELLEK[anahtar]
    return None


def gunluk(sembol: str, bas: date, son: date) -> pd.DataFrame:
    """Günlük çubuklar (tarih, open, high, low, close, volume, temettu); fiyatlar Yahoo'nun bölünme düzeltmeli hali."""
    j = _grafik(sembol, "1d", bas, son)
    if not j or not j.get("timestamp"):
        return pd.DataFrame()
    q = j["indicators"]["quote"][0]
    d = pd.DataFrame({"tarih": pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert(TZ).tz_localize(None).normalize(),
                      "open": q.get("open"), "high": q.get("high"), "low": q.get("low"), "close": q.get("close"),
                      "volume": q.get("volume")}).dropna(subset=["open", "close"])
    d["temettu"] = 0.0
    for v in ((j.get("events") or {}).get("dividends") or {}).values():
        g = pd.Timestamp(v["date"], unit="s", tz="UTC").tz_convert(TZ).tz_localize(None).normalize()
        d.loc[d.tarih == g, "temettu"] += float(v["amount"])
    return d.drop_duplicates("tarih", keep="last").sort_values("tarih").reset_index(drop=True)


def fiyat_saatte(sembol: str, gun: pd.Timestamp, saat: str) -> float | None:
    """O günün 5 dk çubuklarından `saat` çubuğunun (ya da öncesindeki son çubuğun) kapanışı."""
    j = _grafik(sembol, "5m", gun.date(), gun.date())
    if not j or not j.get("timestamp"):
        return None
    q = j["indicators"]["quote"][0]
    d = pd.DataFrame({"zaman": pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert(TZ).tz_localize(None),
                      "close": q.get("close")}).dropna()
    d = d[(d.zaman.dt.normalize() == gun) & (d.zaman.dt.strftime("%H:%M") <= saat) & (d.zaman.dt.strftime("%H:%M") >= "09:55")]
    return float(d.close.iloc[-1]) if len(d) else None


# ------------------------------------------------------------------ giriş seçimi

def ani_sicrama(tick: pd.DataFrame | None, sembol: str, tavan: float) -> bool | None:
    """Tavana, tavanın %3 altından aynı dakika içinde mi gelindi (1 dk geçmiş analizindeki hiz3 = 0 tanımı)?
    Kayıt hisseyi tavana %5 yaklaşınca başlattığı için %97 eşiğinin geçildiği an kayıtta olur. Bilinmiyorsa None."""
    if tick is None or tick.empty:
        return None
    t = tick[tick.sembol == sembol]
    yari = 0.5 * adim(tavan)
    deg = t[t.fiyat >= tavan - yari]
    yak = t[t.fiyat >= 0.97 * tavan - yari]
    if deg.empty or yak.empty:
        return None
    t3 = yak.zaman.iloc[0].floor("min")
    if t3 <= tick.zaman.min().floor("min") + pd.Timedelta(minutes=1):
        return None  # kayıt bu hisse %97'yi geçtikten sonra başlamış olabilir
    return bool(deg.zaman.iloc[0].floor("min") == t3)


def gun_bilgisi(sembol: str, gun: pd.Timestamp) -> dict:
    d = gunluk(sembol, (gun - timedelta(days=45)).date(), gun.date())
    if d.empty or (d.tarih == gun).sum() == 0:
        return {}
    i = int(np.where(d.tarih == gun)[0][0])
    if i == 0:
        return {}
    once = d.iloc[max(0, i - 20):i]
    baz = float(d.close.iloc[i - 1] - d.temettu.iloc[i])
    tv = tavan_fiyati(baz)
    return {"acilis_yuzde": (float(d.open.iloc[i]) / baz - 1) * 100, "adv_tl": float((once.close * once.volume).mean()),
            "kapanis": float(d.close.iloc[i]), "tavanda_acti": bool(d.open.iloc[i] >= tv - 0.5 * adim(tv))}


def secim(islem: pd.DataFrame, gun: pd.Timestamp, tick, acik_sayi: int) -> tuple[list, list]:
    yeni, elenen = [], []
    for bacak, kural in (("erken", AYAR["kural_erken"]), ("kuyruk", AYAR["kural_kuyruk"])):
        for _, r in islem[islem.kural == kural].iterrows():
            rec = {"bacak": bacak, "sembol": r.sembol, "giris_saat": r.giris, "tavan": r.tavan}
            if not (r.alinan_lot > 0):
                elenen.append({**rec, "neden": "emir dolmadı (simülatör)"})
                continue
            rec.update(giris_fiyat=float(r.ort_maliyet), lot=int(r.alinan_lot), giris_tl=float(r.giris_tl),
                       kapanista_kilitli=bool(r.kapanista_kilitli), kapanis_kayit=float(r.kapanis))
            yeni.append(rec)
    yeni.sort(key=lambda x: x["giris_saat"])
    secilen, goruldu = [], set()
    for rec in yeni:
        if rec["sembol"] in goruldu:
            elenen.append({**rec, "neden": "aynı hissede günde tek pozisyon"})
            continue
        b = gun_bilgisi(rec["sembol"], gun)
        if not b:
            elenen.append({**rec, "neden": "Yahoo günlük verisi yok"})
            continue
        rec.update(acilis_yuzde=b["acilis_yuzde"], adv_tl=b["adv_tl"], kapanis=b["kapanis"])
        if b["tavanda_acti"] and not AYAR["tavanda_acani_al"]:
            elenen.append({**rec, "neden": "tavanda açtı (kanıt dışı)"})
            continue
        if b["acilis_yuzde"] <= AYAR["min_acilis"] * 100:
            elenen.append({**rec, "neden": f"açılış %{b['acilis_yuzde']:.1f} ≤ %{AYAR['min_acilis'] * 100:.0f}"})
            continue
        if rec["bacak"] == "kuyruk":
            sc = ani_sicrama(tick, rec["sembol"], rec["tavan"])
            rec["not"] = {None: "ani sıçrama bilinmiyor", True: "ani sıçrama", False: ""}[sc]
            if sc and AYAR["ani_sicrama_filtre"]:
                elenen.append({**rec, "neden": "ani sıçrama (aynı dakikada tavanın %3 altından)"})
                continue
        if len(secilen) >= AYAR["gunluk_maks"]:
            elenen.append({**rec, "neden": f"günlük en fazla {AYAR['gunluk_maks']} pozisyon"})
            continue
        if acik_sayi + len(secilen) >= AYAR["acik_maks"]:
            elenen.append({**rec, "neden": f"aynı anda en fazla {AYAR['acik_maks']} açık pozisyon"})
            continue
        goruldu.add(rec["sembol"])
        secilen.append(rec)
    return secilen, elenen


# ------------------------------------------------------------------ çıkışlar

def kapat(p: dict, tarih: pd.Timestamp, fiyat: float, neden: str) -> dict:
    cikis_tl = fiyat * p["lot"]
    maliyet = AYAR["maliyet_taraf"] * (p["giris_tl"] + cikis_tl)
    sonuc = cikis_tl - p["giris_tl"] - maliyet
    p.update(durum="kapandı", cikis_tarih=tarih.strftime("%Y-%m-%d"), cikis_fiyat=round(fiyat, 4), cikis_nedeni=neden,
             cikis_tl=round(cikis_tl, 2), maliyet_tl=round(maliyet, 2), sonuc_tl=round(sonuc, 2),
             getiri_yuzde=round(sonuc / p["giris_tl"] * 100, 3))
    return p


def guncelle(p: dict, bugun: pd.Timestamp) -> dict:
    """Açık pozisyonu bugüne kadarki verilerle ilerletir (KURALLAR.md bölüm 3)."""
    d0 = pd.Timestamp(p["tarih"])
    g = gunluk(p["sembol"], (d0 - timedelta(days=5)).date(), (bugun + timedelta(days=1)).date())
    g = g[g.tarih <= bugun]
    if g.empty or (g.tarih == d0).sum() == 0:
        p["not"] = "Yahoo verisi yok"
        return p
    i = int(np.where(g.tarih == d0)[0][0])
    sonra = g.iloc[i + 1:]
    if p["durum"] == "açık: D+1 bekliyor":
        if sonra.empty:
            return p
        d1 = sonra.iloc[0]
        baz1 = float(g.close.iloc[i]) - float(d1.temettu)
        tv1 = tavan_fiyati(baz1)
        yari = 0.5 * adim(tv1)
        if d1.open >= tv1 - yari:
            if d1.close >= tv1 - yari:
                p["durum"] = "açık: D+2 bekliyor"
                p["not"] = f"D+1 ({d1.tarih:%d.%m}) tavanda açtı ve kapandı, D+2 açılışında satılacak"
                if len(sonra) >= 2:
                    return kapat(p, sonra.iloc[1].tarih, float(sonra.iloc[1].open), "D+1 tavanda açıp kapandı → D+2 açılış")
                return p
            return kapat(p, d1.tarih, float(d1.close), "D+1 tavanda açtı, bozuldu → D+1 kapanış seansı")
        if p.get("adv_tl", 0) >= AYAR["likidite_tl"]:
            f = fiyat_saatte(p["sembol"], d1.tarih, AYAR["satis_saati"])
            if f is not None:
                return kapat(p, d1.tarih, f, "D+1 10:00-10:30 satış (likit)")
            p["not"] = "10:30 fiyatı yok, açılış kullanıldı"
        return kapat(p, d1.tarih, float(d1.open), "D+1 açılış seansı (az likit)" if p.get("adv_tl", 0) < AYAR["likidite_tl"]
                     else "D+1 açılış seansı (10:30 fiyatı yok)")
    if p["durum"] == "açık: D+2 bekliyor" and len(sonra) >= 2:
        return kapat(p, sonra.iloc[1].tarih, float(sonra.iloc[1].open), "D+1 tavanda açıp kapandı → D+2 açılış")
    return p


# ------------------------------------------------------------------ rapor

def _tl(x) -> str:
    return f"{x:,.0f}".replace(",", ".") + " TL"


def rapor(defter: pd.DataFrame, bugun: pd.Timestamp, yeni: list, elenen: list, tick_var: bool) -> str:
    b = bugun.strftime("%Y-%m-%d")
    s = [f"# Kâğıt üstü robot: {b}", "", "Kurallar: `robot/KURALLAR.md`. Emir gönderilmedi; girişler simülatörün kayıt verisi üzerindeki"
         " dolumlarından, çıkışlar Yahoo fiyatlarından.", ""]
    bg = defter[defter.tarih == b]
    s += ["## Bugün", "", f"- Girilen para: **{_tl(bg.giris_tl.sum())}** ({len(bg)} pozisyon)"]
    if len(bg):
        gun_sonu = sum((r.cikis_tl if r.durum == "kapandı" and r.cikis_tarih == b else r.lot * r.kapanis_deger)
                       for r in bg.itertuples())
        s.append(f"- Gün sonu değeri (kapanış fiyatıyla): **{_tl(gun_sonu)}**")
        s += ["", "| Bacak | Hisse | Giriş | Fiyat | Tutar | Açılış | Durum |", "|---|---|---|---|---|---|---|"]
        for r in bg.itertuples():
            s.append(f"| {r.bacak} | {r.sembol} | {r.giris_saat} | {r.giris_fiyat:.2f} | {_tl(r.giris_tl)} | %{r.acilis_yuzde:.1f} | {r.durum} |")
    if not tick_var:
        s += ["", "Not: tick verisi yoktu, kuyruk bacağında ani sıçrama işareti hesaplanamadı (yalnız izleniyor, filtre değil)."]
    if elenen:
        s += ["", "Elenen adaylar: " + "; ".join(f"{e['sembol']} ({e['bacak']}: {e['neden']})" for e in elenen)]
    kap = defter[(defter.durum == "kapandı") & (defter.cikis_tarih == b)]
    s += ["", "## Bugün kapananlar", ""]
    if len(kap):
        s += ["| Giriş günü | Hisse | Çıkış nedeni | Sonuç | Getiri |", "|---|---|---|---|---|"]
        for r in kap.itertuples():
            s.append(f"| {r.tarih} | {r.sembol} | {r.cikis_nedeni} | {_tl(r.sonuc_tl)} | %{r.getiri_yuzde:.2f} |")
    else:
        s.append("Yok.")
    acik = defter[defter.durum != "kapandı"]
    s += ["", f"## Açık pozisyonlar: {len(acik)}", ""]
    for r in acik.itertuples():
        s.append(f"- {r.sembol} ({r.tarih}, {r.bacak}): {r.durum}")
    tum = defter[defter.durum == "kapandı"]
    if len(tum):
        s += ["", "## Toplam (kapanan işlemler)", ""]
        for ad, x in ((f"İleriye dönük ({ILERI_BAS} ve sonrası girişler)", tum[tum.tarih >= ILERI_BAS]),
                      ("Geriye dönük deneme günleri dahil hepsi", tum)):
            if not len(x):
                s.append(f"- {ad}: henüz kapanan işlem yok")
                continue
            s.append(f"- {ad}: {len(x)} işlem, girilen {_tl(x.giris_tl.sum())}, net sonuç **{_tl(x.sonuc_tl.sum())}**,"
                     f" işlem başı %{x.getiri_yuzde.mean():.2f}, kârlı %{(x.sonuc_tl > 0).mean() * 100:.0f}")
            for bc, y in x.groupby("bacak"):
                s.append(f"  - {bc}: {len(y)} işlem, net {_tl(y.sonuc_tl.sum())}, işlem başı %{y.getiri_yuzde.mean():.2f}")
    return "\n".join(s) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tarih", required=True)
    ap.add_argument("--strateji", type=Path, help="günün strateji_islemler.csv dosyası")
    ap.add_argument("--kayit", type=Path, help="günün kayıt klasörü (islem_akisi.jsonl, ani sıçrama için)")
    ap.add_argument("--kayit-kod", type=Path, default=Path("kayit"), help="strateji.py ve veri.py klasörü")
    ap.add_argument("--klasor", type=Path, required=True, help="defter ve raporlar")
    a = ap.parse_args()
    bugun = pd.Timestamp(a.tarih)
    if bugun.weekday() >= 5:
        print(f"{a.tarih} hafta sonu, borsa kapalı: defter değişmedi", file=sys.stderr)
        return
    a.klasor.mkdir(parents=True, exist_ok=True)
    yol = a.klasor / "defter.csv"
    defter = pd.read_csv(yol, dtype={"giris_saat": str}) if yol.exists() else pd.DataFrame(columns=KOLON + ["kapanis_deger"])
    kayitlar = defter.to_dict("records")
    # önceki günlerin açık pozisyonları
    for p in kayitlar:
        if p["durum"] != "kapandı" and pd.Timestamp(p["tarih"]) < bugun:
            guncelle(p, bugun)
    yeni, elenen, tick_var = [], [], False
    if a.strateji is not None and a.strateji.exists():
        if any(p["tarih"] == a.tarih for p in kayitlar):
            print(f"{a.tarih} zaten defterde, yeni giriş eklenmedi", file=sys.stderr)
        else:
            tick = None
            if a.kayit is not None and (a.kayit / "islem_akisi.jsonl").exists():
                sys.path.insert(0, str(a.kayit_kod))
                import strateji  # noqa: E402
                tick = strateji.oku_tick(a.kayit)
                tick_var = not tick.empty
            acik = sum(1 for p in kayitlar if p["durum"] != "kapandı")
            yeni, elenen = secim(pd.read_csv(a.strateji, dtype={"giris": str}), bugun, tick, acik)
            for n, rec in enumerate(yeni, 1):
                p = {k: rec.get(k, "") for k in KOLON}
                p.update(id=f"{a.tarih}-{n:02d}", tarih=a.tarih, kapanis_deger=rec["kapanis"])
                if rec["kapanista_kilitli"]:
                    p["durum"] = "açık: D+1 bekliyor"
                else:
                    kapat(p, bugun, rec["kapanis"], "tavanda kapanmadı → gün kapanış seansı")
                kayitlar.append(p)
            pd.DataFrame(elenen).to_csv(a.klasor / f"elenen_{a.tarih}.csv", index=False)
    defter = pd.DataFrame(kayitlar)
    for k in KOLON + ["kapanis_deger"]:
        if k not in defter:
            defter[k] = np.nan
    defter = defter[KOLON + ["kapanis_deger"]]
    defter.to_csv(yol, index=False)
    r = rapor(defter, bugun, yeni, elenen, tick_var)
    (a.klasor / f"rapor_{a.tarih}.md").write_text(r, encoding="utf-8")
    (a.klasor / "ayar.json").write_text(json.dumps(AYAR, indent=1, ensure_ascii=False), encoding="utf-8")
    print(r)


if __name__ == "__main__":
    main()
