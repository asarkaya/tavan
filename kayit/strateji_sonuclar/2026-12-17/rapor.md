# Giriş/çıkış kuralları: 17 Aralık 2026

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 600.119 TL | 570.259 TL | -29.860 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 500.151 TL | 495.308 TL | -4.843 TL |
| Erken gir (tavana %1), tut | 894.505 TL | 861.378 TL | -33.127 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 894.505 TL | 882.348 TL | -12.157 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 894.505 TL | 884.889 TL | -9.616 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 199.173 TL | 198.428 TL | -745 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı. Yarın açılışla yeniden hesaplanacak.

**Kısaca:** Tüm kurallar zararda. Sabah 10:00-10:05 arasında süpürülen IZFAS ve DOGUB gün içinde tavandan koptu ve kapanışta sırasıyla %-17 ve %-8 ile satıldı. Puan filtresi 12 günde hâlâ 8/8 çiftte daha iyi.

## 16 Aralık açılışla yeniden değerlendi

16 Aralık'ta geceye kalanlar bugün karışık açtı (BIGEN tabana yakın, IZFAS +%6): puan filtreli erken gir + tut -4.482 → -5.033 TL; kilitte gir + tut P0.75 -3.428 → -2.431 TL.

## On iki gün toplam (önceki günler açılışla, bugün kapanışla)

| Kural | 16 Ara | 17 Ara | 12 gün toplam TL | Artı gün | Dolum | Girilen TL | % |
|---|---|---|---|---|---|---|---|
| `erken u1 h0.3 d5000k\|yok P0.6` | -5.033 | -12.520 | 14.330 | 7/12 | 76 | 3.774.551 | 0.38 |
| `kilit0s\|bozulma,baski P0.75` | 729 |  | 11.212 | 7/12 | 47 | 2.312.758 | 0.48 |
| `kilit0s\|yok P0.75` | -2.431 |  | 7.756 | 5/12 | 66 | 3.297.849 | 0.24 |
| `erken u1 h0.3 sure60sn\|bozulma,stop,zaman10dk P0.6` | -2.330 | -838 | -395 | 2/12 | 50 | 2.487.828 | -0.02 |
| `erken u1 h0.3 d5000k\|bozulma,stop,zaman10dk P0.6` | -1.294 | -745 | -477 | 5/12 | 76 | 3.774.551 | -0.01 |
| `kilit60s\|bozulma,erime,baski` | 1.036 | -909 | -722 | 4/12 | 50 | 2.480.017 | -0.03 |
| `kilit60s\|bozulma,erime` | 1.036 | -909 | -822 | 4/12 | 52 | 2.580.034 | -0.03 |
| `kilit60s\|bozulma,baski` | -1.670 | -4.693 | -3.220 | 5/12 | 104 | 5.179.814 | -0.06 |
| `erken u1 h0.3 d1000k\|bozulma,erime,baski,stop,zaman P0.6` | -1.154 | -1.658 | -9.348 | 2/12 | 36 | 1.793.497 | -0.52 |
| `kilit60s\|bozulma` | -3.248 | -7.090 | -9.705 | 5/12 | 152 | 7.598.110 | -0.13 |

İlk 6 gün / son 6 gün sıra korelasyonu 0,82. Tam tablo: cok_gun.csv.
