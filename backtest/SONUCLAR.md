# Tavan stratejisi: günlük veriyle ilk backtest

Veri: Yahoo Finance günlük, 99 BIST100 hissesi (bugünkü liste), 2019 - Kasım 2026.
Alım tavan fiyatından, satış ertesi gün açılışta. Maliyet gidiş-dönüş %0,15.

| Senaryo | İşlem | Ort. getiri | Medyan | Kazanma oranı |
|---|---|---|---|---|
| A) Tavanda kapandı | 2.767 | +%2,76 | +%2,20 | %81 |
| A1) Gün içinde kilitlendi | 2.498 | +%2,31 | +%1,89 | %80 |
| A2) Bütün gün kilitli (alım neredeyse imkânsız) | 269 | +%6,95 | +%9,72 | %93 |
| B) Tavana değdi ama bozuldu | 1.707 | -%3,63 | -%2,79 | %10 |
| A+B) Tavana değince al | 4.474 | +%0,32 | +%0,39 | %54 |

Kaçıncı tavan (A): 1. tavan +%2,18, 2. +%3,85, 3. +%4,52, 4+ +%5,19.
Her yıl A senaryosu +%2,3 ile +%3,3 arasında ve kazanma oranı %77-86.

## Sınırlar
- Günlük veri tavanın saat kaçta kilitlendiğini ve kuyrukta emrin dolup dolmadığını göstermez. A senaryosu dolum garantisi varsayıyor, bu iyimser.
- Hisse listesi bugünkü BIST100 (hayatta kalan yanlılığı).
- Bölünme/bedelsiz düzeltmesi Yahoo'nun verisine bağlı.

Dosyalar: `fetch.py` (veri), `backtest.py` (analiz), `sonuclar/` altında ozet.csv, yillara_gore.csv, islemler.csv (her tavan sinyali).
