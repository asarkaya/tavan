# Giriş/çıkış kuralları: 3 Aralık 2026

## Kapanış özeti

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 849.613 TL | 830.877 TL | -18.736 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 549.528 TL | 545.518 TL | -4.009 TL |
| Erken gir (tavana %1), tut | 943.991 TL | 929.625 TL | -14.366 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 943.991 TL | 935.839 TL | -8.152 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 943.991 TL | 939.099 TL | -4.892 TL |

Bugün geceye kalan pozisyonlar şimdilik kapanış fiyatıyla sayıldı. Tavanda kilitli kapananlar bu yüzden ~0 görünüyor; yarın akşamki raporda yarınki açılış fiyatıyla yeniden hesaplanacak.

**Kısaca:** Bugün ilk tam gün (10:00-18:00) kaydı: tavana %5'ten yakın 96 hisse. Hiçbir kural bugünü kapanış itibarıyla kârla kapatmadı. Dünün en iyisi olan erken giriş (tavana %1, duvar ≤ 5M TL, bozulma/stop/zaman çıkışı) bugün 19 giriş ve -8.152 TL. Kilitte kuyruğa girip tutmak yine en kötüsü: -18.736 TL (GZNMI -%12,7).

## Ne öğrendik

1. **Çıkış kuralları ikinci gün de zararı kesti.** Kilitte gir + tut: -18.736 TL. Aynı giriş + bozulma/baskı çıkışı: -4.009 TL. İki günde de aynı yön.
2. **2 dakikalık zaman kuralı bugün pahalıya patladı.** Erken girişte 2 dk içinde kilit gelmeyince satılan ANELE, BULGS, GOLDA, LYDYE ve UFUK, daha sonra tavana kilitlendi ve tavanda kapandı. Dün aynı kural kilitlenmeyenleri küçük zararla temizlemişti. Süreyi uzatmak (ör. 5-10 dk) ya da "fiyat tavana yakın durdukça bekle" gibi bir koşul yarın ızgaraya eklenecek.
3. **Satış duvarı eşiği 5M TL bugün fazla gevşekti.** Aynı kuralın 1M TL'lik hali (bütün çıkış kurallarıyla) bugün -121 TL ile en iyisi, iki günün toplamında da (-656 TL) en iyisi.
4. **Kural sıralaması günden güne pek tutmuyor** (iki gün arasında sıra korelasyonu 0,5). İki gün, karar vermek için çok az. Tutarlı olan tek şey: çıkış kuralı olmayan her kombinasyon iki gün de büyük zarar yazdı.

## İki gün toplamı (2 Aralık açılışla, 3 Aralık kapanışla)

| Kural | 2 Aralık | 3 Aralık | Toplam |
|---|---|---|---|
| Erken gir (tavana %1, duvar ≤ 1M), tüm çıkışlar | -535 | -121 | **-656** |
| Erken gir (tavana %1, duvar ≤ 5M), bozulma/stop/zaman | +4.034 | -8.152 | -4.118 |
| Erken gir (tavana %1, duvar ≤ 5M), tüm çıkışlar | +1.507 | -4.892 | -3.386 |
| Kilitte gir, bozulma/baskıda sat | -1.776 | -4.009 | -5.786 |
| Erken gir (tavana %1, duvar ≤ 5M), tut | -5.321 | -14.366 | -19.687 |
| Kilitte gir, tut | -13.794 | -18.736 | **-32.531** |

Tam liste `strateji_ozet.csv`, işlem bazında hikâye `strateji_islemler.csv`.

## Ek (akşam): "tavan tutar mı" puan filtresi ve 10 dk zaman çıkışı

Puan filtresi şu: kilit girişinde puan_degme ≥ 0,75, erken girişte puan_yak1 ≥ 0,60 (tahmin/ araştırması, model bu günleri görmedi). Toplam TL'de 2 Aralık ertesi açılışla, 3 Aralık kapanışla değerlendi.

| Kural | Filtresiz (2 gün) | Puan filtreli (2 gün) |
|---|---|---|
| Kilitte gir, tut | -32.531 (23 dolum) | -2.678 (2 dolum) |
| Kilitte gir, bozulma/baskıda sat | -5.786 | -50 |
| Erken gir (%1, 5M), tut | -19.687 | -5.057 |
| Erken gir (%1, 5M), bozulma/stop/zaman 2 dk | -4.118 | -2.299 |
| Erken gir (%1, 5M), bozulma/stop/zaman 10 dk | -5.044 | -2.181 |
| Erken gir (%3, 5M), bozulma/stop/zaman 10 dk | -13.716 | -1.571 |
| Erken gir (%1, 1M), tüm çıkışlar | -656 | -716 |

- Filtre zararı her çiftte azaltıyor, ama büyük kısmı daha az işlem yapılmasından geliyor. Filtre 2 Aralık'ın kazananları AKENR ve ASUZU'yu da eledi. İki günle filtrenin işlem başına getiriyi artırıp artırmadığı belli değil.
- 10 dk zaman çıkışı 2 dk'ya göre net bir iyileşme getirmedi (3 Aralık -7.849 / -8.152, 2 Aralık +2.805 / +4.034).
- Bugünkü geceye kalanlar yarın açılışla yeniden hesaplanınca tablo değişecek; özellikle "tut" kuralları.
