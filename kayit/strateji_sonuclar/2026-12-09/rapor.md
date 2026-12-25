# Giriş/çıkış kuralları: 9 Aralık 2026

## Kapanış özeti

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 1.099.849 TL | 1.083.844 TL | -16.004 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 612.587 TL | 605.679 TL | -6.909 TL |
| Erken gir (tavana %1), tut | 1.390.826 TL | 1.376.576 TL | -14.250 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 1.390.826 TL | 1.379.682 TL | -11.144 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 1.390.826 TL | 1.381.215 TL | -9.611 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 447.586 TL | 443.282 TL | -4.303 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı (tavanda kilitli kapananlar ~0). Yarın açılışla yeniden hesaplanacak.

**Kısaca:** Bugün bütün kurallar kapanışla zararda; puan filtreli erken giriş -4.303 TL (447.586 TL girişte). Geceye kalan çok sayıda kilitli pozisyon yarın açılışla yeniden sayılacak. Altı günde puan filtresi 8 çiftin 8'inde daha iyi.

## 8 Aralık açılışla yeniden değerlendi

8 Aralık'ta tavanda kilitli kapananlar bugün iyi açtı. Açılışla: kilitte gir + tut -5.454 → +19.292 TL; kilitte gir + bozulma/baskıda sat -6.059 → +5.749 TL; puan filtreli erken giriş (10 dk) -1.518 → +3.471 TL; puan filtreli kilit girişi +7.063 TL.

## Altı gün toplamı (2-8 Aralık ertesi açılışla, 9 Aralık kapanışla)

| Kural | 2 Ara | 3 Ara | 4 Ara | 7 Ara | 8 Ara | 9 Ara | Toplam | Dolum |
|---|---|---|---|---|---|---|---|---|
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/10 dk | -543 | +10.380 | -1.518 | +1.311 | +3.471 | -4.303 | **+8.799** | 32 |
| Kilitte gir + puan ≥ 0,75, bozulma/baskıda sat | 0 | +4.904 | -1.845 | +418 | +7.063 | -4.377 | +6.163 | 15 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/2 dk | -546 | +5.311 | -1.267 | -377 | -1.127 | -2.308 | -314 | 32 |
| Kilitte gir, bozulma/baskıda sat | -1.776 | +5.092 | -3.728 | -6.505 | +5.749 | -6.909 | -8.077 | 62 |
| Erken gir (%1), bozulma/stop/10 dk | +2.805 | +4.169 | -5.965 | -1.822 | -3.233 | -13.962 | -18.009 | 104 |
| Erken gir (%1), bozulma/stop/2 dk | +4.034 | -1.088 | -4.177 | -4.052 | -5.798 | -11.144 | -22.225 | 104 |
| Erken gir (%1), tut | -5.321 | -4.314 | -6.669 | -8.208 | +15 | -14.250 | -38.746 | 104 |
| Kilitte gir, tut | -13.794 | -5.180 | -20.165 | -8.597 | +19.292 | -16.004 | **-44.449** | 88 |

("Erken gir + puan ≥ 0,60, tut" +11.046 TL ile en yüksek toplam; kâğıt robot bu girişi kendi ertesi gün çıkış kurallarıyla kullanıyor.)

## Ne öğrendik

1. **Puan filtresi hâlâ tutarlı** (8/8 çift, 6 gün). Filtreli iki kural toplamda kârda, filtresiz kuralların hepsi zararda.
2. **Bugünün zararı kapanış değerlemesinden:** geceye kalan kilitli pozisyonlar ~0 sayılıyor; 8 Aralık örneğinde açılışla -1.518 TL +3.471 TL'ye döndü.
3. **10 dk zaman çıkışı 2 dk'dan açıkça iyi** (filtreli kuralda +8.799 / -314).
4. **Kural sıralaması tutarlı:** bugün ile önceki günler arası sıra korelasyonu 0,57-0,76 (2 Aralık hariç, o gün kayıt 16:29'da başlamıştı).

Ayrıntı `strateji_islemler.csv`, tüm kombinasyonlar `strateji_ozet.csv`, altı günlük tablo `cok_gun.csv`.
