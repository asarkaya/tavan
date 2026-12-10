"""Canlı sanal robotun (TavanRobot.cs) gününü bulutla karşılaştırır: puanlar, girişler, çıkışlar.

Girdi: robotun gün klasörü (C:\\TavanData\\robot\\<tarih>\\ kopyası: olaylar.txt, puanlar.csv, sanal_emirler.csv),
robot\\pozisyonlar.csv kopyası, bulutun o günkü puanları (tahmin/puanlar/<tarih>.csv) ve kâğıt robotun defteri
(robot/kagit/defter.csv, robot.py). Çıktı: markdown özet (stdout ve --cikti).

Puan uyumunun referansı (oturum 01, E1.4): bulut puanı (tahmin/puanlar/<tarih>.csv) puanlanan günü eğitimde içeren
modelle üretiliyor; canlıyla farkı robot hatası değil. Doğru referans, robotun kullandığı hazırlık modeliyle
(`model_degme/yak1_<tarih>.csv`) aynı özelliklerden yeniden hesaplanan puandır: `--hazirlik` verilirse bu hesaplanır.
Bulut karşılaştırması bilgi amaçlı kalır.

Kullanım:
  python robot/canli_karsilastir.py --tarih 2026-12-07 --canli /mnt/project-files/robot/canli/2026-12-07 \\
      --puan /mnt/project-files/tahmin/puanlar/2026-12-07.csv --defter /mnt/project-files/robot/kagit/defter.csv \\
      --hazirlik /mnt/project-files/robot/canli/hazirlik \\
      --cikti /mnt/project-files/robot/canli/2026-12-07/karsilastirma.md
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def oku(yol: Path, **k) -> pd.DataFrame:
    try:
        return pd.read_csv(yol, sep=";", **k) if yol.exists() and yol.stat().st_size > 0 else pd.DataFrame()
    except Exception:
        return pd.DataFrame()


def genel_degerler(satirlar: list[str]) -> dict:
    """Robotun açılışa bağlı piyasa geneli özellikleri: v1.6+ 'Puan genel:' satırı (tam hassasiyet), yoksa
    'Puanlandi:' satırından yuvarlanmış değerler."""
    for x in reversed(satirlar):
        if "Puan genel:" in x:
            d = {}
            for k, v in re.findall(r"(m_\w+)=([^;\s]+)", x):
                try:
                    d[k] = float(v)
                except ValueError:
                    d[k] = np.nan
            return d
    for x in reversed(satirlar):
        if "Puanlandi:" in x:
            m = re.search(r"tavanda acan (\d+)/(\d+)", x)
            d = {"m_acilis_tavan": int(m.group(1)) / int(m.group(2)) if m else np.nan}
            for ad in ("XU100", "XUTUM"):
                e = re.search(ad + r" acilis (-?[\d.]+)%", x) if ad == "XU100" else re.search(ad + r" (-?[\d.]+)%", x)
                d[f"m_{ad.lower()}_acilis"] = np.log1p(float(e.group(1)) / 100) if e else np.nan
            return d
    return {}


def robot_modeli_puan(t: str, hazirlik: Path, pc: pd.DataFrame, genel: dict) -> pd.DataFrame:
    """Robotun hazırlık dosyası + modeli ile canlı açılıştan puan (C# PuanHisse'nin Python karşılığı)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from hazirlik import agac_tahmin
    hz = pd.read_csv(hazirlik / f"hazirlik_{t}.csv", sep=";")
    bilgi = dict(l.split(";", 1) for l in (hazirlik / f"hazirlik_{t}_bilgi.txt").read_text(encoding="utf-8").splitlines() if ";" in l)
    oz = bilgi["ozellikler"].split(",")
    m = hz.merge(pc[["sembol", "baz", "tavan", "acilis"]].rename(columns={"baz": "c_baz", "tavan": "c_tavan", "acilis": "c_acilis"}),
                 on="sembol")
    m["acilis"] = np.log(m.c_acilis / m.c_baz)
    m["acilis_mesafe"] = np.log(m.c_tavan / m.c_acilis)
    for k in ("m_acilis_tavan", "m_xu100_acilis", "m_xutum_acilis"):
        m[k] = genel.get(k, np.nan)
    farkli = (m.c_baz - m.baz).abs() > 1e-6
    if "fiyat" in m:
        m.loc[farkli, "fiyat"] = np.log(m.c_baz[farkli])
    if "temettu_gunu" in m:
        m.loc[(m.onceki_kapanis > 0) & (m.c_baz < m.onceki_kapanis * 0.9995), "temettu_gunu"] = 1
    X = m[oz].to_numpy(float)
    out = m[["sembol"]].copy()
    out["ref_degme"] = agac_tahmin(pd.read_csv(hazirlik / f"model_degme_{t}.csv", sep=";"), X)
    out["ref_yak1"] = agac_tahmin(pd.read_csv(hazirlik / f"model_yak1_{t}.csv", sep=";"), X)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tarih", required=True)
    ap.add_argument("--canli", type=Path, required=True, help="robotun gün klasörü kopyası")
    ap.add_argument("--pozisyonlar", type=Path, help="pozisyonlar.csv kopyası (varsayılan: --canli/../pozisyonlar.csv)")
    ap.add_argument("--puan", type=Path, help="bulutun o günkü puan dosyası")
    ap.add_argument("--defter", type=Path, help="kâğıt robot defteri (robot.py)")
    ap.add_argument("--hazirlik", type=Path, help="robotun hazırlık klasörü (hazirlik_<t>.csv, model_*_<t>.csv): referans puan")
    ap.add_argument("--cikti", type=Path)
    a = ap.parse_args()
    t = a.tarih
    s = [f"# Canlı sanal robot: {t}", ""]

    olay = (a.canli / "olaylar.txt")
    satirlar = olay.read_text(encoding="utf-8", errors="replace").splitlines() if olay.exists() else []
    hata = [x for x in satirlar if "hata" in x.lower() or "UYARI" in x or "izlenemedi" in x or "yok" in x.lower() and "Hazirlik" in x]
    s.append(f"- Olay kaydı: {len(satirlar)} satır, uyarı/hata {len(hata)}")
    for x in hata[:8]:
        s.append(f"  - `{x[:160]}`")
    pl = [x for x in satirlar if "Puanlandi:" in x]
    if pl:
        s.append(f"- {pl[-1][24:300]}")

    # puan uyumu: önce robotun kendi modeliyle (doğru referans), sonra bulutla (bilgi amaçlı)
    pc = oku(a.canli / "puanlar.csv")
    if not pc.empty and a.hazirlik is not None and (a.hazirlik / f"model_degme_{t}.csv").exists():
        genel = genel_degerler(satirlar)
        try:
            r = pc.merge(robot_modeli_puan(t, a.hazirlik, pc, genel), on="sembol")
            fd = (r.puan_degme - r.ref_degme).abs()
            fy = (r.puan_yak1 - r.ref_yak1).abs()
            s += ["", "## Puan uyumu (canlı / robotun hazırlık modeliyle yeniden hesap)", "",
                  f"- {len(r)} hisse; piyasa geneli: " + ", ".join(f"{k}={v:.6g}" for k, v in genel.items()),
                  f"- puan_degme farkı: ortalama {fd.mean():.5f}, en büyük {fd.max():.5f} ({r.sembol[fd.idxmax()]}); > 0,01 olan {int((fd > 0.01).sum())}",
                  f"- puan_yak1 farkı: ortalama {fy.mean():.5f}, en büyük {fy.max():.5f}",
                  "- (Canlı puanlar.csv 4 basamağa yuvarlı; 'Puan genel' satırı yoksa endeks açılışları da yuvarlıdır.)"]
        except Exception as e:  # karşılaştırma raporu çökmesin
            s += ["", f"Referans puan hesaplanamadı: {e}"]
    if not pc.empty and a.puan is not None and a.puan.exists():
        pb = pd.read_csv(a.puan)
        m = pc.merge(pb[["sembol", "puan_degme", "puan_yak1", "acilis_fiyati"]], on="sembol", suffixes=("_canli", "_bulut"))
        if len(m):
            fd = (m.puan_degme_canli - m.puan_degme_bulut).abs()
            fy = (m.puan_yak1_canli - m.puan_yak1_bulut).abs()
            fa = (m.acilis / m.acilis_fiyati - 1).abs()
            s += ["", "## Bulut puanıyla fark (bilgi amaçlı: bulut modeli puanlanan günü eğitimde içeriyor, E1.4)", "",
                  f"- {len(m)} hisse eşleşti (canlı {len(pc)}, bulut {len(pb)}); açılış fiyatı farkı > %0,1 olan {int((fa > 0.001).sum())}",
                  f"- puan_degme farkı: ortalama {fd.mean():.4f}, en büyük {fd.max():.4f} ({m.sembol[fd.idxmax()]}); > 0,02 olan {int((fd > 0.02).sum())}",
                  f"- puan_yak1 farkı: ortalama {fy.mean():.4f}, en büyük {fy.max():.4f}"]
            ka = set(pc[pc.kuyruk_aday == 1].sembol) | set(pc[pc.erken_aday == 1].sembol)
            acg = pb.acilis_fiyati / pb.baz - 1
            ta = (acg >= pb.tavan / pb.baz - 1 - 1e-6)
            kb = set(pb[(acg > 0.02) & ~ta & ((pb.puan_degme >= 0.75) | (pb.puan_yak1 >= 0.60))].sembol)
            s.append(f"- Aday: canlı {len(ka)}, bulut {len(kb)}, ortak {len(ka & kb)}"
                     + (f"; yalnız canlı: {' '.join(sorted(ka - kb))}" if ka - kb else "")
                     + (f"; yalnız bulut: {' '.join(sorted(kb - ka))}" if kb - ka else ""))
    elif pc.empty:
        s += ["", "Canlı puan dosyası yok (robot 10:00'da puanlamadı)."]

    # sanal emirler ve kâğıt robotla karşılaştırma
    se = oku(a.canli / "sanal_emirler.csv")
    s += ["", "## Sanal emirler", ""]
    if se.empty:
        s.append("Bugün sanal emir yok.")
    else:
        al = se[se.tur == "ALIS"]
        s.append(f"- Alış: {len(al)} ({', '.join(f'{r.sembol} {r.bacak} {str(r.zaman)[11:19]}' for r in al.itertuples())})")
        for tur in ("DOLUM", "IPTAL", "SATIS"):
            x = se[se.tur == tur]
            if len(x):
                s.append(f"- {tur.title()}: {len(x)} ({', '.join(f'{r.sembol}: {str(r.aciklama)[:60]}' for r in x.itertuples())})")
    poz = oku(a.pozisyonlar if a.pozisyonlar else a.canli.parent / "pozisyonlar.csv", dtype={"giris_saat": str})
    if not poz.empty:
        bg = poz[poz.tarih == t]
        if len(bg):
            s += ["", "| Hisse | Bacak | Giriş | Dolan / lot | Ort. fiyat | Durum |", "|---|---|---|---|---|---|"]
            for r in bg.itertuples():
                ort = r.tutar / r.dolan if r.dolan else np.nan
                s.append(f"| {r.sembol} | {r.bacak} | {r.giris_saat} | {r.dolan} / {r.lot} | {ort:.3f} | {r.durum} |")
    if a.defter is not None and a.defter.exists():
        d = pd.read_csv(a.defter, dtype={"giris_saat": str})
        dk = d[d.tarih == t]
        canli_set = set(zip(poz[poz.tarih == t].sembol, poz[poz.tarih == t].bacak)) if not poz.empty else set()
        kagit_set = set(zip(dk.sembol, dk.bacak))
        s += ["", "## Kâğıt robotla (akşam simülatörü) karşılaştırma", "",
              f"- Kâğıt robot {len(kagit_set)} giriş, canlı {len(canli_set)}, ortak {len(canli_set & kagit_set)}"]
        if kagit_set - canli_set:
            s.append(f"- Yalnız kâğıtta: {', '.join(f'{a_} ({b})' for a_, b in sorted(kagit_set - canli_set))}")
        if canli_set - kagit_set:
            s.append(f"- Yalnız canlıda: {', '.join(f'{a_} ({b})' for a_, b in sorted(canli_set - kagit_set))}")
    metin = "\n".join(s) + "\n"
    print(metin)
    if a.cikti:
        a.cikti.parent.mkdir(parents=True, exist_ok=True)
        a.cikti.write_text(metin, encoding="utf-8")


if __name__ == "__main__":
    main()
