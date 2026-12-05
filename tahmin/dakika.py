"""Matriks 1 dakikalık mum geçmişiyle bağımsız doğrulama (Temmuz - Aralık 2026).

Kayıt thread'inin çıkardığı olay dosyalarını (kayit/gecmis_olaylar.py ve gecmis_kural.py çıktıları) bu klasörün
Yahoo tabanlı sonuçlarıyla karşılaştırır:
  1. Etiket uyumu: iki kaynak aynı günlerde "kapanışta tavanda" diyor mu, hangi olaylar yalnız birinde var.
  2. Kilit dayanma eğrisi (besdk.py'nin 1 dk karşılığı), iki ayrı dönemde.
  3. Tavana ilk değme saati (saatlik.py sonucunun tekrarı).
  4. Tavana %1 kala gelip X dakikada değmeyenler (besdk.py yaklaşma eğrisinin karşılığı).
  5. Erken girişte günlük yaklaşık giriş fiyatı (max(açılış, tavan x 0,99)) ile 1 dk giriş fiyatı farkı.
  6. Günlük tutma puanı ile 1 dk analizinin "açılış > %2" filtresinin 5 yıllık (2022-2026) karşılaştırması
     ve birlikte kullanımı (walk-forward tahminler, model.py çıktısı).

Kullanım:
  python tahmin/dakika.py --gecmis /mnt/project-files/kayit/gecmis_analiz --sonuc data/sonuc \
      --gunluk data/gunluk.parquet --olaylar data/olaylar.parquet --cikti data/sonuc/dakika
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

BAS = "2026-07-01"            # Matriks 1 dk verisi bütün hisselerde bu tarihten itibaren tam
BESDK_BAS = "2026-10-06"      # besdk.py'nin Yahoo 5 dk örneğinin başı: öncesi ondan bağımsız
SURELER = [5, 10, 15, 20, 30, 45, 60, 90, 120]
SEANS_SONU = 18 * 60
MALIYET_YUZDE = 0.15          # model.py ile aynı; 1 dk dosyalarında %0,10 düşülmüş, fark ayrıca eklenir


def _tarih_str(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s).dt.strftime("%Y-%m-%d")


def oku(a):
    g = pd.read_csv(a.gecmis / "gecmis_olaylar.csv")
    g = g[g.tarih >= BAS].copy()
    G = pd.read_csv(a.gecmis / "girisler_ozellik.csv")
    td = pd.read_parquet(a.sonuc / "degdi" / "tahminler.parquet")
    ty = pd.read_parquet(a.sonuc / "yak1" / "tahminler.parquet")
    for t in (td, ty):
        t["acilis_yuzde"] = np.expm1(t["acilis"]) * 100
        t["R_yuzde"] = t["R"] * 100
    gun = pd.read_parquet(a.gunluk, columns=["sembol", "tarih", "tutarli", "degdi", "tavan_kapanis", "acilis_tavanda"])
    gun = gun[gun.tarih >= BAS].copy()
    gun["tarih"] = _tarih_str(gun["tarih"])
    return g, G, td, ty, gun


def etiket_uyumu(g, gun, td):
    """Açılışta tavanda olmayan tavana değmeler: Yahoo (gunluk.py) ve Matriks (gecmis_olaylar.py)."""
    y = gun[gun.tutarli.fillna(False) & gun.degdi & ~gun.acilis_tavanda.fillna(False)]
    son = y.tarih.max()
    m = g[~g.acilis_tavanda & (g.tarih <= son)]
    b = y.merge(m, on=["sembol", "tarih"], how="outer", indicator=True)
    ortak = b[b._merge == "both"]
    t = td[td.tarih >= BAS].copy()
    t["tarih"] = _tarih_str(t["tarih"])
    eksik = t.merge(m[["sembol", "tarih"]], on=["sembol", "tarih"], how="left", indicator=True)
    eksik = eksik[eksik._merge == "left_only"][["tarih", "sembol", "y", "R_yuzde", "p_lgb", "acilis_yuzde"]]
    ozet = {
        "ortak_olay": int(len(ortak)),
        "kapanis_etiketi_uyumu": float((ortak.tavan_kapanis == ortak.kapanis_tavanda).mean()),
        "yalniz_yahoo": int((b._merge == "left_only").sum()),
        "yalniz_matriks": int((b._merge == "right_only").sum()),
        "matrikste_eksik_getirili_olay": int(len(eksik)),
        "eksiklerde_tutma": float(eksik.y.mean()),
        "eksiklerde_ertesi_acilis_%": float(eksik.R_yuzde.mean()),
        "matrikste_olanlarda_tutma": float(m.kapanis_tavanda.mean()),
    }
    return ozet, eksik.sort_values(["tarih", "sembol"])


def kilit_egrisi(g):
    """İlk değmeden itibaren X dk boyunca tavanın altında işlem yoksa (1 dk mumun en düşüğü tavanda)
    kapanışta tavanda olma oranı. X dakikaya yetecek seans kalmayan olaylar o satıra girmez."""
    d = g[~g.acilis_tavanda]
    donemler = {"Tem 1-Eki 5 (5 dk örneğinden bağımsız)": d[d.tarih < BESDK_BAS],
                "Eki 6-Ara (5 dk örneğiyle aynı dönem)": d[d.tarih >= BESDK_BAS], "tümü": d}
    satir = []
    for ad, x in donemler.items():
        for k in SURELER:
            ok = x[x.ilk_deg_dk + k <= SEANS_SONU]
            a, b = ok[ok.ilk_kilit_sure_dk >= k], ok[ok.ilk_kilit_sure_dk < k]
            satir.append({"donem": ad, "dakika": k, "kesintisiz": len(a),
                          "kapanista_tavanda_%": 100 * a.kapanis_tavanda.mean(),
                          "bu_surede_bozulan": len(b), "bozulanlardan_tavanda_kapanan_%": 100 * b.kapanis_tavanda.mean()})
    return pd.DataFrame(satir)


def degme_saati(g):
    d = g[~g.acilis_tavanda].copy()
    d["saat"] = d.ilk_deg_dk // 60
    d["acilis_grubu"] = pd.cut(d.acilis_getiri, [-100, 0, 2, 100], labels=["acilis<=0", "acilis 0-2", "acilis>2"])
    t = d.groupby("saat").agg(olay=("sembol", "size"), tutma_yuzde=("kapanis_tavanda", "mean"))
    t["tutma_yuzde"] *= 100
    oran = pd.crosstab(d.saat, d.acilis_grubu, values=d.kapanis_tavanda, aggfunc="mean").mul(100).add_prefix("tutma_")
    adet = pd.crosstab(d.saat, d.acilis_grubu).add_prefix("olay_")
    return t.join(oran).join(adet).reset_index()


def yaklasma(G):
    """Tavana %1 kala gelen (u=0,01) olaylardan X dk içinde tavana değmeyenlerin sonra tavanda kapanma oranı.
    Değme dakikası aynı günün u=0 satırından (ilk sürekli seans tavan mumu)."""
    u1 = G[G.u == 0.01][["sembol", "tarih", "giris_dk", "kapanis_tavanda"]]
    u0 = G[G.u == 0.0][["sembol", "tarih", "giris_dk"]].rename(columns={"giris_dk": "deg_dk"})
    a = u1.merge(u0, on=["sembol", "tarih"], how="left")
    satir = []
    for k in SURELER:
        ok = a[a.giris_dk + k <= SEANS_SONU]
        n = ok[ok.deg_dk.isna() | (ok.deg_dk - ok.giris_dk > k)]
        satir.append({"dakika": k, "degmeyen": len(n), "sonra_tavanda_kapanan_%": 100 * n.kapanis_tavanda.mean(),
                      "sonra_degen_%": 100 * n.deg_dk.notna().mean()})
    return pd.DataFrame(satir), {"yak1_olay": int(len(a)), "yak1_tavanda_kapanan_%": float(100 * a.kapanis_tavanda.mean())}


def erken_giris_fiyati(ty, olaylar_yolu, G):
    ol = pd.read_parquet(olaylar_yolu, columns=["sembol", "tarih", "yak1", "giris1_d", "tavan_d"])
    ol = ol[(ol.tarih >= BAS) & ol.yak1].copy()
    ol["tarih"] = _tarih_str(ol["tarih"])
    t = ty[ty.tarih >= BAS][["sembol", "tarih", "p_lgb", "R_yuzde", "y"]].copy()
    t["tarih"] = _tarih_str(t["tarih"])
    u1 = G[G.u == 0.01][["sembol", "tarih", "giris", "tavan", "r_eacilis", "kapanis_tavanda"]]
    m = t.merge(ol, on=["sembol", "tarih"]).merge(u1, on=["sembol", "tarih"])
    m = m[m.r_eacilis.notna()]
    # aynı fiyat ölçeğinde (tavan_d bölünmeye göre düzeltilmiş, tavan gerçek fiyat)
    fark = 100 * (m.giris / m.giris1_d * (m.tavan_d / m.tavan) - 1)
    R1 = m.r_eacilis - (MALIYET_YUZDE - 0.10)
    return {"eslesen_olay": int(len(m)), "etiket_uyumu": float((m.y == m.kapanis_tavanda.astype(int)).mean()),
            "giris_fiyat_farki_ort_%": float(fark.mean()), "giris_fiyat_farki_medyan_%": float(fark.median()),
            "yuzde_0_5ten_kotu_olay_%": float(100 * (fark > 0.5).mean()),
            "R_gunluk_yaklasim_%": float(m.R_yuzde.mean()), "R_1dk_giris_%": float(R1.mean())}


def _donem(t):
    return np.where(t.tarih >= "2026-07-01", "2026-2",
                    np.where(t.tarih >= "2026-01-01", "2026-1", t.tarih.dt.year.astype(str)))


def filtreler(td, ty):
    """Walk-forward tahminlerle (her yıl yalnız önceki yıllarla eğitilmiş model) filtre karşılaştırması.
    'açılış > %2' eşiği 1 dk analizinde Temmuz-Aralık 2026 verisinden seçildi: 2022 - 2026/1 onun için örnek dışı."""
    tanim = {
        "degdi": {"hepsi": lambda d: d.p_lgb >= 0, "acilis>%2": lambda d: d.acilis_yuzde > 2,
                  "acilis>%2 veya dun tavan": lambda d: (d.acilis_yuzde > 2) | (d.seri >= 1),
                  "puan>=0,75": lambda d: d.p_lgb >= 0.75, "puan>=0,80": lambda d: d.p_lgb >= 0.80,
                  "puan>=0,70 ve acilis>%2": lambda d: (d.p_lgb >= 0.70) & (d.acilis_yuzde > 2),
                  "puan>=0,75 ve acilis>%2": lambda d: (d.p_lgb >= 0.75) & (d.acilis_yuzde > 2)},
        "yak1": {"hepsi": lambda d: d.p_lgb >= 0, "acilis>%2": lambda d: d.acilis_yuzde > 2,
                 "puan_yak1>=0,60": lambda d: d.p_lgb >= 0.60, "puan_yak1>=0,65": lambda d: d.p_lgb >= 0.65,
                 "puan_yak1>=0,55 ve acilis>%2": lambda d: (d.p_lgb >= 0.55) & (d.acilis_yuzde > 2),
                 "puan_yak1>=0,60 ve acilis>%2": lambda d: (d.p_lgb >= 0.60) & (d.acilis_yuzde > 2)},
    }
    satir = []
    for tur, t in (("degdi", td), ("yak1", ty)):
        t = t[t.tarih.dt.year >= 2022].copy()
        t["donem"] = _donem(t)
        t["ceyrek"] = t.tarih.dt.to_period("Q")
        yil = t.tarih.dt.year.nunique()          # model.py eşik tablosuyla aynı (test yılı başına)
        for ad, f in tanim[tur].items():
            s = t[f(t)]
            q = s.groupby("ceyrek").R_yuzde.mean()
            h, b = s[s.y == 1], s[s.y == 0]
            r = {"giris": tur, "filtre": ad, "yilda_islem": len(s) / yil, "kapanista_tavan_%": 100 * s.y.mean(),
                 "R_%_2022_2026": s.R_yuzde.mean(), "karli_ceyrek": f"{(q > 0).sum()}/{len(q)}",
                 "en_kotu_ceyrek_%": q.min()}
            if tur == "degdi":   # bozulan tavanda emir hep dolar; tutanlarda en az bu oranda dolmalı
                r["basabas_dolum_tutanlarda_%"] = 100 * -(len(b) * b.R_yuzde.mean()) / (len(h) * h.R_yuzde.mean())
            r.update(s.groupby("donem").R_yuzde.mean().add_prefix("R_%_").to_dict())
            satir.append(r)
    return pd.DataFrame(satir)


def puan_1dk(g, td):
    t = td[td.tarih >= BAS][["sembol", "tarih", "p_lgb"]].copy()
    t["tarih"] = _tarih_str(t["tarih"])
    x = g[~g.acilis_tavanda].merge(t, on=["sembol", "tarih"])
    return {"eslesen_olay": int(len(x)), "auc_p_lgb": float(roc_auc_score(x.kapanis_tavanda, x.p_lgb))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gecmis", type=Path, required=True, help="gecmis_olaylar.csv ve girisler_ozellik.csv klasörü")
    ap.add_argument("--sonuc", type=Path, required=True, help="model.py çıktı klasörü (degdi/, yak1/)")
    ap.add_argument("--gunluk", type=Path, required=True)
    ap.add_argument("--olaylar", type=Path, required=True)
    ap.add_argument("--cikti", type=Path, required=True)
    a = ap.parse_args()
    a.cikti.mkdir(parents=True, exist_ok=True)
    g, G, td, ty, gun = oku(a)
    ozet = {"donem": f"{g.tarih.min()} - {g.tarih.max()}", "olay": int(len(g)),
            "acilista_tavan_olmayan": int((~g.acilis_tavanda).sum())}
    uyum, eksik = etiket_uyumu(g, gun, td)
    ozet["etiket"] = uyum
    eksik.round(4).to_csv(a.cikti / "matrikste_eksik_olaylar.csv", index=False)
    kilit_egrisi(g).round(2).to_csv(a.cikti / "kilit_dayanma_1dk.csv", index=False)
    degme_saati(g).round(2).to_csv(a.cikti / "degme_saati_1dk.csv", index=False)
    yk, yo = yaklasma(G)
    yk.round(2).to_csv(a.cikti / "yaklasma_bekleme_1dk.csv", index=False)
    ozet["yaklasma"] = yo
    ozet["erken_giris_fiyati"] = erken_giris_fiyati(ty, a.olaylar, G)
    ozet["puan_1dk_olaylarda"] = puan_1dk(g, td)
    f = filtreler(td, ty)
    f.round(2).to_csv(a.cikti / "filtre_karsilastirma.csv", index=False)
    (a.cikti / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1))
    print(json.dumps(ozet, ensure_ascii=False, indent=1))
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(f.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
