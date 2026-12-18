# Giriş/çıkış kuralları: 8 Aralık 2026

## Kapanış özeti

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 1.000.329 TL | 994.874 TL | -5.454 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 800.242 TL | 794.182 TL | -6.059 TL |
| Erken gir (tavana %1), tut | 1.142.513 TL | 1.128.630 TL | -13.883 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 1.142.513 TL | 1.132.506 TL | -10.007 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 1.142.513 TL | 1.133.109 TL | -9.405 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 246.848 TL | 245.329 TL | -1.518 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı (tavanda kilitli kapananlar ~0). Yarın açılışla yeniden hesaplanacak.

**Kısaca:** Bugün yine bütün kurallar zararda; en az zarar puan filtreli erken giriş (-1.518 TL). Filtresiz erken giriş bugün çok fazla hisseye girdi (1,14 milyon TL), -10 ile -14 bin TL zarar. Beş günde puan filtresi 8 çiftin 8'inde daha iyi; filtresiz hiçbir kural kârda değil.

## 7 Aralık açılışla yeniden değerlendi

7 Aralık'ta tavanda kapanan BIGEN ve KTLEV bugün yukarı açtı; puan filtreli erken giriş (10 dk) -1.211 → +1.311 TL. Filtresiz kurallar açılışla biraz daha kötüleşti (kilitte gir + tut -5.294 → -8.597 TL).

## Beş gün toplamı (2-7 Aralık ertesi açılışla, 8 Aralık kapanışla)

| Kural | 2 Ara | 3 Ara | 4 Ara | 7 Ara | 8 Ara | Toplam | Dolum |
|---|---|---|---|---|---|---|---|
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/10 dk | -543 | +10.380 | -1.518 | +1.311 | -1.518 | **+8.112** | 23 |
| Kilitte gir + puan ≥ 0,75, bozulma/baskıda sat | 0 | +4.904 | -1.845 | +418 | -100 | +3.377 | 8 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/2 dk | -546 | +5.311 | -1.267 | -377 | -1.127 | +1.994 | 23 |
| Kilitte gir, bozulma/baskıda sat | -1.776 | +5.092 | -3.728 | -6.505 | -6.059 | -12.977 | 49 |
| Erken gir (%1), bozulma/stop/10 dk | +2.805 | +4.169 | -5.965 | -1.822 | -12.433 | -13.246 | 76 |
| Erken gir (%1), bozulma/stop/2 dk | +4.034 | -1.088 | -4.177 | -4.052 | -10.007 | -15.291 | 76 |
| Erken gir (%1), tut | -5.321 | -4.314 | -6.669 | -8.208 | -13.883 | -38.394 | 76 |
| Kilitte gir, tut | -13.794 | -5.180 | -20.165 | -8.597 | -5.454 | **-53.191** | 66 |

## Ne öğrendik

1. **Puan filtresi hâlâ tutarlı** (8/8 çift, 5 gün). Filtreli üç kural toplamda kârda, filtresizlerin hepsi zararda. 10 gün dolunca varsayılanı "erken + puan ≥ 0,60" yapmayı önereceğim.
2. **Kâr tek günden geliyor:** filtreli en iyi kuralın +8.112 TL'sinin +10.380'i 3 Aralık'tan. Diğer dört günün toplamı -2.268 TL. Bu yüzden henüz kârlı bir kural bulduk diyemiyoruz.
3. **Kural sıralaması tutarlılaşıyor:** son günler arası sıra korelasyonu 0,72-0,81.

Bugün tavana %5'ten yakın 52 hisse işlem gördü. Ayrıntı `strateji_islemler.csv`, tüm kombinasyonlar `strateji_ozet.csv`, beş günlük tablo `cok_gun.csv`.
