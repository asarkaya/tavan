# Giriş/çıkış kuralları: 7 Aralık 2026

## Kapanış özeti

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 600.033 TL | 594.738 TL | -5.294 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 450.130 TL | 446.085 TL | -4.046 TL |
| Erken gir (tavana %1), tut | 646.250 TL | 638.618 TL | -7.631 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 646.250 TL | 642.197 TL | -4.052 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 646.250 TL | 642.378 TL | -3.872 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 248.003 TL | 246.792 TL | -1.211 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı (tavanda kilitli kapananlar ~0). Yarın açılışla yeniden hesaplanacak.

**Kısaca:** Bugün bütün kurallar küçük zarar yazdı; en az zarar yine puan filtreli erken giriş (-1.211 TL, 248 bin TL girişte). Dört günün toplamında puan filtresi 8 filtreli/filtresiz çiftin 8'inde daha iyi. Filtresiz kuralların hiçbiri dört günde kârda değil.

## 4 Aralık açılışla yeniden değerlendi

4 Aralık'ta tavanda kilitli kapanan hisseler bugün ortalama +%2,2 açtı, bozulanlar −%10,9. Açılışla: kilitte gir + tut -26.104 → -20.165 TL; erken gir + tut -13.693 → -6.669 TL. Puan filtreli erken giriş (10 dk) değişmedi: -1.518 TL (geceye pozisyon kalmamıştı).

## Dört gün toplamı (2, 3, 4 Aralık ertesi açılışla, 7 Aralık kapanışla)

| Kural | 2 Ara | 3 Ara | 4 Ara | 7 Ara | Toplam | Dolum |
|---|---|---|---|---|---|---|
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/10 dk | -543 | +10.380 | -1.518 | -1.211 | **+7.108** | 18 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/2 dk | -546 | +5.311 | -1.267 | -377 | +3.121 | 18 |
| Kilitte gir + puan ≥ 0,75, bozulma/baskıda sat | 0 | +4.904 | -1.845 | -2.105 | +954 | 6 |
| Kilitte gir, bozulma/baskıda sat | -1.776 | +5.092 | -3.728 | -4.046 | -4.458 | 33 |
| Erken gir (%1), bozulma/stop/10 dk | +2.805 | +4.169 | -5.965 | -5.954 | -4.945 | 53 |
| Erken gir (%1), bozulma/stop/2 dk | +4.034 | -1.088 | -4.177 | -4.052 | -5.283 | 53 |
| Erken gir (%1), tut | -5.321 | -4.314 | -6.669 | -7.631 | -23.935 | 53 |
| Kilitte gir, tut | -13.794 | -5.180 | -20.165 | -5.294 | **-44.434** | 46 |

("Erken gir + puan ≥ 0,60, tut" +10.879 TL ile en yüksek toplam, ama çıkış kuralı yok; 2 ve 7 Aralık'ta zararda. Kâğıt robot bu girişi kendi ertesi gün çıkış kurallarıyla kullanıyor.)

## Ne öğrendik

1. **Puan filtresi hâlâ tutarlı** (8/8 çift, 4 gün). 10 gün dolunca hâlâ böyleyse varsayılan giriş "erken + puan ≥ 0,60" olacak. Varsayılan değişmedi.
2. **Çıkış kuralları dört günde de zararı kesiyor.** Kilitte gir + tut toplamda en kötü.
3. **Kural sıralaması günden güne biraz daha tutarlı:** günler arası sıra korelasyonu 0,15 ile 0,60 arası (son iki gün 0,60). Hâlâ az veri.

Bugün tavana %5'ten yakın 58 hisse kaydedildi. Ayrıntı `strateji_islemler.csv`, tüm kombinasyonlar `strateji_ozet.csv`, dört günlük tablo `cok_gun.csv`.
