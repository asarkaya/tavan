# Giriş/çıkış kuralları: 24 Aralık 2026

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş).

| Kural | Girilen para | Gün sonu elde olan | Fark |
|---|---|---|---|
| Kilitte kuyruğa gir, tut | 1.450.185 TL | 1.434.486 TL | -15.699 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 1.068.978 TL | 1.062.140 TL | -6.838 TL |
| Erken gir (tavana %1), tut | 2.239.355 TL | 2.203.903 TL | -35.452 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 2.239.355 TL | 2.210.841 TL | -28.514 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 2.189.461 TL | 2.164.697 TL | -24.763 TL |
| Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat | 149.352 TL | 147.941 TL | -1.412 TL |

Bugün geceye kalan pozisyonlar kapanış fiyatıyla sayıldı. Yarın açılışla yeniden hesaplanacak.

**Kısaca:** Tüm kurallar zararda; puan filtreli erken giriş 3 hisse aldı (149.352 TL, gün sonu 141.249 TL). Puan filtresi 17 günde 8/8 çiftte daha iyi.

## Hazırlık verisi: boş XU100 getirisi (m_xu100_r1)

23 Ara akşamı Yahoo, XU100'ün 22 Ara kapanışını boş döndürdü; 24 Ara hazırlık dosyasında dünkü XU100 getirisi bütün hisselerde boştu. Bu akşamdan itibaren boş endeks barları önceki indirmelerden dolduruluyor (strateji/komut/endeks_yama.py); 25 Ara dosyasında alan 625/625 dolu.

Bugünkü etki (robotun 24 Ara modeli, canlı açılış fiyatları, alan boş / dolu): puan_degme ortalama +0,011 (en çok +0,023) daha yüksek olurdu, puan_yak1 ortalama −0,004. Açılışı > %2 olanlarda kuyruk adaylarına SEKUR eklenirdi; erken adaylardan ISYAT, KSTUR, TRILC çıkardı. Bugün yapılan sanal girişlerin (POLHO, KARTN erken; TRILC kuyruk, dolmadı) hiçbiri değişmezdi. Ayrıntı: robot/canli/2026-12-24/xu100_r1_etki.csv.

## 23 Aralık açılışla yeniden değerlendi (eksik gün)

Kilitte gir + tut -6.597 → +4.460 TL; puan filtreli erken gir + tut -793 → -2.184 TL.

## On yedi gün toplam (önceki günler açılışla, bugün kapanışla; 18 ve *23 Ara eksik gün)

| Kural | 23 Ara* | 24 Ara | 17 gün toplam TL | Artı gün | Dolum | Girilen TL | % |
|---|---|---|---|---|---|---|---|
| `kilit0s\|bozulma,baski P0.75` |  | 0 | 4.352 | 7/17 | 51 | 2.512.763 | 0.17 |
| `erken u1 h0.3 d5000k\|yok P0.6` | -2.184 | -8.104 | 1.356 | 7/17 | 86 | 4.271.878 | 0.03 |
| `erken u1 h0.3 sure60sn\|bozulma,stop,zaman10dk P0.6` |  | -832 | -1.293 | 2/17 | 57 | 2.836.407 | -0.05 |
| `kilit60s\|bozulma,erime,baski` | -1.889 | -2.864 | -4.942 | 5/17 | 73 | 3.581.322 | -0.14 |
| `kilit60s\|bozulma,erime` | -1.889 | -2.914 | -5.092 | 5/17 | 76 | 3.731.360 | -0.14 |
| `kilit0s\|yok P0.75` |  | 0 | -5.192 | 5/17 | 72 | 3.597.882 | -0.14 |
| `erken u1 h0.3 d5000k\|bozulma,stop,zaman10dk P0.6` | -456 | -1.412 | -5.280 | 5/17 | 86 | 4.271.878 | -0.12 |
| `erken u1 h0.3 d1000k\|bozulma,erime,baski,stop,zaman P0.6` |  | -435 | -10.558 | 2/17 | 42 | 2.092.496 | -0.50 |
| `kilit60s\|bozulma,baski` | -1.900 | -5.303 | -13.314 | 6/17 | 143 | 7.091.290 | -0.19 |
| `erken u1 h0.3 d5000k\|bozulma,stop,zaman P0.6` | -297 | -1.060 | -19.701 | 2/17 | 86 | 4.271.878 | -0.46 |

İlk 8 / son 9 gün sıra korelasyonu 0,83. Tam tablo: cok_gun.csv.
