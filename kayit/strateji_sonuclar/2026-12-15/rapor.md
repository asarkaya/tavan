# Giriş/çıkış kuralları: 15 Aralık 2026 (10. gün)

## Kapanış özeti

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 1.147.960 TL | 1.123.893 TL | -24.068 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 647.815 TL | 636.245 TL | -11.571 TL |
| Erken gir (tavana %1), tut | 1.093.768 TL | 1.083.725 TL | -10.042 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 1.093.768 TL | 1.080.932 TL | -12.836 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 943.699 TL | 935.893 TL | -7.806 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 297.898 TL | 294.817 TL | -3.082 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı. Yarın açılışla yeniden hesaplanacak.

## 14 Aralık açılışla yeniden değerlendi

14 Aralık'ta geceye kalanlar bugün güçlü açtı: kilitte gir + tut -7.061 → +43.531 TL; erken gir + tut -4.809 → +43.421 TL; puan filtreli kilit + tut +23.874 TL; puan filtreli erken + tut +12.482 TL.

## On gün toplamı (2-14 Aralık ertesi açılışla, 15 Aralık kapanışla)

| Kural | İlk 5 gün | Son 5 gün | 10 gün toplam | Artı gün | Dolum | Girilene göre |
|---|---|---|---|---|---|---|
| Erken gir (%1) + puan ≥ 0,60, tut (ertesi gün sat) | +11.766 | +9.371 | **+21.137** | 6 | 67 | %+0,6 |
| Kilitte gir + puan ≥ 0,75, bozulma/baskıda sat | +10.539 | -5.494 | +5.045 | 6 | 43 | %+0,2 |
| Kilitte gir + puan ≥ 0,75, tut | -10.559 | +14.958 | +4.399 | 5 | 61 | %+0,1 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/10 dk | +13.102 | -15.801 | -2.699 | 4 | 67 | %-0,1 |
| Erken gir (%1), tut | -24.496 | +20.700 | -3.796 | 4 | 203 | %-0,0 |
| Kilitte gir, tut | -28.445 | +13.582 | -14.863 | 4 | 175 | %-0,2 |
| Kilitte gir, bozulma/baskıda sat | -1.169 | -20.185 | -21.354 | 4 | 120 | %-0,4 |
| Erken gir (%1), bozulma/stop/10 dk | -4.046 | -57.658 | -61.704 | 2 | 203 | %-0,6 |

## On günün sonucu

1. **Puan filtresi 10 günde de tutarlı:** 8 filtreli/filtresiz çiftin 8'inde filtreli daha iyi. Bu, on günde değişmeyen tek bulgu.
2. **Erken girişte gün içi çıkış kuralları zarar ettiriyor.** "Erken + puan ≥ 0,60" girişi, ertesi gün çıkışıyla iki yarıda da kârda (+11.766 / +9.371); aynı giriş bozulma/stop/10 dk çıkışıyla son 5 günde -15.801. Bozulma çıkışı kısa açılmalarda satıp sonradan kilitlenenleri kaçırıyor (5 Aralık süpürme analizindeki bulgu).
3. **Öneri:** varsayılanı "erken (tavana %1, hız ≥ %0,3/30 sn, duvar ≤ 5 M TL) + puan ≥ 0,60, gün içi çıkış yok, ertesi gün kurallarıyla çık" yapmak. Bu, kâğıt robotun zaten kullandığı giriş/çıkış. Kilitte giriş için puan ≥ 0,75 kalsın; çıkış kuralı iki yarıda ters döndüğü için henüz seçilemez.
4. **Kural sıralaması orta tutarlı:** ilk 5 gün ile son 5 günün kural sıralaması korelasyonu 0,42. Kesin seçim için veri hâlâ az (10 gün, 67 dolum).

Ayrıntı `strateji_islemler.csv`, tüm kombinasyonlar `strateji_ozet.csv`, on günlük tablo `cok_gun.csv` (yuzde = toplam / girilen).
