# Giriş/çıkış kuralları: 16 Aralık 2026

## Kapanış özeti

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 900.281 TL | 859.509 TL | -40.773 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 550.192 TL | 543.534 TL | -6.658 TL |
| Erken gir (tavana %1), tut | 1.144.099 TL | 1.082.399 TL | -61.700 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 1.144.099 TL | 1.130.189 TL | -13.910 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 1.144.099 TL | 1.132.266 TL | -11.833 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 248.864 TL | 247.569 TL | -1.294 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı. Yarın açılışla yeniden hesaplanacak.

**Kısaca:** Filtresiz kurallar bugün ağır zararda (erken gir + tut -61.700 TL); puan filtreli kurallar küçük zararda (-1.294 ile -4.482 TL). On bir günde puan filtresi 8 çiftin 8'inde daha iyi.

## 15 Aralık açılışla yeniden değerlendi

15 Aralık'ta geceye kalanlar bugün yukarı açtı: erken gir + tut -10.042 → +8.255 TL; kilitte gir + tut -24.068 → -1.733 TL; puan filtreli erken giriş (10 dk) -3.082 → +1.180 TL; puan filtreli erken gir + tut +3.631 TL.

## On bir gün toplamı (2-15 Aralık ertesi açılışla, 16 Aralık kapanışla)

| Kural | 15 Ara | 16 Ara | 11 gün toplam | Artı gün | Dolum | Girilene göre |
|---|---|---|---|---|---|---|
| Erken gir (%1) + puan ≥ 0,60, tut (önerilen varsayılan) | +3.631 | -4.482 | **+27.401** | 7 | 72 | %+0,8 |
| Kilitte gir + puan ≥ 0,75, bozulma/baskıda sat | -3.880 | -1.298 | +9.185 | 6 | 47 | %+0,4 |
| Kilitte gir + puan ≥ 0,75, tut | -6.614 | -3.428 | +6.759 | 5 | 66 | %+0,2 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/10 dk | +1.180 | -1.294 | +268 | 5 | 72 | %+0,0 |
| Kilitte gir, bozulma/baskıda sat | -5.123 | -6.658 | -21.564 | 4 | 131 | %-0,3 |
| Kilitte gir, tut | -1.733 | -40.773 | -33.301 | 4 | 193 | %-0,3 |
| Erken gir (%1), tut | +8.255 | -61.700 | -47.199 | 5 | 226 | %-0,4 |
| Erken gir (%1), bozulma/stop/10 dk | -8.167 | -17.176 | **-75.327** | 2 | 226 | %-0,7 |

## Ne öğrendik

1. **Puan filtresi 11 günde de tutarlı** (8/8 çift). Bugün farkı en net gördüğümüz gün: filtresiz erken giriş 1,14 milyon TL ile -61.700, filtreli 248 bin TL ile birkaç bin TL.
2. **Önerilen varsayılan (erken + puan ≥ 0,60, ertesi gün çıkışı)** 11 günün 7'sinde artı, toplam +27.401 TL. Bugünkü -4.482'nin bir kısmı geceye kalanların kapanışla sayılmasından; yarın açılışla netleşecek.

Ayrıntı `strateji_islemler.csv`, tüm kombinasyonlar `strateji_ozet.csv`, on bir günlük tablo `cok_gun.csv`.
