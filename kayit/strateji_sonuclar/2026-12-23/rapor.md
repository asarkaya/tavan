# Giriş/çıkış kuralları: 23 Aralık 2026

**Veri uyarısı:** Matriks (kayıt ve canlı robot) bugün 14:20'de (TR) başladı; sabah ve açılış seansı kaydı yok. Rakamlar yalnız 14:20-18:00 penceresini yansıtır.

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 300.107 TL | 293.511 TL | -6.597 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 261.300 TL | 255.431 TL | -5.869 TL |
| Erken gir (tavana %1), tut | 447.693 TL | 438.707 TL | -8.986 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 447.693 TL | 444.217 TL | -3.476 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 447.693 TL | 444.217 TL | -3.476 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 49.723 TL | 49.267 TL | -456 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı. Yarın açılışla yeniden hesaplanacak.

**Canlı robot notu:** HURGZ (22 Ara girişi) bugün tavanda açmadı (açılış 3,99, tavan 4,26). Robot açılışta çalışmadığı için D+1 10:30 satışı yapamadı ve pozisyonu 18:00'de 3,50'den kapattı (−4.839 TL). Kurala göre 10:00-10:30 satışı ~3,60-3,65 olurdu (≈ −3.200 ile −3.500 TL; Yahoo 5 dk).

## 22 Aralık açılışla yeniden değerlendi

Kilitte gir + tut -8.238 → +2.592 TL; kilitte gir + tut P0.75 -7.988 → -6.997 TL.

## On altı gün toplam (önceki günler açılışla, bugün kapanışla; 18 ve *23 Ara eksik gün)

| Kural | 22 Ara | 23 Ara* | 16 gün toplam TL | Artı gün | Dolum | Girilen TL | % |
|---|---|---|---|---|---|---|---|
| `erken u1 h0.3 d5000k\|yok P0.6` |  | -793 | 10.850 | 7/16 | 83 | 4.122.525 | 0.26 |
| `kilit0s\|bozulma,baski P0.75` | -4.682 |  | 4.352 | 7/16 | 51 | 2.512.763 | 0.17 |
| `erken u1 h0.3 sure60sn\|bozulma,stop,zaman10dk P0.6` |  |  | -461 | 2/16 | 55 | 2.736.792 | -0.02 |
| `kilit60s\|bozulma,erime,baski` | 1.562 | -1.889 | -2.079 | 5/16 | 62 | 3.080.156 | -0.07 |
| `kilit60s\|bozulma,erime` | 1.562 | -1.889 | -2.179 | 5/16 | 64 | 3.180.173 | -0.07 |
| `erken u1 h0.3 d5000k\|bozulma,stop,zaman10dk P0.6` |  | -456 | -3.869 | 5/16 | 83 | 4.122.525 | -0.09 |
| `kilit0s\|yok P0.75` | -6.997 |  | -5.192 | 5/16 | 72 | 3.597.882 | -0.14 |
| `kilit60s\|bozulma,baski` | 631 | -1.900 | -8.011 | 6/16 | 127 | 6.291.290 | -0.13 |
| `erken u1 h0.3 d1000k\|bozulma,erime,baski,stop,zaman P0.6` |  |  | -10.123 | 2/16 | 40 | 1.992.917 | -0.51 |
| `kilit60s\|yok` | 9.107 | -2.499 | -17.284 | 8/16 | 190 | 9.498.655 | -0.18 |

Puan filtresi 8/8 çiftte daha iyi. İlk 8 / son 8 gün sıra korelasyonu 0,84. Tam tablo: cok_gun.csv.
