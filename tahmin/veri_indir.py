"""Tüm BIST hisseleri (kayit/semboller.txt) için Yahoo Finance chart API'den veri indirir.

Kullanım:
  python tahmin/veri_indir.py --semboller kayit/semboller.txt --cikti data/ham --aralik 1d
  python tahmin/veri_indir.py --semboller kayit/semboller.txt --cikti data/ham --aralik 1h

Her sembol için ham JSON yanıtı <cikti>/<aralik>/<SEMBOL>.json olarak saklanır (bölünme/temettü
olayları dahil). Zaten inmiş dosyalar atlanır; yarıda kesilirse aynı komutla devam edilir.
Yahoo sınırları: günlük veri tüm geçmiş, saatlik veri son 730 gün, 5 dakikalık veri son 60 gün.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import requests

URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}"
GUN = 86400
GERI = {"1d": None, "1h": 729 * GUN, "5m": 59 * GUN, "1m": 7 * GUN}


def indir(s: requests.Session, sembol: str, aralik: str, p1: int, p2: int):
    for deneme in range(6):
        try:
            r = s.get(URL.format(sembol), timeout=40, params={
                "period1": p1, "period2": p2, "interval": aralik,
                "events": "div,splits", "includePrePost": "false"})
        except requests.RequestException:
            time.sleep(3 * (deneme + 1))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(10 * (deneme + 1))
            continue
        if r.status_code in (400, 404):
            return None
        r.raise_for_status()
        j = r.json().get("chart", {})
        if j.get("error") or not j.get("result"):
            return None
        return j["result"][0]
    raise RuntimeError(f"{sembol}: Yahoo yanıt vermedi")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--semboller", type=Path, required=True, help="virgül/boşlukla ayrılmış sembol listesi")
    p.add_argument("--ekle", default="XU100,XUTUM,XU030", help="ayrıca indirilecek endeksler")
    p.add_argument("--cikti", type=Path, default=Path("data/ham"))
    p.add_argument("--aralik", default="1d", choices=list(GERI))
    p.add_argument("--baslangic", default="2010-01-01", help="yalnız günlük veri için")
    p.add_argument("--bekle", type=float, default=0.35)
    a = p.parse_args()

    semboller = [x.strip().upper() for x in a.semboller.read_text().replace("\n", ",").replace(" ", ",").split(",") if x.strip()]
    semboller += [x for x in a.ekle.split(",") if x]
    klasor = a.cikti / a.aralik
    klasor.mkdir(parents=True, exist_ok=True)
    p2 = int(time.time())
    p1 = int(time.mktime(time.strptime(a.baslangic, "%Y-%m-%d"))) if GERI[a.aralik] is None else p2 - GERI[a.aralik]

    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0"
    yok = []
    for n, sembol in enumerate(semboller, 1):
        yol = klasor / f"{sembol}.json"
        if yol.exists():
            continue
        res = indir(s, sembol + ".IS", a.aralik, p1, p2)
        if res is None or not res.get("timestamp"):
            yok.append(sembol)
            yol.write_text("{}")
        else:
            yol.write_text(json.dumps(res))
        if n % 50 == 0:
            print(f"{n}/{len(semboller)} indirildi", flush=True)
        time.sleep(a.bekle)
    print(f"bitti: {len(semboller)} sembol, verisi olmayan {len(yok)}: {' '.join(yok)}", flush=True)


if __name__ == "__main__":
    main()
