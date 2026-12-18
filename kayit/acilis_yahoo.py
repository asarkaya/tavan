"""Ertesi gün açılış fiyatlarını Yahoo'dan alır (strateji.py --acilis-csv için).

Kullanım: python kayit/acilis_yahoo.py 2026-12-03 SEMBOL1 SEMBOL2 ... > acilis.csv
          python kayit/acilis_yahoo.py 2026-12-03 --islemler strateji_islemler.csv > acilis.csv
Not: Yahoo'nun günlük "Open" değeri açılış seansı fiyatıdır; ücretsiz veri olduğundan kontrol edilmeli.
"""
import argparse
import sys
from datetime import date, timedelta

import pandas as pd
import yfinance as yf


def main():
    p = argparse.ArgumentParser()
    p.add_argument("tarih")
    p.add_argument("semboller", nargs="*")
    p.add_argument("--islemler", help="strateji_islemler.csv: geceye kalan pozisyonların sembolleri alınır")
    a = p.parse_args()
    semboller = set(a.semboller)
    if a.islemler:
        s = pd.read_csv(a.islemler)
        semboller |= set(s.loc[s.degerleme.isin(["gün kapanışı", "ertesi açılış"]), "sembol"])
    g = date.fromisoformat(a.tarih)
    print("sembol,fiyat")
    for sembol in sorted(semboller):
        df = yf.download(sembol + ".IS", start=g.isoformat(), end=(g + timedelta(days=1)).isoformat(),
                         progress=False, auto_adjust=False)
        if df.empty:
            print(f"{sembol}: veri yok", file=sys.stderr)
            continue
        print(f"{sembol},{float(df['Open'].iloc[0].squeeze()):.2f}")


if __name__ == "__main__":
    main()
