# Giriş/çıkış kuralları: 21 Aralık 2026

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 1.600.405 TL | 1.578.762 TL | -21.643 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 950.213 TL | 942.779 TL | -7.434 TL |
| Erken gir (tavana %1), tut | 1.491.973 TL | 1.471.166 TL | -20.807 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 1.491.973 TL | 1.478.957 TL | -13.016 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 1.491.973 TL | 1.482.968 TL | -9.005 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 298.251 TL | 295.316 TL | -2.935 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı. Yarın açılışla yeniden hesaplanacak.

**Kısaca:** Tüm kurallar zararda. Puan filtreli erken giriş 6 hisse aldı (298.251 TL, gün sonu 291.074 TL, -7.177 TL), ama bu hisselerin hepsinin açılışı %2'nin altındaydı; kâğıt ve canlı robotun açılış > %2 filtresi onları eledi, robotlar bugün erken bacakta giriş yapmadı. Puan filtresi 14 günde 8/8 çiftte daha iyi.

## 18 Aralık açılışla yeniden değerlendi (eksik gün)

Kilitte gir + tut -18.905 → -16.030 TL. Puan filtreli kurallar 18 Aralık'ta sinyal üretmemişti.

## On dört gün toplam (önceki günler açılışla, bugün kapanışla; *18 Ara eksik gün)

| Kural | 18 Ara* | 21 Ara | 14 gün toplam TL | Artı gün | Dolum | Girilen TL | % |
|---|---|---|---|---|---|---|---|
| `kilit0s\|bozulma,baski P0.75` |  | -2.177 | 9.034 | 7/14 | 48 | 2.362.775 | 0.38 |
| `erken u1 h0.3 d5000k\|yok P0.6` |  | -7.177 | 5.781 | 7/14 | 82 | 4.072.802 | 0.14 |
| `kilit0s\|yok P0.75` |  | -3.829 | 3.927 | 5/14 | 68 | 3.397.871 | 0.12 |
| `erken u1 h0.3 sure60sn\|bozulma,stop,zaman10dk P0.6` |  | -1.238 | -1.633 | 2/14 | 55 | 2.736.792 | -0.06 |
| `kilit60s\|bozulma,erime,baski` | -50 | -979 | -1.752 | 4/14 | 58 | 2.880.090 | -0.06 |
| `kilit60s\|bozulma,erime` | -50 | -979 | -1.852 | 4/14 | 60 | 2.980.107 | -0.06 |
| `erken u1 h0.3 d5000k\|bozulma,stop,zaman10dk P0.6` |  | -2.935 | -3.412 | 5/14 | 82 | 4.072.802 | -0.08 |
| `kilit60s\|bozulma,baski` | -50 | -3.472 | -6.742 | 5/14 | 119 | 5.929.955 | -0.11 |
| `erken u1 h0.3 d1000k\|bozulma,erime,baski,stop,zaman P0.6` |  | -775 | -10.123 | 2/14 | 40 | 1.992.917 | -0.51 |
| `erken u1 h1.0 d250k\|yok` |  | -1.672 | -16.186 | 4/14 | 36 | 1.797.487 | -0.90 |

İlk 7 / son 7 gün sıra korelasyonu 0,72. Tam tablo: cok_gun.csv.
