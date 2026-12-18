# Giriş/çıkış kuralları: 18 Aralık 2026

**Veri uyarısı:** Matriks veri akışı 10:18-16:44 (TR) arasında durdu; kayıt yalnız 09:55-10:18 ve 16:44-18:00'i kapsıyor. Bugünün rakamları eksik günü yansıtır.

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 300.101 TL | 281.196 TL | -18.905 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 100.047 TL | 99.947 TL | -100 TL |
| Erken gir (tavana %1), tut | 249.824 TL | 239.067 TL | -10.756 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 249.824 TL | 248.197 TL | -1.627 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 199.810 TL | 198.615 TL | -1.195 TL |

Puan filtreli kurallar bugün sinyal üretmedi (kayıt boşluğu).

## 17 Aralık açılışla yeniden değerlendi

17 Aralık'ta geceye kalan KUVVA bugün +%2,5 açtı ama aynı gün kapananların zararı baskın: puan filtreli erken gir + tut -12.520 → -13.892 TL.

## On üç gün toplam (önceki günler açılışla, bugün kapanışla; *18 Ara eksik gün)

| Kural | 17 Ara | 18 Ara* | 13 gün toplam TL | Artı gün | Dolum | Girilen TL | % |
|---|---|---|---|---|---|---|---|
| `erken u1 h0.3 d5000k\|yok P0.6` | -13.892 |  | 12.958 | 7/13 | 76 | 3.774.551 | 0.34 |
| `kilit0s\|bozulma,baski P0.75` |  |  | 11.212 | 7/13 | 47 | 2.312.758 | 0.48 |
| `kilit0s\|yok P0.75` |  |  | 7.756 | 5/13 | 66 | 3.297.849 | 0.24 |
| `erken u1 h0.3 sure60sn\|bozulma,stop,zaman10dk P0.6` | -838 |  | -395 | 2/13 | 50 | 2.487.828 | -0.02 |
| `erken u1 h0.3 d5000k\|bozulma,stop,zaman10dk P0.6` | -745 |  | -477 | 5/13 | 76 | 3.774.551 | -0.01 |
| `kilit60s\|bozulma,erime,baski` | -909 | -50 | -772 | 4/13 | 51 | 2.530.042 | -0.03 |
| `kilit60s\|bozulma,erime` | -909 | -50 | -872 | 4/13 | 53 | 2.630.059 | -0.03 |
| `kilit60s\|bozulma,baski` | -4.693 | -50 | -3.270 | 5/13 | 105 | 5.229.839 | -0.06 |
| `erken u1 h0.3 d1000k\|bozulma,erime,baski,stop,zaman P0.6` | -1.658 |  | -9.348 | 2/13 | 36 | 1.793.497 | -0.52 |
| `kilit60s\|bozulma` | -6.079 | -5.147 | -13.841 | 5/13 | 156 | 7.798.172 | -0.18 |

Puan filtresi 8/8 çiftte daha iyi. İlk 6 / son 7 gün sıra korelasyonu 0,81. Tam tablo: cok_gun.csv.
