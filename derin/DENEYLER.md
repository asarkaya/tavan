# Derin araştırma: deney planı ve önceden kayıt

Bu dosya, sonuçlara bakmadan ÖNCE yazıldı (commit zamanı kanıttır). Tanımlar, dönemler, eşikler ve başarı ölçütleri
burada sabitlenir; sonradan değişirse değişiklik ve gerekçesi `GUNLUK.md`'ye yazılır ve o deney "keşif" sayılır.

## İlkeler

- Her deneyin üç dönemi var: geliştirme (serbest arama), doğrulama (yalnız seçilen adaylar), kapalı test (tek bakış).
  Kapalı teste bakılan her an `GUNLUK.md`'ye yazılır; ikinci bakış yoktur.
- Etkiler büyüklük + %95 güven aralığı ile raporlanır. Güven aralığı ve p değerleri işlem gününe göre kümeli bootstrap
  (2.000 tekrar) ile hesaplanır, çünkü aynı gün tavan olan hisseler birbirinden bağımsız değil.
- Çoklu test: önceden kayıtlı hipotezlerde Holm, keşif taramasında Benjamini-Hochberg (q < 0,10).
  `GUNLUK.md` her çalıştırılan testi sayar.
- Hiçbir deney gerçek emir göndermez; öneriler manipülasyon sayılabilecek yöntem içermez.

## Veri

| Kaynak | Dönem | Not |
|---|---|---|
| Yahoo günlük (629 hisse, `tahmin/gunluk.py`) | 2019+ (analiz 2021-02-01'den, Şubat 2023 hariç) | Gerçek fiyat, baz/tavan, değdi/tavanda kapandı |
| Yahoo saatlik (`tahmin/saatlik.py`) | son 730 gün (Aralık 2024+) | İlk değme saati çubuğu |
| Matriks KAP/haber arşivi (`kayit/haber/kap.csv`) | 2021-01 → 2026-12 | Başlık + saniye hassasiyetinde zaman; içerik metni yok |
| Matriks 1 dk mum (629 hisse + 33 endeks) | 2026-07-16 → 2026-12-04 | Deney E1 |

## Deney K: KAP/haber ve tedbir etkisi (günlük, büyük örneklem)

**Olay kümesi:** `tahmin/model.py` `olay_kumesi(..., "degdi")` ile aynı: gün içinde tavana değen, tavanda AÇMAYAN,
tutarlı, ertesi günü tutarlı olaylar. Birincil sonuç `y` = kapanışta tavanda. İkincil sonuç `R` = değmede tavandan
alıp ertesi açılışta satmanın getirisi (maliyet %0,15 düşülmüş, `model.py` ile aynı).

**Haber eşleme:** bir KAP satırı `kod` ve `diger_kodlar` alanlarındaki tüm sembollere atanır. D = değme günü.
Pencereler (hepsi değme gününün sürekli seansından önce biter, yani ileriye bakmaz):
- `gece`: [D-1 18:10, D 10:00)
- `7g`: [D-7 takvim günü 00:00, D 10:00)
- `30g`: [D-30 takvim günü 00:00, D 10:00)

### Önceden kayıtlı hipotezler

Kaynak: kayıt thread'inin Temmuz-Aralık 2026 bulguları (`kayit/haber/olay_kap.csv`, 2.790 olay). Bu dönem
"keşif" sayılır ve testte KULLANILMAZ. Test dönemi o bulguların hiç görmediği dönemdir.

| | Tanım | Yön | Keşifteki etki | Test dönemi |
|---|---|---|---|---|
| K1 | `7g` penceresinde konu "BISTECH Pay Piyasası Alım Satım Sistemi Duyurusu" | tutma yüksek | %71,9'a karşı %63,4 (n=139) | 2021-02 → 2026-06 |
| K2 | Aynı gün, ilk değme çubuğunun başlangıcından önce "Devre Kesici Uygulaması" | tutma düşük | %61,5'e karşı %64,1 (n=270); R −1,15'e karşı +0,01 | 2024-12 → 2026-06 (saatlik) |
| K3 | `7g` penceresinde konu "Sermaye Artırımı" içeren bildirim | tutma düşük | %57,1'e karşı %63,9 (n=28, zayıf) | 2021-02 → 2026-06 |

- K2 için değme saati yalnız saatlik veriden bilinir: çubuk başlangıçları 09:40 (açılış seansı + 10:00-10:30),
  10:30, 11:30 … 17:30. Devre kesici değme çubuğunun içindeyse ve öncesinde yoksa "belirsiz"dir; birincil analizden
  çıkarılır, duyarlılık analizinde kontrol grubuna eklenir.
- Test: birincil sonuç tutma, tek yönlü, Holm düzeltmeli α = 0,05 (üç hipotez). İkincil: R farkı, aynı yönde mi.
- Kontrollü analiz: lojistik regresyon, kontrol = `tahmin/model.py` walk-forward örneklem dışı puanının logiti
  (2022+ olaylar; puanı olmayan 2021 olayları kontrollü analizde yok).
- Sağlamlık: yıllara göre yön (en az 4/5 yıl aynı yön beklenir), açılışta tavanda olanlar dahil edilerek tekrar.

### Keşif: yeni haber türleri

- Aday özellikler: geliştirme döneminde en sık 40 KAP konusu × 3 pencere (`gece`, `7g`, `30g`) ikili bayrak;
  ayrıca `30g` içinde devre kesici sayısı, BISTECH sayısı, toplam KAP sayısı (≥1, ≥3 eşikleri). Özellik=1 olay sayısı
  geliştirmede 150'den azsa aday dışı.
- Geliştirme: 2021-02 → 2023-12 (Şubat 2023 hariç). Tutma farkı, kümeli bootstrap p (çift yönlü), BH q < 0,10;
  en çok 10 aday (en küçük p).
- Doğrulama: 2024. Aynı yönde ve tek yönlü p < 0,05 olan aday geçer.
- Kapalı test: 2025-01 → 2026-06, yalnız doğrulamayı geçenler, tek bakış (tek yönlü p < 0,05, Holm).
  Temmuz-Aralık 2026 keşifte kısmen görüldüğü için ayrıca, "görülmüş dönem" etiketiyle raporlanır.
- Puana katkı: geçen özellikler `model.py`'deki walk-forward düzenle (test yılları 2022-2026) günlük puana eklenir.
  Ölçüt: örneklem dışı AUC farkı ve gün kümeli bootstrap güven aralığı; aralık sıfırı içeriyorsa "katkı yok".

## Deney E1: Kilitte bozulma erken uyarısı (1 dk)

**Olay:** sürekli seansta (10:00-17:59) tavanda açmamış bir hissenin ilk kilit dakikası t0: en yüksek = en düşük =
tavan olan ilk dakika. Karar noktaları τ = t0 + 5, 10, 15, 30, 60 dk; o ana kadar tavanın altında işlem görmemiş
(hâlâ kilitli) olaylar o karar noktasına girer. İşlem olmayan dakikalar kilitli sayılır.

**Sonuç:** birincil `boz` = kapanışta tavanda değil; ikincil = τ'dan sonra tavanın altında herhangi bir işlem.

**Özellikler (yalnız τ anına kadar bilinen):** t0→τ kilitli hacim / 20 günlük ortalama hacim (1 dk verinin gün
toplamlarından), son 5 ve 15 dk kilitli hacim / ortalama hacim, hızlanma (son 5 dk / önceki 10 dk ortalaması),
kilitli hacim / değmeye kadarki gün içi hacim, değme saati, açılış getirisi, XU100'ün t0→τ ve günlük getirisi,
τ anında kilitli hisse sayısı, dün tavanda kapandı mı, son 20 günde tavan günleri, aynı gün değmeden önce devre
kesici, kilit sırasında KAP bildirimi.

**Dönemler:** geliştirme 2026-07-16 → 09-30, doğrulama 10-01 → 10-31, kapalı test 11-01 → 12-04 (tek bakış).

**Model:** tek değişkenli eşikler, standartlaştırılmış lojistik regresyon, küçük LightGBM (num_leaves 7,
min_child_samples 50, 300 ağaç, öğrenme 0,03). Seçim doğrulama AUC'sine göre, kapalı testte bir kez.

**Kullanım kuralı simülasyonu:** pozisyon tavandan dolmuş kabul edilir. Uyarı (olasılık ≥ eşik; eşik geliştirmede
olayların %10'u uyarı alacak şekilde) gelirse bir sonraki dakikanın ağırlıklı ortalama fiyatından satılır.
Kıyas: (1) ertesi açılışa kadar tut, (2) ilk bozulma dakikasında sat. Metrik: işlem başı getiri (ertesi açılış
Yahoo/Matriks günlük açılış), gün kümeli bootstrap güven aralığı.

**Başarı ölçütü:** doğrulamada AUC ≥ 0,65 VE uyarı kuralının "tut"a göre işlem başı getiri farkının güven aralığı
sıfırın üstünde. Kapalı testte aynı yön (tek yönlü p < 0,05). Uyarı: Temmuz-Aralık tek bir piyasa rejimi, gün az.

## Listeden çıkanlar (gerekçe)

- AKD para giriş-çıkışı (PGC, 2004 – Ağustos 2026): tahmin thread'i örneklem dışı puana katkı bulmadı
  (AUC 0,6127 → 0,6112). Tekrar denenmeyecek.
- Temmuz 2024 tick + kurum (15 gün): kanıt için az; "alıcı yoğunluğu → ertesi açılış" (H8) canlı kayıtla ileriye
  dönük test ediliyor (`tahmin/HIPOTEZLER.md`). Burada tekrarlanmaz.

## Deney D2: Ertesi gün çıkış zamanlaması (6 Aralık 2026, sonuçlara bakmadan eklendi)

Soru: tavanda kalıp geceye taşınan pozisyon (değmede tavandan alındı, D günü tavanda kapandı) D+1'de ne zaman satılmalı?
Şu anki kural: D+1 açılışında sat. Getiriler D'nin tavanına göre, maliyet %0,15.

**Olay kümesi:** Deney K ile aynı (`olay_kumesi(..., "degdi")`) ve `y = 1`. D+1 ve D+2 ardışık işlem günü ve tutarlı.

### H-D2a (günlük veri): D+1 tavanda açarsa satma, tut

- Kural yalnız D+1 açılışı tavanda olan olaylarda fark yaratır. İki varyant, geliştirmede biri seçilir:
  - V1: D+1 kapanışında sat.
  - V2: D+1 tavanda kapanırsa D+2 açılışında, kapanmazsa D+1 kapanışında sat.
- Ölçüt: (varyant getirisi − D+1 açılışında satış getirisi), D+1'i tavanda açan olaylarda ortalama; gün kümeli bootstrap.
- Dönemler: geliştirme 2021-02 → 2023-12 (Şubat 2023 hariç), doğrulama 2024, kapalı test 2025-01 → 2026-12-04.
- Seçim: geliştirmede ortalama farkı büyük olan varyant. Doğrulama: aynı yönde, tek yönlü p < 0,05. Kapalı test: tek bakış,
  tek yönlü p < 0,05. İkincil: günlük puanı ≥ 0,75 olan alt küme, yıllara göre yön.

### H-D2b (saatlik veri): D+1 tavanda açmazsa açılışta mı, 10:30'da mı?

- Karşılaştırma: D+1 açılışında sat vs D+1 ilk saat çubuğunun (açılış seansı + 10:00-10:30) kapanışında sat.
  10:30 fiyatı, çubuğun açılış→kapanış oranı günlük açılışa uygulanarak bulunur. Çift yönlü.
- Dönemler: geliştirme 2024-12-09 → 2025-06-30, doğrulama 2025-07 → 2025-12, kapalı test 2026-01 → 2026-12-04.
- Geçme: geliştirmede yönü belirlenir; doğrulamada aynı yön ve p < 0,05; kapalı testte aynı yön ve p < 0,05.
- Betimleyici (test edilmez): 11:30 ve gün kapanışı, açılış boşluğu üçte birlerine göre.

**Gerçekçilik notu:** tavanda açan hissede açılışta satış emri dolar (tavanda alıcı fazlası var). Tabanda açan hissede
açılışta satış dolmayabilir; bu durum nadir ve iki kuralı aynı etkiler.

## Deney D3: Kırılmada al (6 Aralık 2026, kapalı döneme bakmadan eklendi)

Fikir: kilit bozulduğunda satıcı vardır; tavanda kuyruğa girmeden, bozulma anında satıcıdan almak dolum sorununu
ortadan kaldırır. 5 dk'yı geçen kilitlerin bir kısmı bozulup yeniden kilitleniyor.

**Ne görüldü (dürüstlük notu):** E1 kıyas analizinde 16 Tem → 31 Ekim için toplu oranlar görüldü (5 dk kilitten sonra
bozulanların geliştirmede %63'ü, Ekim'de %57'si yine tavanda kapandı). Bu yüzden Temmuz-Ekim geliştirme sayılır;
karar yalnız hiç bakılmamış kapalı dönemde (1 Kasım → 4 Aralık) verilir.

- **Olay:** E1'deki ilk kilit t0; kilit en az L dakika tavanın altında işlem görmeden sürüyor, sonra ilk bozulma
  dakikası m (en düşük < tavan), m ≤ 17:45. Gün başına en çok bir işlem.
- **Giriş:** m'den sonraki ilk dakika çubuğunun açılışı (duyarlılık: o çubuğun en yükseği).
- **Çıkış:** gün tavanda kapanırsa ertesi açılış, kapanmazsa gün kapanışı (Matriks son çubuk). Maliyet %0,15.
- **Parametreler (geliştirmede seçilir):** L ∈ {5, 15, 30}, günlük puan filtresi p_lgb ≥ 0,60 var/yok (6 birleşim);
  geliştirmede en az 60 işlemli birleşimler arasından ortalama getirisi en yüksek olan.
- **Kapalı test (tek bakış):** seçilen birleşimin ortalama getirisi > 0, gün kümeli bootstrap tek yönlü p < 0,05.
  Diğer birleşimler şeffaflık için raporlanır, karar seçilene göre verilir.
- **Gerçekçilik:** bozulma anında piyasa emriyle alış küçük tutarlarda dolar; büyük tutarda kayma olur.

## Deney D4: Bozulan pozisyonun çıkışı (6 Aralık 2026, sonuçlara bakmadan eklendi)

Soru: tavana değip tavanda KAPANMAYAN pozisyon (y = 0) ne zaman satılmalı? Kuyruk dolumu ters seçimli olduğu için
gerçek pozisyonların büyük kısmı bunlar. Şu anki "tut" kuralı: gün kapanışında sat. Bu olaylar D2'de hiç incelenmedi.

- **Olay kümesi:** `olay_kumesi(..., "degdi")`, y = 0, D+1 ardışık ve tutarlı.
- **D4a (günlük):** D+1 açılışında satmak − D kapanışında satmak. Çift yönlü. Geliştirme 2021-02 → 2023-12,
  doğrulama 2024, kapalı test 2025-01 → 2026-12-04. Geçme: doğrulamada geliştirmeyle aynı yön ve p < 0,05; kapalı
  testte aynı yön ve p < 0,05.
- **D4b (saatlik):** D+1 10:30 (ilk saat çubuğu kapanışı) − D+1 açılışı, D2b ile aynı yöntem ve dönemler
  (geliştirme 2024-12-09 → 2025-06, doğrulama 2025-07 → 12, kapalı test 2026-01 → 2026-12-04). Aynı geçme kuralı.
- Betimleyici: D kapanışı, D+1 açılışı, 10:30, 11:30, D+1 kapanışı ortalamaları.
