# Tavan tutacak mı? Tahmin araştırması

Soru: Bir hisse tavana değdiğinde, kapanışa kadar tavanda kalacak mı? Önceki backtest kazancın tamamen bu ayrımdan
geldiğini gösterdi (tutan: ertesi açılış ortalama +%3, bozulan: -%5). Bu klasör, bunu **önceden** tahmin eden
sinyalleri günlük, saatlik, 5 dakikalık ve kayıt robotunun derinlik verisiyle arar.

Yatırım tavsiyesi değildir. Emir göndermez.

## Veri ve dönem

- Yahoo Finance, `kayit/semboller.txt`'teki 629 hisse (bugünkü liste: kapanan/borsadan çıkan hisseler yok, sonuçlar
  bu yüzden biraz iyimser olabilir) + XU100/XUTUM/XU030.
- Günlük veri 2010'dan iniyor ama **analiz Şubat 2021'den başlıyor**: veri, Mart 2020'ye kadar fiyat limitinin %20
  olduğunu, Nisan 2020 - Ocak 2021 arasında ise baz fiyatın önceki kapanış olmadığını gösteriyor (yüksek/önceki
  kapanış oranı %10'u aşıyor). Şubat 2023 (deprem kapanışı) dışarıda.
- Tavan = baz x 1,10, fiyat adımına aşağı yuvarlanır; baz = önceki kapanış (temettü gününde brüt temettü düşülür).
  Yahoo'nun bölünme düzeltmesi geri alınıp gerçek fiyatla hesaplanır. Tutarsız günler (en yüksek > tavan) atılır.
  Kayıt robotunun 2-3 Aralık listesiyle karşılaştırıldı: Yahoo'nun bir hatalı kapanışı (DUNYH) dışında aynı.
- Saatlik: son 2 yıl (Aralık 2024 - Aralık 2026). 5 dakikalık: son 60 gün (6 Ekim - 3 Aralık 2026).
- Mikro: `C:\TavanData\2026-12-02` (16:29'dan) ve `2026-12-03` (tam gün).

## Sonuçlar (özet)

**Olay kümesi:** gün içinde tavana değen, açılışı tavanda olmayan 27.657 olay (Şubat 2021 - Aralık 2026).
Tutma oranı %66,7. Tavandan alıp ertesi açılışta satmak (maliyet %0,15) ortalama +%0,20; tutanlarda +%3,1,
bozulanlarda -%4,9. Başa baş için tutma olasılığı ~%61 olmalı.

**1. Günlük puan (LightGBM, yıllara göre ileriye dönük test 2022-2026, 24.476 olay):** AUC 0,61 (lojistik 0,61).
Olasılıklar iyi kalibre (tahmin %83 → gerçek %83).

| Puan eşiği | Yılda işlem | Tutma | Ort. getiri | En kötü yıl | Zararlı yıl |
|---|---|---|---|---|---|
| hepsi | 4.895 | %66,6 | +%0,18 | -%0,16 | 2 |
| ≥ 0,70 | 1.953 | %75,1 | +%0,94 | +%0,50 | 0 |
| ≥ 0,75 | 1.084 | %78,8 | +%1,35 | +%0,51 | 0 |
| ≥ 0,80 | 436 | %82,5 | +%2,01 | +%1,11 | 0 |

Erken giriş (tavana %1 kala alış, 34.981 olay): hepsi -%0,05 (3 yıl zararlı); puan ≥ 0,60 → yılda 770 işlem,
%64,9 tavanda kapanış, +%1,24, zararlı yıl yok (`sonuc/yak1`). %2 ve %3 kala girişlerde de aynı desen, işlem az.

En etkili bilgiler: hissenin son 20 gün oynaklığı, ortalama hacmi (sığ hisseler daha çok tutuyor), geçmişte kaç kez
tavana değdiği ve tavanlarını tutma oranı, 52 haftalık dipten uzaklık, 20/60 gün getirisi, endeksin 20 günlük
yönü, açılış boşluğu, son 20 günde tavanda kapanış sayısı (`sonuc/*/onem.csv`, `sonuc/tek_degiskenli.csv`).

**Sağlamlık** (`sonuc/saglamlik/`): 20 çeyreğin 20'sinde puan ≥ 0,75 kârlı; 458 farklı hisse, en kârlı 10 hisse
kârın %26'sı, onlar çıkınca +%1,10. Günlük hacmi ≥ 20M TL hisselerde etki küçülüyor (+%0,82). Ek %0,5 maliyette
+%0,85. 2026'da zayıflama var (çeyrek başına +%0,3 ile +%0,7).

**Kritik varsayım: dolum.** Getiriler tavandan emrin dolduğunu varsayıyor. Bozulan tavanda emir hep dolar; tutan
tavanda kuyruk yüzünden dolmayabilir. Puan ≥ 0,75 kümesinde tutanların en az %46'sında dolum olmazsa ortalama
getiri sıfırın altına iner (likit hisselerde %64). Erken girişte (tavana %1 kala) dolum sorunu yok ama alış
fiyatı %1 seviyesinden kötü olabilir: ek %1 kötü dolumda puan ≥ 0,60 yine +%0,24.

**2. Değme saati (saatlik veri, 9.710 olay):** tavana ilk değme saati tutmayı neredeyse etkilemiyor (%62-68 arası).
Saatlik bilgiler günlük puana AUC'de yalnız +0,002/+0,004 katıyor. Ama değdikten **sonra** olan çok şey söylüyor:
değdiği saatin sonunda hâlâ tavandaysa %87, değilse %38 tutuyor (`sonuc/saatlik/`).

**3. Kilit dayanma eğrisi (5 dk veri, 1.415 olay):** kilit kesintisiz 5 dk dayanırsa %85, 15 dk %90, 30 dk %93,
60 dk %95,5, 120 dk %97 kapanışta tavanda. Tavana %1 kala gelip 5 dk içinde değmeyen yine de %39, 10 dk'da
değmeyen %37, 30 dk'da değmeyen %33 tavanda kapanıyor (`sonuc/besdk/`).

**4. Mikro (2 gün, 28 ilk-kilit olayı, yalnız hipotez):** ilk 5 dk'da kuyruğa gelen satış ilk kuyruğu aşınca 10
olayda %20 tuttu, aşmayınca 18 olayda %83. Kuyruğa satışı tek kurumun yoğun yapması ve küçük ilk kuyruk (günlük
hacme göre) bozulmayla birlikte. İlk kilitte 50 bin TL emir tutanların %71'inde, bozulanların %100'ünde doldu.
Geç kilitlerin daha çok bozulduğu da görüldü ama 2 yıllık veri bunu desteklemiyor: az veriyle aşırı uyum riskinin
canlı örneği. Hipotezler ve test planı: [HIPOTEZLER.md](HIPOTEZLER.md). Ayrı bir ikincil hipotez (H8, 6 Aralık):
ilk tavan işleminden sonraki 5 dakikada tavandaki alımlar tek kurumda toplanmamışsa ertesi açılış daha zayıf
(kayıt thread'inin Temmuz 2024 tick + kurum verisinde +%0,4'e karşı +%3,3, 96 olay). Kayıt verisiyle en az 100
olayda test edilecek; ölçü her akşam tabloya yazılıyor.

**5. Matriks 1 dk geçmişiyle doğrulama** (kayıt thread'inin `gecmis_olaylar.csv` / `girisler_ozellik.csv`,
Temmuz - 4 Aralık 2026, açılışı tavanda olmayan 2.790 değme; `dakika.py`, `sonuc/dakika/`):
- Yahoo ile 2.740 ortak olayda "kapanışta tavanda" etiketi %100 aynı. İlk dosyada `gecmis_olaylar.py` kapanış seansı
  mumu (18:00+) olmayan günü atıyordu: kapanış seansında hiç işlem olmayan kilitli günler düşüyordu (177 olay, %86'sı
  tavanda kapanmış, ertesi açılış ort. +%2,1; 2 Aralık'ın 4 eksik olayında kayıt robotunun işlem akışıyla
  doğrulandı). Kayıt thread'i düzeltti (tam gün kontrolü piyasa düzeyinde). Kalan 95 eksik olay: 28 Ekim yarım günü
  (13), Matriks'te olmayan 3 hisse ve Temmuz başındaki eksik 1 dk geçmişi; tutma %75, ertesi açılış +%0,2.
- Kilit dayanma (ilk değme dakikasından itibaren tavan altında işlem yok): 5 dk %83, 30 dk %90, 2 saat %94. Temmuz -
  5 Ekim (5 dk örneğinden bağımsız) ve sonrasında aynı. 5 dk Yahoo eğrisinden 2-3 puan düşük: orada sayaç değme
  çubuğunun sonundan başlıyor (ortak olaylarda tanımlar %87 örtüşüyor).
- Değme saati yine etkisiz (%59-68, eğilim yok). %1 kala gelip değmeyenler: 5 dk %37, 10 dk %34, 30 dk %29 tavanda kapanıyor.
- Erken giriş: günlük yaklaşık giriş fiyatı (max(açılış, tavan x 0,99)) 1 dk giriş fiyatından ortalama
  %0,01 farklı, %0,5'ten kötü olan olay %1,3 (3.581 olay).
- Günlük puan 1 dk olaylarında AUC 0,61.
- Filtre birleşimi (walk-forward puanlar, 2022-2026; "açılış > %2" eşiği 1 dk analizinde Temmuz-Aralık 2026'dan
  seçildi, 2022 - 2026/1 onun için örnek dışı):

| Seçim | Yılda işlem | Tutma | Ort. getiri | Kârlı çeyrek | Başa baş dolum | 2026/1 | 2026/2 |
|---|---|---|---|---|---|---|---|
| açılış > %2 | 1.432 | %71,9 | +%0,80 | 18/20 | %68 | +%0,38 | +%0,99 |
| puan ≥ 0,75 | 1.084 | %78,8 | +%1,35 | 20/20 | %46 | +%0,49 | +%0,53 |
| puan ≥ 0,75 ve açılış > %2 | 491 | %81,1 | +%1,96 | 20/20 | %39 | +%0,55 | +%1,05 |
| erken: puan_yak1 ≥ 0,60 | 770 | %64,9 | +%1,24 | 19/20 | - | +%0,26 | +%0,66 |
| erken: puan_yak1 ≥ 0,60 ve açılış > %2 | 434 | %67,7 | +%1,69 | 19/20 | - | +%0,57 | +%1,16 |

  Birleşimler iki çalışmanın sonuçları görüldükten sonra seçildi; canlı veride teyit edilmeli.

**6. AKD para giriş-çıkışı** (Matriks PGC arşivi, kayıt thread'inin `kayit/akd/para_giris_cikis.csv`'si, 608 hisse,
14 Ağustos 2026'ya kadar; `akd.py`, `sonuc/akd/`). pg5 = en çok net alan 5 kurum − en çok net satan 5 kurum (TL).
Yalnız değme gününden önceki günler: önceki gün, 5 ve 20 günlük pg5 ve pg15, TL hacmine oranla (6 özellik).
- Tek başına küçük, ters yönlü bir etki: dün pg5 > 0 olanlarda tutma %66,2, ≤ 0 olanlarda %67,8; 2021-2026'nın her
  yılında aynı yön. 5 günlük pg5'in en düşük beşte biri %69,6 tutuyor (+%0,54), en yüksek beşte biri %65,6 (−%0,02).
  Özellikler en çok son 1-20 gün getirisiyle örtüşüyor (Spearman 0,34-0,43).
- Puana eklenince örnek dışı kazanç yok (2022 - Ağustos 2026, aynı olaylar): tavana değmede AUC 0,6127 → 0,6112
  (fark −0,0015, gün kümeli bootstrap %95 aralığı −0,0040 / +0,0011), erken girişte 0,6108 → 0,6106. Yıllara göre
  fark işareti karışık; eşik tabloları neredeyse aynı. Yalnız akd5_5 ile de fark yok (−0,0009). Örnek dışı taban
  puanının üstüne kurulan lojistikte AKD istatistiksel olarak görünüyor (LR p = 0,001) ama etki çok küçük
  (1 standart sapma başına logit −0,09): puanı iyileştirecek büyüklükte değil.
- Tavanda kapananlarda değme gününün pg5'i (kapanışta bilinir): en yüksek beşte birin ertesi açılışı +%3,28, diğerleri
  +%2,2 ile +%2,5 (6 yılın 6'sında aynı yön). Ama hiçbir grupta ortalama sıfıra yaklaşmıyor (en kötü yıl +%2,0): kapanışta
  satıp geceyi atlamanın kârlı olduğu bir AKD grubu yok.
- Sonuç: AKD puana eklenmedi; puan için günlük AKD toplamaya gerek yok.

## Çalıştırma

```bash
pip install pandas numpy pyarrow requests lightgbm scikit-learn scipy
python tahmin/veri_indir.py --semboller kayit/semboller.txt --cikti data/ham --aralik 1d   # ~4 dk
python tahmin/gunluk.py data/ham/1d data/gunluk.parquet
python tahmin/ozellikler.py data/gunluk.parquet data/endeks.parquet data/olaylar.parquet
for o in degdi yak1 yak2 yak3; do python tahmin/model.py data/olaylar.parquet data/sonuc --olay $o; done
python tahmin/saglamlik.py data/sonuc
python tahmin/tek_degiskenli.py data/olaylar.parquet data/sonuc/tek_degiskenli.csv
# saatlik ve 5 dakikalık
python tahmin/veri_indir.py --semboller kayit/semboller.txt --cikti data/ham --aralik 1h
python tahmin/saatlik.py data/ham/1h data/olaylar.parquet data/saatlik_olaylar.parquet data/sonuc/saatlik
python tahmin/veri_indir.py --semboller kayit/semboller.txt --cikti data/ham --aralik 5m
python tahmin/besdk.py data/ham/5m data/son_gunler.parquet data/sonuc/besdk   # son_gunler: ozellikler.hazirla çıktısının son 2 ayı
# Matriks 1 dk geçmişiyle doğrulama (kayıt thread'inin olay dosyaları)
python tahmin/dakika.py --gecmis /mnt/project-files/kayit/gecmis_analiz --sonuc data/sonuc \
    --gunluk data/gunluk.parquet --olaylar data/olaylar.parquet --cikti data/sonuc/dakika
# AKD para giriş-çıkışının puana katkısı
python tahmin/akd.py --akd /mnt/project-files/kayit/akd/para_giris_cikis.csv --gunluk data/gunluk.parquet \
    --olaylar data/olaylar.parquet --cikti data/sonuc/akd
# bir günün puanları (model o güne kadar eğitilir, gün eğitimde yok)
python tahmin/puanla.py --olaylar data/olaylar.parquet --gunluk data/gunluk.parquet --endeks data/endeks.parquet \
    --tarih 2026-12-04 --egitim-sonu 2026-12-03 --cikti data/puanlar.csv
# mikro ölçümler (her akşam, biriktirerek; klasör adı tarih olmalı, örn. C:\TavanData\2026-12-04'ün kopyası)
# aynı günün satırlarını yeniler, önceki günlerin boş kalan ertesi açılış getirisini tamamlar
python tahmin/mikro.py <gün klasörü> --gunluk data/gunluk.parquet --puan data/puanlar.csv \
    --cikti /mnt/project-files/tahmin/mikro_olaylar.csv
```

`veri_indir.py` inmiş dosyaları atlar; güncel veri için yeni bir klasöre indirin (`--cikti data/ham_YYYYMMDD`).

## Dosyalar

| Dosya | Ne yapar |
|---|---|
| `veri_indir.py` | Yahoo chart API'den günlük/saatlik/5 dk ham JSON |
| `gunluk.py` | Gerçek fiyat paneli, baz/tavan/taban, tavana değdi/tavanda kapandı bayrakları |
| `ozellikler.py` | Tavana değme anında bilinen 46 özellik + sonuç etiketleri; olay kümesi |
| `model.py` | Yıllara göre ileriye dönük LightGBM + lojistik, dilim/eşik/yıl tabloları |
| `saglamlik.py` | Likidite, ek maliyet, çeyrek, hisse yoğunlaşması, başa baş dolum oranı |
| `tek_degiskenli.py` | Tek tek özelliklere göre tutma/getiri tabloları |
| `saatlik.py` | İlk değme saati, o ana kadarki gün içi bilgiler, saat sonu hayatta kalma |
| `besdk.py` | 5 dk veriyle kilit dayanma ve yaklaşma bekleme eğrileri |
| `puanla.py` | Bir günün bütün hisseleri için `puan_degme` ve `puan_yak1` |
| `dakika.py` | Matriks 1 dk geçmişiyle doğrulama: etiket uyumu, kilit/yaklaşma eğrileri, filtre birleşimi |
| `akd.py` | AKD para giriş-çıkışı özellikleri, puana katkı testi (walk-forward + bootstrap), gece tutma |
| `mikro.py` | Derinlik + işlem akışından ilk kilit başına ölçümler, kuyrukta dolum simülasyonu |
| `HIPOTEZLER.md` | Önceden kayıtlı mikro hipotezler ve test planı |
