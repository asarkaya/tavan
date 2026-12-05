# Süpürme analizi: tavana en erken doğru giriş (2-4 Aralık)

**Kısaca:** Satış duvarını hissenin o anki **alıcı akışına göre** ölçmek (son 30 sn'de alıcıların süpürdüğü hızla kalan duvar kaç saniyede biter) sabit TL eşiğinden ve günlük hacme oranlamaktan belirgin iyi çıktı. En iyi kural: tavana %1 kala, kalan satış ≤ 60 sn'lik alıcı akışı olunca süpür, bozulma/stop/10 dk'da sat. 3 günde +6.528 TL (30 işlem), sabit 5M TL eşiğiyle aynı kural -534 TL. **Ama günler arası çapraz doğrulamada bu üstünlük tutmadı** (aşağıda). Az veriyle seçilmiş bir kural; günler biriktikçe izlenecek, şimdilik varsayılan değiştirilmedi.

> **Uyarı:** 3 gün, 210 hisse-gün, 55 ilk kilit (40'ı tuttu). 264 kural kombinasyonu denendi: en iyisinin bir kısmı şans. 4 Aralık kapanışla değerlendi (ertesi açılış henüz yok), bu yüzden o gün tüm kurallar zararda görünüyor.

## 1. Süpürme eşiği nasıl ölçeklenmeli?

Üç yöntem, aynı giriş/çıkış ızgarasında (tavana uzaklık %0,5-3, 30 sn hız 0-%1, çıkış bozulma/stop/10 dk):

| Duvar ölçüsü | Kural sayısı | Ort. 3 gün TL | En iyi 3 gün TL |
|---|---|---|---|
| Süpürme süresi (duvar ÷ son 30 sn alıcı akışı ≤ 15/60/240 sn) | 36 | -2.850 | **+6.528** |
| Günlük hacme oran (20 gün ort. hacmin binde 1/3/10/30'u) | 48 | -4.671 | +1.645 |
| Sabit TL (250 bin / 1M / 5M / sınırsız) | 48 | -10.395 | +1.094 |

En iyi 9 kuralın 9'u "süpürme süresi" ailesinden. Mantıklı: aynı 2M TL duvar, dakikada 10M TL alıcı gelen hissede 12 sn'de biter, dakikada 500 bin gelen hissede 4 dakika sürer.

**Çapraz doğrulama** (kuralı iki günde seç, üçüncü günde dene):

| Dışarıdaki gün | Seçilen kural | Dışarıdaki günde |
|---|---|---|
| 2 Aralık | %1, hız 1, süre 15 sn | +1.367 TL (3 işlem) |
| 3 Aralık | %2, hız 1, süre 60 sn | -1.696 TL (15 işlem) |
| 4 Aralık | %1, hız 0,3, süre 60 sn | -4.601 TL (9 işlem) |

Dışarıdaki günlerin toplamı -4.930 TL. Yani "seçip ertesi gün kullan" bugün para kazandırmazdı. Süpürme süresi ailesinin üstünlüğü tutarlı (3 günün 2'sinde kârlı, sabit TL ailesinde hiçbir kural 2 gün kârlı değil), ama tek bir parametre seti henüz güvenilir değil.

## 2. Kilitte kuyruğa girince sıramız ve dolum

Kilidin ilk görüntüsünde 50 bin TL emirle kuyruğa girseydik (58 kilit):

| Önümüzdeki kuyruk (günlük hacme göre) | Kilit | Ort. önümüzde | Dolum | Kilit tuttu |
|---|---|---|---|---|
| Küçük (≈ binde 38) | 20 | 5,8M TL | %80 | %55 |
| Orta (≈ binde 274) | 19 | 9,3M TL | %58 | %84 |
| Büyük (≈ binde 1.100) | 19 | 11,3M TL | %37 | %79 |

- **Bozulan 16 kilidin 16'sında emir doldu; tutan 42 kilidin yalnız 18'inde.** Dolmayan 24 emrin 24'ü tutan hissedeydi. Ters seçim net: kuyruğun önüne geçemiyorsan, dolum çoğunlukla kötü haber.
- Dolup tutanlar ertesi açılışta ort. +%1,8, dolup bozulanlar -%7,6.
- Küçük kuyruk (hacme göre) daha çok doldu ama daha çok bozuldu. Kuyruk büyüklüğü tek başına giriş sinyali değil, dolum olasılığını söylüyor.

Bu yüzden "kuyrukta öne geçmenin" tek yolu kilitten önce süpürmek: kilitten önce verilen tavan fiyatlı alış emri karşısındaki satışlarla hemen eşleşir, beklemez. Duyduğun şartlı/bağlı emir de büyük ihtimalle bunun aracı kurum tarafında, daha hızlı çalışan hali ("fiyat X'e gelince tavandan al"): avantajı gecikme, mantık aynı.

## 3. İlk kilitten önce sinyaller (hisse hisse)

İlk kilitten (kilitlenmeyenlerde tavana en yakın andan) önce, medyan değerler:

| Kilitten önce | Sonuç | Uzaklık % | Duvar (hacmin binde) | Süpürme süresi |
|---|---|---|---|---|
| 60 sn | tuttu (27) | 0,80 | 44 | 393 sn |
|  | bozuldu (15) | 0,61 | 41 | 230 sn |
|  | kilitlenmedi (14) | 1,39 | 95 | 695 sn |
| 30 sn | tuttu (28) | 0,74 | 42 | 88 sn |
|  | bozuldu (16) | 0,66 | 41 | 234 sn |
|  | kilitlenmedi (15) | 1,30 | 100 | 664 sn |
| 10 sn | tuttu (28) | 0,50 | 42 | 90 sn |
|  | bozuldu (16) | 0,57 | 36 | 84 sn |
|  | kilitlenmedi (15) | 1,40 | 100 | 465 sn |

- **Kilitlenmeyecekleri ayırmak mümkün:** son 30-60 sn'de kilitlenmeyenlerde kalan duvar 2 kat büyük ve süpürme süresi 5-7 kat uzun. "Doğru giriş noktası" tahminen kilitten 30-60 sn önce, tavana ≤ %1 ve süpürme süresi ≤ ~60-90 sn olduğunda.
- **Tutacak ile bozulacağı ayırmak bu sinyallerle mümkün değil:** 10 sn önce ikisi neredeyse aynı. Bu ayrımı günlük "tavan tutar mı" puanı ve kilitten sonraki çıkış kuralları yapıyor.
- 30 sn'lik fiyat hızı kilitten hemen önce ~0: fiyat tavanın hemen altında bekleyip duvar eriyor. Hız eşiği az şey katıyor.

## Gördüğüm bir sorun

Erken girişte "kilit bozulunca sat" kuralı, kısa süre açılıp tekrar kilitlenen hisseleri sattırıyor: en iyi kuralda bozulmayla satılan 18 işlemin 8'i (KNFRT, ZERGY, BULGS, LYDYE, AKENR, PKART, BIGEN, ARENA) tavanda kapandı. Sıradaki deneme: bozulmaya birkaç saniyelik tolerans ya da yalnız satış tarafı belli bir büyüklüğü aşınca çıkmak.

## Ne değişti

- `strateji.py`: erken girişte `duvar_mod` (tl / hacim / sure), `--gunluk` ile 20 günlük hacim, giriş anındaki sinyaller (`g_*` kolonları) ve vektörel tarama (aynı sonuç, ~12 kat hızlı).
- Günlük ızgaraya "süpürme süresi 15/60 sn" kuralları ve puanlı hali eklendi; her akşam izlenecek.
- `supurme.py`: bu analiz; günler biriktikçe aynı komutla yeniden çalışır.

Dosyalar: `capraz_dogrulama.csv`, `kuyruk_sirasi.csv`, `kilit_oncesi.csv`, `supurme_ozet_gunluk.csv`, `supurme_islemler.csv`.
