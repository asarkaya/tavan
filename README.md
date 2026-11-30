# Tavan robotu

BIST'te tavana kilitlenen hisseleri erken tespit edip tavandan alan, ertesi gün açılışta satan otomatik al-sat sistemi.

## Durum
- [x] Platform araştırması: Matriks IQ (algo + dış emir API'si) öneriliyor, yedek İdeal.
- [x] Günlük veriyle ilk backtest: [backtest/SONUCLAR.md](backtest/SONUCLAR.md)
- [ ] Gün içi/kademe verisiyle "tutacak tavan" sinyali
- [ ] Canlı emir entegrasyonu (Matriks IQ)

## Backtest'i çalıştırma
```bash
pip install yfinance pandas
python backtest/fetch.py data/prices.csv.gz      # Yahoo Finance'ten günlük veri
python backtest/backtest.py data/prices.csv.gz backtest/sonuclar
```

Yatırım tavsiyesi değildir.
