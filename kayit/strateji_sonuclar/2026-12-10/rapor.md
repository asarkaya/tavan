# Giriş/çıkış kuralları: 10 Aralık 2026

## Kapanış özeti

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 850.164 TL | 822.711 TL | -27.453 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 650.162 TL | 644.018 TL | -6.144 TL |
| Erken gir (tavana %1), tut | 1.044.588 TL | 1.011.321 TL | -33.266 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 1.044.588 TL | 1.030.538 TL | -14.050 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 994.569 TL | 984.995 TL | -9.574 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 447.751 TL | 440.303 TL | -7.448 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı (tavanda kilitli kapananlar ~0). Yarın açılışla yeniden hesaplanacak.

**Kısaca:** Bugün bütün kurallar kapanışla zararda; en az zarar puan filtreli kilit girişi. 9 Aralık açılışla güçlü döndü. Yedi günde puan filtresi 8 çiftin 8'inde daha iyi.

## 9 Aralık açılışla yeniden değerlendi

9 Aralık'ta kilitli kapananlar bugün yukarı açtı. Açılışla: kilitte gir + tut -16.004 → +13.234 TL; erken gir + tut -14.250 → +14.819 TL; puan filtreli erken giriş (10 dk) -4.303 → +3.107 TL; puan filtreli erken gir + tut +20.068 TL.

## Yedi gün toplamı (2-9 Aralık ertesi açılışla, 10 Aralık kapanışla)

| Kural | 2 Ara | 3 Ara | 4 Ara | 7 Ara | 8 Ara | 9 Ara | 10 Ara | Toplam | Dolum |
|---|---|---|---|---|---|---|---|---|---|
| Kilitte gir + puan ≥ 0,75, bozulma/baskıda sat | 0 | +4.904 | -1.845 | +418 | +7.063 | +3.017 | -2.336 | **+11.221** | 22 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/10 dk | -543 | +10.380 | -1.518 | +1.311 | +3.471 | +3.107 | -7.448 | +8.761 | 41 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/2 dk | -546 | +5.311 | -1.267 | -377 | -1.127 | +136 | -7.443 | -5.312 | 41 |
| Kilitte gir, bozulma/baskıda sat | -1.776 | +5.092 | -3.728 | -6.505 | +5.749 | +485 | -6.144 | -6.827 | 75 |
| Erken gir (%1), bozulma/stop/10 dk | +2.805 | +4.169 | -5.965 | -1.822 | -3.233 | -4.454 | -16.422 | -24.922 | 125 |
| Erken gir (%1), bozulma/stop/2 dk | +4.034 | -1.088 | -4.177 | -4.052 | -5.798 | -6.601 | -14.050 | -31.732 | 125 |
| Kilitte gir, tut | -13.794 | -5.180 | -20.165 | -8.597 | +19.292 | +13.234 | -27.453 | -42.664 | 105 |
| Erken gir (%1), tut | -5.321 | -4.314 | -6.669 | -8.208 | +15 | +14.819 | -33.266 | **-42.944** | 125 |

("Erken gir + puan ≥ 0,60, tut" +18.378 TL ile en yüksek toplam; kâğıt robot bu girişi kendi ertesi gün çıkış kurallarıyla kullanıyor. Bugünkü -13.456 TL'nin çoğu geceye kalan kilitli pozisyonların ~0 sayılmasından.)

## Ne öğrendik

1. **Puan filtresi hâlâ tutarlı** (8/8 çift, 7 gün). Filtreli iki kural toplamda kârda; filtresizlerin hepsi zararda.
2. **Kapanış değerlemesi her gün aşağı yanıltıyor:** son üç günde geceye kalanlar ertesi açılışta toplamı belirgin biçimde yukarı taşıdı.
3. **Kural sıralaması bugün dağınık:** önceki günlerle sıra korelasyonu 0,04-0,69.

Kâğıt robot bugün çalışamadı: Yahoo 10 Aralık günlük çubuğunu boş döndürüyor (akşam tekrar denenecek).

Ayrıntı `strateji_islemler.csv`, tüm kombinasyonlar `strateji_ozet.csv`, yedi günlük tablo `cok_gun.csv`.
