# Giriş/çıkış kuralları: 4 Aralık 2026

## Kapanış özeti

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 549.707 TL | 523.603 TL | -26.104 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 399.710 TL | 394.439 TL | -5.271 TL |
| Erken gir (tavana %1), tut | 646.255 TL | 632.562 TL | -13.693 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 646.255 TL | 640.535 TL | -5.720 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 646.255 TL | 642.755 TL | -3.499 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 149.406 TL | 147.888 TL | -1.518 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı (tavanda kilitli kapananlar ~0). Pazartesi açılışıyla yeniden hesaplanacak.

**Kısaca:** Bugün de filtresiz kuralların hepsi zarar yazdı. Üç günün toplamında tek tutarlı bulgu "tavan tutar mı" puan filtresi: 7 filtreli/filtresiz çiftin 7'sinde filtreli kural daha iyi. En iyisi: tavana %1 kala erken gir, puan_yak1 ≥ 0,60 olsun, kilit bozulursa / %2 stopta / 10 dk'da kilit gelmezse sat. Üç günde +8.320 TL (13 işlem). Bugün bu kural yalnız 3 işlem yaptı, -1.518 TL.

## 3 Aralık açılışla yeniden değerlendi

Dün tavanda kilitli kapanan hisseler bu sabah iyi açıldı (UFUK +%9,9, LYDHO +%5,8, BIGEN +%5, DSTKF +%3,3). Bu yüzden 3 Aralık kapanışta -8.152 TL görünen erken giriş kuralı açılışla -1.088 TL. Kilitte gir + bozulma/baskıda sat -4.009 TL yerine +5.092 TL. Puan filtreli erken giriş (10 dk) +10.380 TL.

## Üç gün toplamı (2 ve 3 Aralık açılışla, 4 Aralık kapanışla)

| Kural | 2 Ara | 3 Ara | 4 Ara | Toplam | Dolum |
|---|---|---|---|---|---|
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/10 dk | -543 | +10.380 | -1.518 | **+8.320** | 13 |
| Erken gir (%1) + puan ≥ 0,60, bozulma/stop/2 dk | -546 | +5.311 | -1.267 | +3.498 | 13 |
| Kilitte gir + puan ≥ 0,75, bozulma/baskıda sat | 0 | +4.904 | -1.845 | +3.059 | 2 |
| Erken gir (%1), bozulma/stop/10 dk | +2.805 | +4.169 | -7.508 | -534 | 40 |
| Kilitte gir, bozulma/baskıda sat | -1.776 | +5.092 | -5.271 | -1.955 | 24 |
| Erken gir (%1), bozulma/stop/2 dk | +4.034 | -1.088 | -5.720 | -2.774 | 40 |
| Erken gir (%1), tut | -5.321 | -4.314 | -13.693 | -23.327 | 40 |
| Kilitte gir, tut | -13.794 | -5.180 | -26.104 | **-45.079** | 34 |

("Erken gir (%1) + puan, tut" +9.852 TL ile en yüksek toplam, ama çıkış kuralı yok ve 2 Aralık'ta -4.106; riskli olduğu için öne çıkarmadım.)

## Ne öğrendik

1. **Puan filtresi tutarlı biçimde işe yarıyor** (7/7 çift, 3 gün). Önerim: 10 gün dolunca hâlâ böyleyse varsayılan giriş kuralını "erken + puan ≥ 0,60" yapmak. Şimdilik varsayılanı değiştirmedim.
2. **Çıkış kuralları 3 günde de zararı kesiyor.** Kilitte gir + tut her gün en kötü ya da en kötüler arasında.
3. **10 dk zaman çıkışı, 2 dk'dan biraz iyi.** Filtreli kuralda 3 günde +8.320 / +3.498, filtresizde -534 / -2.774. Fark, sonradan kilitlenen hisseleri tutmasından geliyor.
4. **Kural sıralaması günden güne hâlâ zayıf tutuyor** (günler arası sıra korelasyonu 0,2 ile 0,34 arası). Üç gün az; parametre seçmek için en az 10 gün bekliyorum.

Bugün tavana %5'ten yakın 68 hisse kaydedildi. İşlem ayrıntısı `strateji_islemler.csv`, tüm kombinasyonlar `strateji_ozet.csv`.
