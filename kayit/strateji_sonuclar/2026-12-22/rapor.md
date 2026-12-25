# Giriş/çıkış kuralları: 22 Aralık 2026

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 450.090 TL | 441.853 TL | -8.238 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 300.025 TL | 294.412 TL | -5.614 TL |
| Erken gir (tavana %1), tut | 696.445 TL | 675.033 TL | -21.412 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 696.445 TL | 686.511 TL | -9.934 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 596.397 TL | 590.341 TL | -6.056 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı. Yarın açılışla yeniden hesaplanacak.

**Kısaca:** Tüm kurallar zararda. Puan filtreli erken giriş simülatörde sinyal üretmedi; canlı robot ise SVGYO ve HURGZ'ye erken girdi (simülatör–canlı farkı, karsilastirma.md). Puan filtresi 15 günde 8/8 çiftte daha iyi.

## 21 Aralık açılışla yeniden değerlendi

21 Aralık'ta geceye kalanlar bugün toparladı: puan filtreli erken gir + tut -7.177 → -1.314 TL; kilitte gir + tut P0.75 -3.829 → -5.951 TL.

## On beş gün toplam (önceki günler açılışla, bugün kapanışla; 18 Ara eksik gün)

| Kural | 21 Ara | 22 Ara | 15 gün toplam TL | Artı gün | Dolum | Girilen TL | % |
|---|---|---|---|---|---|---|---|
| `erken u1 h0.3 d5000k\|yok P0.6` | -1.314 |  | 11.643 | 7/15 | 82 | 4.072.802 | 0.29 |
| `kilit0s\|bozulma,baski P0.75` | -2.177 | -4.682 | 4.352 | 7/15 | 51 | 2.512.763 | 0.17 |
| `erken u1 h0.3 sure60sn\|bozulma,stop,zaman10dk P0.6` | -67 |  | -461 | 2/15 | 55 | 2.736.792 | -0.02 |
| `kilit60s\|bozulma,erime,baski` | -979 | -50 | -1.802 | 4/15 | 59 | 2.930.115 | -0.06 |
| `kilit60s\|bozulma,erime` | -979 | -50 | -1.902 | 4/15 | 61 | 3.030.132 | -0.06 |
| `erken u1 h0.3 d5000k\|bozulma,stop,zaman10dk P0.6` | -2.935 |  | -3.412 | 5/15 | 82 | 4.072.802 | -0.08 |
| `kilit0s\|yok P0.75` | -5.951 | -7.988 | -6.183 | 5/15 | 72 | 3.597.882 | -0.17 |
| `kilit60s\|bozulma,baski` | -3.472 | -981 | -7.723 | 5/15 | 123 | 6.130.049 | -0.13 |
| `erken u1 h0.3 d1000k\|bozulma,erime,baski,stop,zaman P0.6` | -775 |  | -10.123 | 2/15 | 40 | 1.992.917 | -0.51 |
| `erken u1 h1.0 d250k\|bozulma,erime,baski,stop,zaman` | -409 | 0 | -17.565 | 0/15 | 30 | 1.497.349 | -1.17 |

İlk 7 / son 8 gün sıra korelasyonu 0,73. Tam tablo: cok_gun.csv.
