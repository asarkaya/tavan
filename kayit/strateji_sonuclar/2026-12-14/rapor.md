# Giriş/çıkış kuralları: 14 Aralık 2026

## Kapanış özeti

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 1.648.410 TL | 1.641.349 TL | -7.061 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 1.200.385 TL | 1.193.066 TL | -7.319 TL |
| Erken gir (tavana %1), tut | 2.085.647 TL | 2.080.837 TL | -4.809 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 2.085.647 TL | 2.070.464 TL | -15.183 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 2.035.623 TL | 2.024.793 TL | -10.830 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 892.683 TL | 885.529 TL | -7.154 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı. Yarın açılışla yeniden hesaplanacak.

**Kısaca:** Yoğun gün (filtresiz erken giriş 2 milyon TL girdi), bütün kurallar kapanışla zararda. 11 Aralık açılışla artıya döndü. Dokuz günde puan filtresi 8 çiftin 8'inde daha iyi.

## 11 Aralık açılışla yeniden değerlendi

11 Aralık'ta geceye kalanlar bugün yukarı açtı: kilitte gir + tut -808 → +16.750 TL; erken gir + tut -794 → +14.467 TL; kilitte gir + bozulma/baskıda sat -770 → +2.238 TL; puan filtreli kilit girişi +1.969 TL.

## Dokuz gün toplamı (2-11 Aralık ertesi açılışla, 14 Aralık kapanışla)

| Kural | 11 Ara | 14 Ara | 9 gün toplam | Artı gün | Dolum |
|---|---|---|---|---|---|
| Kilitte gir + puan ≥ 0,75, bozulma/baskıda sat | +1.969 | -2.302 | **+10.888** | 5 | 36 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/10 dk | -1.225 | -7.154 | +382 | 4 | 61 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/2 dk | -649 | -5.268 | -11.229 | 2 | 61 |
| Kilitte gir, bozulma/baskıda sat | +2.238 | -7.319 | -15.462 | 4 | 107 |
| Kilitte gir, tut | +16.750 | -7.061 | -41.388 | 3 | 152 |
| Erken gir (%1), tut | +14.467 | -4.809 | -41.984 | 3 | 181 |
| Erken gir (%1), bozulma/stop/10 dk | -9.286 | -16.955 | -49.984 | 2 | 181 |
| Erken gir (%1), bozulma/stop/2 dk | -5.074 | -15.183 | **-50.810** | 1 | 181 |

Önceki günlerin sütunları `cok_gun.csv` ve önceki raporlarda. ("Erken gir + puan ≥ 0,60, tut" +12.527 TL, kâğıt robotun giriş kuralı.)

## Ne öğrendik

1. **Puan filtresi 9 günde de tutarlı** (8/8 çift). Filtresiz kuralların hepsi -15 ile -51 bin TL zararda.
2. **Öne çıkan değişti:** "erken + puan ≥ 0,60 + 10 dk" kârının çoğunu geri verdi (+382 TL); "kilit + puan ≥ 0,75 + bozulma/baskı" +10.888 TL ile istikrarlı (9 günde 5 artı gün, 36 dolum). Yarın 10. gün; varsayılan önerisini yarınki rapora göre yapacağım.
3. **Çıkış kurallarının erken girişte maliyeti var:** erken girişte "tut" (ertesi açılışta sat) çıkış kurallı versiyonlardan iyi; kilit girişinde tersi.

Ayrıntı `strateji_islemler.csv`, tüm kombinasyonlar `strateji_ozet.csv`, dokuz günlük tablo `cok_gun.csv`.
