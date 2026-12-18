# Giriş/çıkış kuralları: 11 Aralık 2026

## Kapanış özeti

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 699.895 TL | 699.087 TL | -808 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 399.624 TL | 398.854 TL | -770 TL |
| Erken gir (tavana %1), tut | 696.562 TL | 695.768 TL | -794 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 696.562 TL | 690.886 TL | -5.676 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 696.562 TL | 690.882 TL | -5.680 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 99.494 TL | 98.269 TL | -1.225 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı. Pazartesi açılışla yeniden hesaplanacak.

**Kısaca:** Sakin bir gün: bütün kurallar küçük zararda. Puan filtreli erken giriş yalnız 99 bin TL ile girdi, -1.225 TL. 10 Aralık açılışla daha da kötüleşti (geceye kalanlar aşağı açtı). Sekiz günde puan filtresi 8 çiftin 8'inde daha iyi.

## 10 Aralık açılışla yeniden değerlendi

10 Aralık'ta geceye kalan pozisyonlar bugün aşağı açtı: kilitte gir + tut -27.453 → -35.865 TL; erken gir + tut -33.266 → -41.964 TL. Puan filtreli erken giriş (10 dk) değişmedi (-7.448 TL, geceye pozisyon kalmamıştı).

## Sekiz gün toplamı (2-10 Aralık ertesi açılışla, 11 Aralık kapanışla)

| Kural | 10 Ara | 11 Ara | 8 gün toplam | Dolum |
|---|---|---|---|---|
| Kilitte gir + puan ≥ 0,75, bozulma/baskıda sat | -2.336 | -259 | **+10.962** | 25 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/10 dk | -7.448 | -1.225 | +7.536 | 43 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/2 dk | -7.443 | -649 | -5.961 | 43 |
| Kilitte gir, bozulma/baskıda sat | -9.697 | -770 | -11.151 | 83 |
| Erken gir (%1), bozulma/stop/10 dk | -15.243 | -9.888 | -33.632 | 139 |
| Erken gir (%1), bozulma/stop/2 dk | -12.871 | -5.676 | -36.229 | 139 |
| Kilitte gir, tut | -35.865 | -808 | -51.884 | 119 |
| Erken gir (%1), tut | -41.964 | -794 | **-52.435** | 139 |

Önceki günlerin sütunları `cok_gun.csv` ve önceki raporlarda. ("Erken gir + puan ≥ 0,60, tut" +12.434 TL.)

## Ne öğrendik

1. **Puan filtresi 8 günde de tutarlı** (8/8 çift). Filtreli iki kural toplamda kârda, filtresizlerin hepsi zararda (−11 ile −52 bin TL).
2. **İleriye dönük sıralama:** 10 gün dolunca (15 Aralık) varsayılan önerisini yapacağım; şu an hem "kilit + puan ≥ 0,75 + bozulma/baskı" hem "erken + puan ≥ 0,60 + 10 dk" aday.
3. **Kural sıralaması dalgalı:** bugün ile önceki günler arası sıra korelasyonu −0,24 ile 0,79 arası.

Ayrıntı `strateji_islemler.csv`, tüm kombinasyonlar `strateji_ozet.csv`, sekiz günlük tablo `cok_gun.csv`.
