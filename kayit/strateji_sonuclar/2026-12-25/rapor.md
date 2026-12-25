# Giriş/çıkış kuralları: 25 Aralık 2026

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 918.419 TL | 904.294 TL | -14.124 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 484.732 TL | 481.793 TL | -2.939 TL |
| Erken gir (tavana %1), tut | 1.146.014 TL | 1.121.197 TL | -24.817 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 1.146.014 TL | 1.133.230 TL | -12.784 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 1.146.014 TL | 1.133.922 TL | -12.092 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 349.422 TL | 344.723 TL | -4.700 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı. Yarın açılışla yeniden hesaplanacak.

**Kısaca:** Tüm kurallar zararda. Puan filtreli erken giriş 7 hisse aldı (349.422 TL, gün sonu 337.805 TL); 4'ü tavanda kilitli kapandı, 3'ü bozuldu. Puan filtresi 18 günde hâlâ 8/8 çiftte daha iyi, ama 18 gün toplamında artıda kalan tek kural `kilit0s|bozulma,baski P0.75` (+2.482 TL, girilene göre %0,09). Öne çıkan "erken + P0.6, ertesi gün çıkış" kuralı son 6 işlem gününde ~−19.000 TL ile toplamda −7.895 TL'ye düştü; 15 Aralık'taki varsayılan önerisi artık verilerle desteklenmiyor.

## 24 Aralık açılışla yeniden değerlendi

Kilitte gir + tut -15.699 → +14.831 TL; puan filtreli erken gir + tut -8.104 → -5.737 TL.

## On sekiz gün toplam (önceki günler açılışla, bugün kapanışla; 18 ve 23 Ara eksik gün)

| Kural | 24 Ara | 25 Ara | 18 gün toplam TL | Artı gün | Dolum | Girilen TL | % |
|---|---|---|---|---|---|---|---|
| `kilit0s\|bozulma,baski P0.75` | 0 | -1.870 | 2.482 | 7/18 | 56 | 2.686.046 | 0.09 |
| `erken u1 h0.3 sure60sn\|bozulma,stop,zaman10dk P0.6` | -832 | -3.163 | -4.456 | 2/18 | 63 | 3.136.541 | -0.14 |
| `kilit60s\|bozulma,erime,baski` | -2.864 | -1.252 | -6.194 | 5/18 | 77 | 3.781.398 | -0.16 |
| `kilit60s\|bozulma,erime` | -2.914 | -1.252 | -6.344 | 5/18 | 80 | 3.931.436 | -0.16 |
| `erken u1 h0.3 d5000k\|yok P0.6` | -5.737 | -11.617 | -7.895 | 7/18 | 93 | 4.621.300 | -0.17 |
| `kilit0s\|yok P0.75` | 0 | -3.577 | -8.769 | 5/18 | 77 | 3.816.005 | -0.23 |
| `kilit60s\|yok` | 11.405 | -9.097 | -8.838 | 10/18 | 222 | 11.098.905 | -0.08 |
| `erken u1 h0.3 d5000k\|bozulma,stop,zaman10dk P0.6` | -1.412 | -4.700 | -9.980 | 5/18 | 93 | 4.621.300 | -0.22 |
| `kilit60s\|bozulma,baski` | -4.307 | -2.130 | -14.449 | 6/18 | 150 | 7.411.763 | -0.19 |
| `erken u1 h0.3 d1000k\|bozulma,erime,baski,stop,zaman P0.6` | -435 | -4.619 | -15.176 | 2/18 | 48 | 2.391.894 | -0.63 |

İlk 9 / son 9 gün sıra korelasyonu 0,84. Tam tablo: cok_gun.csv.
