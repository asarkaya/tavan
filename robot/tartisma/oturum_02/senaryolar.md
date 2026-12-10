# Oturum 02: Kötü senaryolar (Eleştirmen)

Taban sürüm: **TavanRobot v1.19** (`robot/TavanRobot.cs`). Konu, Ali'nin isteği: gerçek piyasada başa gelebilecek kötü
senaryoları sormak. Savunucu her birinde robotun bugün ne yaptığını (sanal fazda) ve gerçek emirde (Faz 2) ne yapması
gerektiğini anlatacak, hakem iyileştirme kararlarını verecek. Bu dosya robotun ne yapacağını tahmin etmiyor. Yalnız
sorunun kodun ve KURALLAR'ın neresine dokunduğunu, neden tehlikeli olduğunu ve kabaca ne kadar para ettiğini yazıyor.

**Ölçek varsayımı:** pozisyon başı 50.000 TL, en fazla 12 açık (≈ 600.000 TL), günde en fazla 8 yeni. Canlı sanal
çıktılarda 9 Ara akşamı 7 pozisyon (≈ 350.000 TL) geceye kaldı. Geçmiş analizde bozulan tavanların ertesi açılışı
ortalama −%6,1, tahmin raporunda bozulan getirisi −%4,9 (`kayit/gecmis_analiz/RAPOR.md`, `tahmin/RAPOR.md`).

**Önceki oturumla ilişkisi:** Oturum 01 kod hatalarına ve kural uyumuna bakıyordu (E1.1-E1.15, H1-H10). Burada aynı
yerler "piyasa bize karşı dönerse" sorusuyla yeniden ele alınıyor. Oturum 01'de kapanmış konular tekrar edilmiyor.
Yalnız açık kalan ya da gölgede duran konular (E1.5 risk katmanı, E1.8 dolum modeli, H5/H6) senaryoyla
somutlaştırılıyor.

**İşaretler:** *Faz 2* = yalnız gerçek emirle anlamlı. İşaretsiz senaryolar sanal fazda da sonucu (ya da sanal
sonuçların gerçeği yansıtıp yansıtmadığını) etkiler.

**Genel gözlem (sorulardan önce):** v1.19'da gün içinde pozisyondan çıkış yolu yok. Kilitli girilen bir pozisyon
18:00'e kadar ne olursa olsun tutuluyor. Tek istisna gölgedeki felaket stopu (`RiskModu = 0`, yalnız log). Bu bilinçli bir
karar (KURALLAR §6: "İlk bozulmada sat, erime, baskı çıkışları ... başa baş") ama o kararın kanıtı 1 dakikalık mumlardan
geliyor. Derinlik verisiyle (kuyruk büyüklüğü, erime hızı) test edilmedi (`derin/RAPOR.md` E1: "Kuyruk büyüklüğü
görülmeden bu soru çözülmüyor"). Ayrıca sanal muhasebe her çıkışta (açılış, 10:30, kapanış) o anki son fiyattan tam
dolum varsayıyor. Taban kilidi, işlem durdurma ya da tek fiyat gibi durumlarda bu fiyat gerçekte satılabilir bir fiyat
değil.

---

## Kritik

### S2.1: Kilitli pozisyonda tavan erimesi (Ali'nin 1. örneği)
- **Önem:** kritik · **Olasılık:** sık (girilen kilitlerin yaklaşık üçte biri bozuluyor; tutma ≈ %70)
- **Senaryo:** 11:05'te X hissesi tavanda (12,10 TL) kilitli. Kuyruk bacağıyla 4.132 lot alındı ve emrin tamamı doldu.
  Alış kuyruğunda 30 milyon lot var. 14:20'den itibaren tavandan büyük satışlar geliyor ve kuyruk 90 saniyede 30
  milyondan 6 milyona iniyor. Satış tarafı hâlâ boş, yani kilit teknik olarak sürüyor. 14:22'de kuyruk biter, fiyat
  12,10'dan 11,60'a, 15:30'da 10,40'a iner. 18:00'de kilit yok, pozisyon kapanış seansında 10,10'dan satılıyor.
- **Neden tehlikeli:** Erime sürerken tavandan satmak hâlâ mümkün (kuyrukta alıcı var), yani zarar ≈ yalnız maliyet
  olur. Kuyruk bittikten sonra ise satış fiyatı her saniye düşer. Robotun bu pencerede hiçbir aksiyonu yok.
  - **Veri:** UFUK (7 Ara) 116,00'dan girildi, 96,70'ten satıldı (−%16,6, −8.231 TL). Kâğıt robotta DSTKF (4 Ara)
    16:49 kuyruk girişi, kapanışta −%18,3 (−9.163 TL; `kagit/rapor_2026-12-04.md`). Bozulan tavanlar ertesi açılışta
    ortalama −%6,1.
  - **Karşı kanıt:** Hızlı erime her zaman bozulma demek değil. KTLEV (8 Ara) 15:18:33'te kuyruğa 10,97 milyon lot
    arkadan girdi. 22 saniyede ≈ 11 milyon lot (≈ 133 milyon TL) tavandan işlem gördü ama hisse tavanda kapandı ve D+1'de
    +3.129 TL getirdi. Basit bir erime çıkışı bu işlemi de sattırırdı. KURALLAR §6 ve `gecmis_analiz` "%0,5'lik stop
    tutanlarda kazancı %3,0'dan %1,0'a düşürüyor" diyor.
- **Büyüklük:** Pozisyon başına bozulan tavanda −2.500 ile −9.000 TL arası (−%5 ile −%18). Kuyruk bitmeden tavandan
  çıkılabilseydi bu zarar ≈ −75 TL (taraf maliyeti) olurdu. Bir günde 2-3 bozulma −10.000 ile −25.000 TL eder.
- **Savunucuya sorular:**
  1. Robot kilitli pozisyonda kuyruk büyüklüğünü (`AlisLot`) ve erime hızını izliyor mu? Bugün kuyruğun %80'i 90 sn'de
     erirse hangi satır loglanır, hangi karar verilir? (Cevap "hiçbiri" ise bunu açıkça yazın.)
  2. Faz 2'de "tavandan sat" emri kilit sürerken gönderilirse, kuyruğun ön tarafındaki alıcılarla eşleşir mi? Robot
     bunu gönderebilecek bir dala sahip mi? Gölge olarak "erime çıkışı olsaydı şu fiyattan satardık" satırı yazılabilir mi?
  3. KTLEV 8 Ara (hızlı erime, tuttu) ile UFUK/DSTKF (bozuldu) ayrımı canlı derinlikten yapılabilir mi? Hangi ölçüt
     (kalan kuyruk/ilk kuyruk, son N sn'deki tavan işlem adedi/kalan kuyruk, satış tarafında tavanda kademe belirmesi)?
  4. Felaket stopu (%7) UFUK'ta hangi fiyattan tetiklenirdi? Bu fiyat erimenin başı mı, kuyruk bittikten sonra mı?
- **İlgili yer:** `FelaketStopBak` (s. 860, gölge), `SeansIci` (s. 779, kilitli pozisyon için çıkış dalı yok),
  `SeansSonu` (s. 1184); KURALLAR §3 ("Gün tavanda kapanmadı → kapanış seansında sat"), §4 (gölge risk), §6 ("İlk
  bozulmada sat, erime, baskı çıkışları" eklenmedi); `derin/RAPOR.md` E1.

### S2.2: Kısmi dolumdan sonra tavanın çözülmesi (Ali'nin 2. örneği)
- **Önem:** kritik · **Olasılık:** sık (kuyruk emirlerinde tipik dolum yolu bu)
- **Senaryo:** 15:40'ta 1.000 lotluk tavandan alış emri kuyrukta. Önde 2 milyon lot var. 15:52'de satış dalgası
  geliyor: 300 lotumuz doluyor, 700 lot hâlâ kuyrukta. Erime sürüyor. Fiyat-zaman önceliği yüzünden tavanın altında işlem
  olabilmesi için tavandaki bütün alışların (kalan 700 lotumuz dahil) dolması ya da iptal edilmesi gerekir. Yani tavan
  çözüldüğünde, iptal etmediysek emrin tamamı dolmuş olur.
- **Neden tehlikeli:** Kuyruk emri ters seçimli dolar. Tamamı tam bozulma anında, yani en kötü anda dolar. Tutan
  tavanlarda emir kısmen dolar ya da hiç dolmaz, bozulanlarda hep tam dolar (`tahmin/RAPOR.md`: "ilk kilitte 50 bin TL
  emir tutanların %71'inde, bozulanların %100'ünde doldu").
  - **Veri:** EGEPO (9 Ara) 10:00:05'te 12.853 lot kuyruğa girdi, önde 1,32 milyon lot vardı. 16 sn sonra "kilit
    bozulurken kalan 12.853 lot doldu". Kapanışta 3,63'ten satıldı (−%6,7, −3.414 TL).
  - **Sanal model:** Sanal modelde 300 lot dolduktan sonra kalan 700 lot, bozulma görüldüğü turda tavandan "dolmuş"
    sayılıyor (s. 1098-1108). Bu borsa mantığıyla uyumlu. Ama Faz 2'de gerçek soru, iptalin bozulmadan önce yetişip
    yetişmeyeceği.
- **Büyüklük:** 700 lotun dolup dolmaması 35.000 TL'lik bozulan pozisyon ile 15.000 TL'lik bozulan pozisyon arasındaki
  fark. −%6 ile ≈ 1.200 TL, UFUK benzeri −%16 ile ≈ 3.200 TL ek zarar. 12 açıkta da aynı oran geçerli.
- **Savunucuya sorular:**
  1. Kuyrukta kısmen dolmuş bir emirde robotun "kalanı iptal et" kararı var mı? Varsa tetiği ne (önümüzdeki lotun hızla
     erimesi, kalan kuyruk eşiği, satış tarafında tavanda kademe)? Yoksa, sanalda "iptal etseydik ne olurdu" gölgesi
     yazılabilir mi?
  2. Faz 2'de iptalin borsaya ulaşma süresi tur (500 ms) + Matriks + kurum + borsa gecikmesi olarak ne kadar? EGEPO'da
     1,32 milyon lot 16 sn'de eridi (≈ 80.000 lot/sn). KTLEV'de ≈ 500.000 lot/sn. Bu hızlarda iptal yarışı kazanılabilir mi?
  3. 300 lot dolduktan sonra kalan 700'ü iptal edip 300'ü tavandan satmak istersek kendi alış emrimizle eşleşme riski
     doğar (S2.15). Sıra ne olmalı: önce iptal onayı, sonra satış mı?
  4. Faz 2'de kısmi dolum bilgisi robotun kendi modelinden değil kurumdan (`OnOrderUpdate`) gelecek. İki kaynak
     çelişirse (model 0 lot dolum diyor, kurum 300 lot diyor) hangisi esas alınır? (S2.6)
- **İlgili yer:** `KuyrukIlerlet` (s. 1083; bozulma dalı s. 1098), `BekleyeniUygula` (s. 1006), `SeansSonu` IPTAL
  (s. 1202); KURALLAR §2 (kuyruk: "dolum ters seçimli"), §5 iyimserlik (1); oturum 01 E1.8.

### S2.3: Gece kötü haber, D+1 tabanda açılış ve taban kilidi yüzünden satamama
- **Önem:** kritik · **Olasılık:** ara sıra (tek hissede); nadir (birden çok gün üst üste)
- **Senaryo:** 18:00'de 6 pozisyon kilitli, geceye kaldı (≈ 300.000 TL). 21:30'da biri hakkında KAP'ta olumsuz haber
  çıkıyor (SPK işlem yasağı / soruşturma / sermaye artırımından vazgeçme). D+1 09:55 açılış seansında satış emirleri
  yığılıyor, hisse tabanda (−%10) eşleşiyor ya da hiç eşleşmiyor. 10:00'dan sonra tabanda milyonlarca lot satış var,
  alış yok. D+2'de yine taban.
- **Neden tehlikeli:** Hisse az likitse robot açılış seansında, likitse 10:30'da "satıyor". Sanal muhasebe açılış fiyatını
  ya da 10:30'daki son fiyatı (taban) gerçekleşmiş satış fiyatı sayıyor. Taban kilidinde ise satış emri dolmaz, yani
  sanal sonuç zararı olduğundan küçük gösterir ve Faz 2'de robotun elinde satılamayan pozisyon kalır. Sonraki günler
  için durum yok: `pozisyonlar.csv`'de "satılamadı" diye bir durum bulunmuyor.
  - **Veri:** Tavanda kapananlar ertesi gün ortalama +%3,6 açıyor. Kuyruk kısa kalıyor: kötü haber, tavanın ardından
    gelen en hızlı tabandır. Canlı örnek henüz yok (7-10 Ara D+1'lerin hiçbiri tabanda açmadı). DSTKF Şubat 2025
    serisinde 4 tavanın ardından 12 Şubat'ta −%10 geldi (`backtest/sonuclar/islemler.csv`).
- **Büyüklük:** Bir pozisyonda D+1 taban −5.000 TL. D+2 de tabansa −9.500 TL (iki gün −%19). Gecede 7 pozisyon varken
  ikisi bu durumdaysa −20.000 TL. Sanal sonuçlarda bu zarar "taban fiyatından satıldı" diye görünür, satılamadığı görünmez.
- **Savunucuya sorular:**
  1. D+1 açılışı tabandaysa (`h.Acilis` ≈ taban) robot az likit hisseyi açılış fiyatından "sattı" sayıyor mu
     (s. 642)? 10:30'da taban kilitliyse son fiyattan mı satılıyor (s. 1162)? Derinlikte alıcı olup olmadığına bakılıyor mu?
  2. Taban kilidinde satılamayan pozisyon için durum makinesinde bir yer var mı ("satış bekliyor", tabandan satış
     kuyruğu, D+2 tekrar)? Faz 2'de tabandan satış emri GÜN süreli mi kalır, robot ertesi gün bu emri yeniden mi girer?
  3. 18:00'de geceye kalma kararında gece riski hiç hesaba katılıyor mu? Gece maruziyeti yalnız loglanıyor, 300.000 TL
     sınırı uygulanmıyor. 9 Ara'da 7 pozisyon (≈ 350.000 TL) geceye kaldı. Hangi koşulda bazıları kapanışta satılmalı?
  4. Gece KAP haberi robotun bilgisine giriyor mu? Akşam görevi hazırlıkta "gece olumsuz KAP" bayrağı üretebilir mi
     (KURALLAR §6 KAP'ı puana katkısı yok diye eledi, ama o test tutmayı ölçüyordu, gece şokunu değil)?
- **İlgili yer:** `AcilisSonrasi` (s. 621-646), `Satis1030` (s. 1162), `SeansSonu` gece maruziyeti (s. 1249),
  `CikisFiyati` (s. 1292); KURALLAR §3 (D+1 çıkış tablosu), §4 (gece maruziyeti yalnız kayıt), §6 (KAP).

### S2.4: Sistemik şok: endeks çöküşü, devre kesici, bütün pozisyonların birlikte bozulması
- **Önem:** kritik · **Olasılık:** nadir (yılda 0-2 kez), ama zararı en büyük senaryo
- **Senaryo:** 14:10'da piyasa genelinde siyasi ya da jeopolitik bir şok yaşanıyor (19 Mart 2025'te XU100 bir günde ≈ %9
  düştü ve endeks bazlı devre kesici iki kez çalıştı). Robotta o an 8 açık pozisyon var (bugün girilen 5 + geceden
  kalan 3, ≈ 400.000 TL). Bütün tavan kilitleri dakikalar içinde çözülüyor, kuyruktaki emirler bozulurken doluyor. Pay
  piyasası 15 ile 30 dk durduruluyor, emir toplamayla yeniden açılıyor, küçük hisseler tabana gidiyor. Ertesi sabah
  geniş çaplı taban açılışlar oluyor.
- **Neden tehlikeli:** Pozisyonlar bağımsız değil. Risk sınırları (12 açık, 8 giriş) tek tek hisseleri sayıyor,
  korelasyonu saymıyor. Günlük zarar sınırı gölgede, yani robot çöküş sırasında yeni kuyruk girişlerine devam edebilir.
  Çöküşte "ilk kilit" görünen hisseler büyük olasılıkla bozulacak hisseler (ters seçim). Durdurma sırasında defter boş
  görünür ve robot turu atlar (s. 917). Durdurma 5 dk'yı geçerse "seans erken bitmiş olabilir" uyarısı yazılır, başka bir
  şey olmaz.
  - **Veri:** 10 Ara 10:30'da 5 pozisyon aynı saniyede satıldı. Tutanlar aynı günlerde birlikte tutuyor, aynı tema
    hisseleri (KTLEV, BIGEN, ANELE serileri) birlikte bozulabilir. `v119_test` Kasım sonucunun "aynı hisselerin art arda
    tavan serilerinden" geldiğini söylüyor, yani sonuçlar rejime bağlı.
- **Büyüklük:** 8 pozisyonda −%10: −40.000 TL. Ertesi gün tabanda açılış ve satamama: −80.000 ile −120.000 TL (600.000
  TL'lik tam dolulukta −%15 ile −%20). Bu rakam 7-10 Ara kümülatif kârının (+19.925 TL) dört ile altı katı.
- **Savunucuya sorular:**
  1. XU100 gün içinde %3-4 düşerken robot yeni kuyruk girişi yapar mı? Endeks hareketi (XU100 aboneliği zaten var)
     gün içinde hiç kontrol ediliyor mu?
  2. Durdurmadan dönüşte (emir toplama → yeniden sürekli işlem) robot kilit/bozulma kararını hangi görüntüyle veriyor?
     Emir toplama sırasındaki defter (alışlar tavanda, satış yok gibi görünebilir) sahte kilit üretir mi?
  3. `GunlukZararLimitTL = 6.000` ve `ToplamMaruziyetMaksTL = 300.000` bu senaryoda hangi saatte tetiklenirdi? Hakem bunları
     açmak için stop ızgarasını bekliyor. Yalnız "yeni giriş durdurma" kısmını (çıkış yaptırmayan kısmı) şimdi açmanın
     kanıt gerektirmeyen, salt koruyucu bir tercih olduğu savunulabilir mi?
  4. Gece maruziyetine korelasyon sınırı (aynı gün aynı tema/sektörde en fazla N pozisyon) ve endeks düşüşünde geceye
     kalmama kuralı düşünülebilir mi?
- **İlgili yer:** `SeansIci` (s. 779), `DefterOku` boş defter dalı (s. 917), `GunlukZararBak` (s. 850),
  `BekleyeniUygula` risk kontrolleri (s. 1006-1036), `SeansSonu` gece maruziyeti; KURALLAR §4.

### S2.5: VBTS tedbirleri: brüt takas, tek fiyat, emir paketi, açığa satış/kredi yasağı
- **Önem:** kritik (Faz 2), yüksek (sanal sonuçların geçerliliği) · **Olasılık:** sık. Art arda tavan yapan hisseler
  VBTS'nin ana hedefi. Örneğin BIGEN Haziran 2026'da brüt takas + emir paketi altındayken 10 Haziran - 9 Temmuz için tek
  fiyat yöntemine alındı. Robot BIGEN'de 7 ve 8 Ara'da girdi, 2 işlemde +15.666 TL kazandı.
- **Senaryo:**
  - (a) **Brüt takas:** D günü kuyruktan alınan pozisyonda tavan bozuluyor, robot 18:00'de "kapanışta sat" diyor. Brüt
    takasta işlemler netleşmez. Takası gerçekleşmemiş payın aynı gün (ve muhtemelen D+1'de) satılması aracı kurum
    tarafından engellenir. Bu yaygın uygulama ama kurumla doğrulanmalı.
  - (b) **Tek fiyat:** Hisse sürekli işlem görmüyor, gün içinde belirli saatlerde emir toplanıyor ve tek fiyattan
    eşleşiyor. Derinlikte toplama sırasında "satış yok, alış tavanda" görüntüsü oluşabilir. Robot bunu kilit sanıp
    kuyruğa girer. Son fiyat yalnız eşleşme anlarında değişir.
  - (c) **Emir paketi:** Piyasa emri ve piyasadan limite emir yasaktır. Bazı tedbirlerde emir iptali ya da değiştirme
    yasağı da olabilir: kalan kuyruk emri 18:00'de iptal edilemez, kapanış seansına girer ve orada dolar.
- **Neden tehlikeli:** Robot ve hazırlık dosyası hissenin tedbir durumunu bilmiyor. Simülatör ve geçmiş testler de
  bilmiyor. Sanal sonuçlar, gerçekte yapılamayacak çıkışları yapılmış sayıyor olabilir: bozulan pozisyon kapanışta
  "satılıyor" ama brüt takasta satılamaz. Faz 2'de çıkış planının tamamı geçersizleşebilir.
- **Büyüklük:** Brüt takaslı bozulan pozisyonu 1-2 gün daha taşımak, bozulanların ertesi gün ortalaması −%6 ile
  pozisyon başı −3.000 ile −10.000 TL eder. Tedbirli hisse oranı adaylar arasında yüksekse etki sistematik olur.
- **Savunucuya sorular:**
  1. Robot ya da hazırlık bir hissenin VBTS/tedbir durumunu biliyor mu? Matriks'te sembol bazında tedbir alanı var mı,
     yoksa akşam görevi Borsa İstanbul tedbir listesini hazırlığa bir sütun olarak ekleyebilir mi (yeni dosya ya da
     açıklama alanı, sütun kuralı korunarak)?
  2. 7-10 Ara aday ve işlemlerinden kaçı o gün brüt takas ya da tek fiyat altındaydı? Kâğıt ve canlı sonuçlar bu
     işlemleri ayırarak yeniden okunabilir mi?
  3. Tek fiyat altındaki hissede "kilit" tanımı (satış boş + alış tavanda) emir toplama sırasında da doğru mu? Robot
     sürekli işlem ile emir toplamayı ayırt edebiliyor mu?
  4. Faz 2 için kural önerisi: tedbirli hisse aday olmaz mı, yoksa yalnız "D+1/D+2 çıkışı mümkünse" mi aday olur?
     KURALLAR'da bir karar maddesi gerekir mi?
- **İlgili yer:** `PuanHisse` aday filtresi (s. 732), `HazirlikYukle` (s. 418, tedbir sütunu yok), `DefterOku` kilit
  tanımı (s. 903), `SeansSonu`; KURALLAR §1 (aday seçimi), §3; `kayit/matriks_dokuman/matriks_emir_tipleri_bist_viop.pdf`
  §3.5 (tavan/taban + KİE/GÜN).

### S2.6: Robot ile aracı kurum arasında durum ayrışması (Faz 2)
- **Önem:** kritik · **Olasılık:** ara sıra (her yeniden başlatmada ve her bağlantı kopmasında olası)
- **Senaryo:** 11:40'ta kuyrukta 3.800 lotluk tavan alışı var. Matriks 11:55'te çöküyor, robot 12:10'da yeniden
  başlatılıyor. Robot `kuyruk_durumu.csv`'den "kalan 3.800, sıra bilinmiyor" okuyor ve kendini kuyruğun sonuna koyuyor
  (v1.4 tasarımı). Gerçekte borsadaki emir hiç iptal olmamıştı ve 12:02'de bozulmayla 3.800 lotun tamamı dolmuştu. Ya da
  kurum bağlantı kopunca emri iptal etmişti. Robot pozisyonu yanlış durumda izliyor: ya satılması gereken pozisyonu
  bilmiyor, ya da olmayan pozisyonu satmaya çalışıyor (açığa satış, emir reddi).
- **Neden tehlikeli:** v1.19'un bütün durum makinesi kendi dosyalarına ve kendi dolum modeline dayanıyor. Gerçek emirde
  tek doğru kaynak kurumun emir ve pozisyon kaydıdır. Mutabakat yoksa yetim pozisyon (izlenmeyen gerçek hisse) ya da
  hayalet pozisyon (izlenen ama olmayan hisse) oluşur.
- **Büyüklük:** İzlenmeyen 50.000 TL'lik pozisyon geceye ve D+1'e kontrolsüz kalır, kötü günde −5.000 ile −10.000 TL.
  Çift emir (S2.13 ile birlikte) maruziyeti 100.000 TL'ye çıkarır.
- **Savunucuya sorular:**
  1. Faz 2'de robot açılışta ve yeniden başlatmada kurumun açık emirlerini ve pozisyonlarını okuyup kendi dosyasıyla
     karşılaştıracak mı? Fark çıkarsa ne yapacak (dur, uyar, kurum kaydını esas al)?
  2. Sanal dolum modeli (iyimser/kötümser) Faz 2'de yalnız gölge olarak mı kalacak? Gerçek dolum `OnOrderUpdate` ile mi
     gelecek? `pozisyonlar.csv`'nin `dolan` alanını hangisi yazacak?
  3. Bağlantı koptuğunda bekleyen emirlerin kurumda iptal edilip edilmediğini (cancel-on-disconnect) biliyor muyuz?
  4. Faz 2'ye geçmeden önce "günde en fazla 1-2 gerçek emir + sanal paralel" gibi bir mutabakat deneme dönemi planlanmalı mı?
- **İlgili yer:** `PozisyonlariOku` / `KuyrukDurumuOku` (s. 1439, 1473), `KuyrukIlerlet` yeniden başlatma dalı
  (s. 1091-1096), `OnStopped` (s. 346); oturum 01 E1.2, H5; Matriks API `OnOrderUpdate`, `SendCancelOrder`
  (`matriks-iq-algo-teknik-dokuman.pdf` s. 24, 33).

### S2.7: Sahte kilit (spoofing) ve toplu iptal dalgası
- **Önem:** kritik · **Olasılık:** ara sıra (küçük, sığ hisselerde sık)
- **Senaryo:** 10:00:03'te sığ bir hissede tavanda 1,3 milyon lot alış beliriyor, satış tarafı boş. Robot ilk kilit
  görüntüsünde kuyruğa giriyor. 10:00:15'te tavandaki büyük alışlar toplu iptal ediliyor (alışlar yalnız başkalarını
  çekmek içindi). Satış emirleri geliyor ve robotun emri bozulma sırasında tamamen doluyor. Fiyat 15 dk içinde %5 aşağıda.
- **Neden tehlikeli:** Kuyruk tetiği tek görüntülük "ilk kilit" (`OnayTur = 1`). İptal edilen alış kuyruğu bizim
  önümüzdeki lotları erittiği için emir hızla en öne gelir. Sanal model iptalleri orantılı düşüyor (iyimser), kötümser
  model ise gölgede. Açılışın ilk saniyeleri en savunmasız an. Erken bacağa ilk 30 sn yasağı getirildi (v1.19), kuyruk
  bacağına getirilmedi.
  - **Veri:** EGEPO (9 Ara) girişi 10:00:05, önde 1.319.308 lot. 10:00:21'de kalan emrin tamamı bozulurken doldu,
    kapanış −%6,7 (−3.414 TL). Bu, ilk 4 günün tek kuyruk zararı.
- **Büyüklük:** Pozisyon başı −2.500 ile −5.000 TL. Sığ hisselerde haftada 1-2 kez olursa ayda −20.000 TL'ye yakın.
- **Savunucuya sorular:**
  1. EGEPO'da 10:00:05 ile 10:00:21 arasında önümüzdeki 1,32 milyon lotun ne kadarı işlemle, ne kadarı iptalle eridi
     (`KuyrukIlerlet` `IptalToplam`, DOLUM açıklaması)? İptal payı yüksekse bu bir sahte kilit işareti mi?
  2. Kuyruk bacağında açılış bölgesi (ilk N sn) ve kilidin en az N saniye sürmesi şartı gölge olarak eklenebilir mi?
     `GOLGE OnayTur` satırları bugüne kadar kaç kez "kilit YOK" dedi?
  3. "Tavandaki toplam alışın X'i son Y sn'de iptal edildi" durumunda kuyruktaki emri iptal etmek (Faz 2) ya da girmemek
     için veri var mı?
- **İlgili yer:** `SinyalBak` kuyruk dalı (s. 964-971), `KuyrukIlerlet` iptal muhasebesi (s. 1144-1157), `GolgeOnayBak`
  (s. 886); KURALLAR §2 (kuyruk: "ilk kilit"); oturum 01 E1.1 (`OnayTur` gölgede), E1.8.

---

## Yüksek

### S2.8: Bayat ya da gecikmiş veri: derinlik donuyor, robot kilit sanıyor
- **Önem:** yüksek · **Olasılık:** ara sıra
- **Senaryo:** 16:30'da Matriks veri akışı bir hissede (ya da hepsinde) 3 dakika donuyor. Bağlantı kopmadığı için
  `GetMarketDepth` son görüntüyü vermeye devam ediyor: satış boş, alış tavanda. Gerçekte 16:31'de kilit bozuldu, fiyat
  %4 aşağıda. Robot kilitli sanıyor: bozulma dolumu yazılmıyor, felaket stopu son fiyat donuk olduğu için görmüyor. Akış
  17:59'da donarsa 18:00 kararı da "kilitli → geceye kal" olur.
- **Neden tehlikeli:** `DefterOku` görüntünün tutarlılığına bakıyor (v1.3) ama tazeliğine bakmıyor. `SonGecerliZaman`
  okuma zamanı, verinin zamanı değil. Kilit görüntüsü doğal olarak "değişmeyen" bir görüntü olduğu için donmuş veriyle
  ayırt edilemez. 18:00 kararı 60 sn'lik son geçerli görüntüye güveniyor (v1.8).
  - **Veri:** 10 Ara'da (canlıda eski sürüm) `DefterOku` içinde iki kez "Collection was modified" hatası (14:57, 15:16)
    görüldü. Veri akışı listeleri okurken değiştiriyor. 620 derinlik aboneliğiyle tur süresi nabızda izleniyor (v1.15).
- **Büyüklük:** Yanlışlıkla geceye kalan bozulmuş pozisyon: D+1 açılışı −%6 ile −3.000 TL. Bozulma sırasında
  muhasebenin kayması sanal sonucu bozar.
- **Savunucuya sorular:**
  1. Robot verinin canlı olduğunu nasıl anlıyor? Toplam işlem adedi (`TotalSize`) ya da kilitli hissede alış kuyruğu
     lotu dakikalarca hiç değişmiyorsa "bayat" uyarısı ve karar dondurma eklenebilir mi?
  2. 18:00'de geceye kalma kararından önce, son 60 sn'de en az bir değişim (işlem adedi ya da kuyruk lotu) görülmüş
     olması şart koşulmalı mı?
  3. Bütün hisselerde aynı anda donma ile tek hissede donmayı ayırmak için THYAO/XU100 gibi hep işlem gören bir
     "nabız" sembolünün son işlem zamanı kullanılabilir mi?
- **İlgili yer:** `DefterOku` (s. 903-941), `SeansSonu` `biliniyor` (s. 1196), `SeansIci` boş defter uyarısı
  (s. 803-816); oturum 01 E1.1, E1.6, H8.

### S2.9: Pay bazında işlem durdurma (KAP haberi) ve 18:00'e kadar açılmama
- **Önem:** yüksek · **Olasılık:** ara sıra
- **Senaryo:** Tavanda kilitli pozisyon var. 15:10'da şirket özel durum açıklaması yapacağı için hissede işlemler
  durduruluyor. Derinlik boş geliyor, robot bu hisse için her turu atlıyor. Durdurma 18:00'den sonra kalkıyor ya da
  ertesi gün emir toplamayla açılıyor. 18:00'de son geçerli görüntü 60 sn'den eski olduğu için kilit "bilinmiyor" ve
  pozisyon "kapanışta satılacak" oluyor. 18:08:30'da durdurma öncesi son fiyattan "satılıyor". O fiyattan işlem yok.
- **Neden tehlikeli:** Sanal sonuçta var olmayan bir satış yazılır. Faz 2'de satış emri ya hiç girilemez ya da durdurma
  kalkınca beklenmedik bir fiyattan dolar. Ertesi gün açılış seansında hisse haberle tavana ya da tabana gider. Aynı şey
  D+1 sabahı olursa (açılış yok) H6: 18:00'de "D+1 kararı verilemedi" diye satılır.
- **Büyüklük:** Pozisyon başı ±%10 belirsizlik (±5.000 TL). Asıl zarar, sanal raporun güvenilmezliği.
- **Savunucuya sorular:**
  1. Robot "işlem durduruldu" ile "veri yok" ve "defter yırtık" durumlarını ayırabiliyor mu? Matriks'te seans/durum alanı
     var mı (oturum 01'de `Open`/seans alanlarının bir test betiğiyle denenmesi açık konuydu)?
  2. Durdurulmuş hissede 18:00 kararı ne olmalı: kapanışta sat (emir gerçekleşmeyebilir) mi, "durduruldu, ertesi gün
     açılışta karar ver" diye ayrı bir durum mu?
  3. `CikisFiyati` "son_bilinen" kaynağıyla yazılan satışlar akşam görevinde ayrı işaretleniyor mu, yoksa gerçek satış
     gibi mi sayılıyor?
- **İlgili yer:** `DefterOku` boş defter (s. 917), `SeansSonu` (s. 1196-1240), `KapanisOku` / `CikisFiyati`
  (s. 1254, 1292); oturum 01 H6, açık konu 8.

### S2.10: Erken bacakta süpürürken fiyatın kaçması ve emrimizin tavanı kendisinin kilitlemesi (ağırlık Faz 2'de)
- **Önem:** yüksek · **Olasılık:** sık (Faz 2'de her erken girişte risk var)
- **Senaryo:** 13:36'da tavana %1 kala sinyal geliyor. Defterde tavana kadar 2,4 milyon TL satış var, duvar ≥ 2 × emir
  koşulu sağlanıyor. Emir 0,5 sn tur + gecikmeyle borsaya ulaştığında başka alıcılar satış kademelerinin çoğunu almış.
  Kalan 300.000 TL'lik satışı biz süpürüyoruz, kalanımız tavanda kuyruğa giriyor: tavanı bizim emrimiz kilitliyor.
  Ortalama maliyet tavanın %0,2 altında, kuyruktaki 40.000 TL ise en arkada.
- **Neden tehlikeli:**
  - (1) Sanal süpürme sinyal turunun defteriyle hesaplanıyor (v1.3), yarış hiç modellenmiyor. KURALLAR §5 zaten
    simülatörde ortalamanın tavanın %0,5 altında olduğunu, geçmişte varsayılan %1'den 0,5 puan kötü olduğunu söylüyor.
  - (2) "Emrimiz tavanı kilitledi" durumu yalnız not olarak yazılıyor ("gerçekte girilmezdi"), pozisyon yine açılıyor.
  - (3) KURALLAR §4 "tavan yaratmaya dönük emir yok" diyor. Gerçek emirde tavanı kendi emrimizle kilitlemek hem
    ilkeye aykırı hem de SPK piyasa bozucu eylem incelemesi riski taşıyor.
  - **Veri:** `v119_test`'te erken kayma 0 → 1 olunca işlem başı getiri +%1,92'den +%1,16'ya iniyor (v1.19). Erken
    bacağın getirisi büyük ölçüde süpürme fiyatına bağlı.
- **Büyüklük:** İşlem başı 0,5-1 puan: erken girişte 250-500 TL. Yılda ≈ 640 erken işlemde 160.000 ile 320.000 TL
  (geçmiş analizin yıllık işlem sayısıyla).
- **Savunucuya sorular:**
  1. Faz 2'de erken emir hangi tipte olacak: Tavan + KİE (kalan iptal, "piyasa gibi") mi, Tavan + GÜN (kalan kuyruğa)
     mi? Matriks dokümanı §3.5'e göre ikisinin sonucu farklı. KURALLAR "kalanı kuyruğa girer" diyor.
  2. Emir anında duvar `DuvarMinKat` koşulunu artık sağlamıyorsa (tur arasında eridi) emir yine gönderilir mi? Sinyal
     ile emir arasında duvar yeniden kontrol ediliyor mu?
  3. `Kilitledik = 1` olan sanal pozisyonlar ayrı raporlanıyor mu? 7-10 Ara'da kaç tane oldu? Faz 2'de bu durumda kalan
     emir derhal iptal edilmeli mi?
- **İlgili yer:** `BekleyeniUygula` erken dalı (s. 1043-1065), `SinyalBak` uyum kuralı (s. 982-990); KURALLAR §2
  (uyum kuralı), §4 ("tavan yaratmaya dönük emir yok"), §5 iyimserlik (2).

### S2.11: Kapanış penceresinde (17:59-18:10) bağlantı kopması ve kapanış seansında eşleşmeme
- **Önem:** yüksek · **Olasılık:** ara sıra
- **Senaryo:** 17:58'de ev interneti kopuyor ya da Matriks yeniden bağlanmaya çalışıyor. 18:00 kararı son 60 sn'lik
  geçerli görüntü olmadığı için bütün bugünkü pozisyonlarda "bilinmiyor → kapanışta sat" oluyor. Kilitli olan 4 pozisyon
  da satılacak listesine giriyor. Faz 2'de ise satış emirleri 18:00-18:08 emir toplama aralığında hiç gönderilemiyor:
  bozulan 2 pozisyon istemeden geceye kalıyor. Bağlantı gelse bile kapanış seansında karşı taraf yoksa emir eşleşmeyebilir.
- **Neden tehlikeli:** Kapanış kararı tek bir dakikaya bağlı ve iki yöne de hata yapabiliyor: kilitli pozisyonu satmak
  (D+1 getirisi kaçar) ya da bozulan pozisyonu taşımak (gece riski). Sanal fazda kapanış fiyatı (`Last`, 18:08:30) tam
  dolum sayılıyor, kapanışta eşleşme olmama ihtimali yok.
- **Büyüklük:** Yanlışlıkla satılan kilitli pozisyon başına ≈ +%3,6 kaçan getiri (≈ −1.800 TL fırsat). Yanlışlıkla
  taşınan bozulmuş pozisyon başına −%6 (−3.000 TL).
- **Savunucuya sorular:**
  1. 17:59-18:00'de bütün hisselerde veri yoksa robot "bilinmiyor"u tek tek satış kararına mı çeviriyor, yoksa bunu
     sistem düzeyinde bir arıza sayıp ayrı davranıyor mu?
  2. Faz 2'de kapanış seansı emri hangi tipte olacak (piyasa emri yasaklıysa limit fiyatı nasıl seçilecek)? 18:08'e
     kadar gönderilemezse yedek plan ne (D+1 açılışında sat)?
  3. Kurum tarafında yedek koruma (ör. aracı kurumun platformunda önceden girilmiş koşullu emir) düşünülmeli mi?
- **İlgili yer:** `SeansSonu` (s. 1184-1250), `KapanisOku` (s. 1254), KURALLAR §3; oturum 01 E1.6
  (`KapanisTavanKontrol` gölgede).

### S2.12: Gece bilgisayarın yeniden başlaması, uykuya geçmesi, Windows güncellemesi
- **Önem:** yüksek · **Olasılık:** ara sıra (Windows güncellemeleri ayda en az bir kez)
- **Senaryo:** 9 Ara gibi 7 pozisyon geceye kaldı. 03:00'te Windows güncelleme için yeniden başlıyor, Matriks açılmıyor
  ya da açılıyor ama oturum zaman aşımına düşüyor. Ali 10:40'ta fark edip başlatıyor. Robot "geç başlatma" dalına giriyor:
  bugün D+1 kararı yok. Likit pozisyonların 10:30 satışı kaçtı, tavanda açanlar ile açmayanlar ayırt edilmedi. Hepsi
  18:00'de "D+1 kararı verilemedi" diye son fiyattan kapanıyor. Faz 2'de 7 pozisyon gün boyu korumasız kalıyor.
- **Neden tehlikeli:** Gece pozisyonlarının en kritik anı D+1 açılışı. Robotun çalışıp çalışmadığını haber veren bir
  dış mekanizma yok: nabız dosyaya yazılıyor ama kimse okumuyorsa sessiz kalıyor. H5 (çift kesinti) hâlâ açık.
- **Büyüklük:** 7 pozisyonda D+1 kuralının değeri (+3,6 puan tavanda açanlarda, +0,4 puan 10:30) kaybolur. Kötü günde
  tabanda açılışa hiç tepki verilemez: −35.000 TL'ye kadar.
- **Savunucuya sorular:**
  1. Robot dışında "robot çalışıyor mu" denetimi var mı (ör. bulut akşam/sabah görevi nabız dosyasının tarihini kontrol
     edip Ali'ye uyarı göndersin)? 09:50'ye kadar nabız yoksa bildirim gider mi?
  2. Windows güncellemesi, uyku ve güç ayarları için kurulum kontrol listesi var mı (aktif saatler, otomatik yeniden
     başlatma kapalı, Matriks otomatik başlatma ve otomatik giriş)?
  3. Geç başlatmada D+1 pozisyonu için açılış belli değilse, derinlikten (tavanda kilitli mi) ya da `Open` alanından
     karar vermek (H6) Faz 2 öncesi zorunlu hale gelmeli mi?
- **İlgili yer:** `GunKontrol` (s. 368-394), `AcilislariBelirle` geç başlatma dalı (s. 569-577), `SeansSonu` "D+1 kararı
  verilemedi" (s. 1236-1241), `Nabiz` (s. 1512); oturum 01 E1.2, H5, H6.

### S2.13: Robotun iki kez çalışması ve yanlış parametre
- **Önem:** yüksek (Faz 2'de kritik) · **Olasılık:** nadir
- **Senaryo:**
  - (a) Matriks yeniden açıldığında strateji otomatik başlıyor, Ali de elle bir kez daha başlatıyor. İki örnek aynı
    `pozisyonlar.csv`'yi okuyup yazıyor. Aynı sinyale iki sanal giriş açılıyor, dosyaya son yazan kazanıyor. Faz 2'de iki
    gerçek emir gider.
  - (b) Parametre ekranında `PozisyonTL` 50000 yerine 500000 giriliyor ya da `AcikMaks` 120 oluyor.
  - (c) `KlasorYolu` yanlış olunca hazırlık bulunamıyor ve robot bütün gün giriş yapmıyor. Bu hatanın kendisi zararsız
    ama sessiz.
- **Neden tehlikeli:** Çalışan örneği tanımlayan bir kilit dosyası (PID/örnek kimliği) yok. Parametrelerde makul aralık
  kontrolü yok. Başlangıç satırı parametreleri yazıyor mu, belli değil.
- **Büyüklük:** (a) maruziyet 2 katına çıkar (12 açık → fiilen 24). (b) pozisyon başı 500.000 TL: tek bir UFUK −82.000 TL.
- **Savunucuya sorular:**
  1. İkinci örneği algılayıp duran bir kilit dosyası (`robot\calisiyor.lock`: makine adı, başlangıç zamanı, son nabız)
     eklenebilir mi? Kilit eskiyse (nabız 2 dk'dan eski) devralma kuralı ne olmalı?
  2. Parametrelerin bugünkü değerleri "Baslangic:" satırına yazılıyor mu? Varsayılandan farklı olanlar UYARI olarak
     çıkıyor mu?
  3. Faz 2 için sabit üst sınırlar (ör. `PozisyonTL` ≤ 100.000, tek emir ≤ X lot) kodda mı tutulmalı, parametrede mi?
- **İlgili yer:** `OnInit` (s. 275-299), `[Parameter]` alanları (s. 54-143), `DosyaYaz` (s. 1376); KURALLAR §4.

---

## Orta

### S2.14: Kurum risk limiti, emir reddi, nakit ve takas (Faz 2)
- **Önem:** orta · **Olasılık:** ara sıra
- **Senaryo:** 10:13'te erken sinyal geliyor. Hesapta o sabah 10:30'da satılacak 5 pozisyonun parası henüz yok (T+2).
  Kurum alım gücü yetersiz diye emri reddediyor. Başka bir gün tavan fiyatı fiyat adımına uymadığı için ya da (düşük
  fiyatlı hissede 40.000+ lot) emir büyüklüğü sınırını aştığı için ret geliyor. Robotun sanal tarafı girişi yapılmış
  sayıyor, gerçek tarafta pozisyon yok.
- **Neden tehlikeli:** Sanal model reddi tanımıyor. Ret sonrası yeniden deneme mantığı yoksa sinyal kaybolur. Varsa
  tavan kilitlenmiş olur ve emir kuyruğun en arkasına düşer. 12 × 50.000 TL = 600.000 TL açıkken yeni giriş için ek nakit
  gerekir, çünkü D+1 satışlarının parası T+2'de gelir.
- **Büyüklük:** Doğrudan zarar küçük. Sanal ile gerçek arasında sistematik sapma oluşur: reddedilen işlemler rastgele
  değil, yoğun günlerde reddedilir.
- **Savunucuya sorular:**
  1. Faz 2 sermaye planı: 12 açık + aynı gün 8 giriş + T+2 takas için gereken nakit ne kadar? Sınırlar buna göre mi
     ayarlanacak?
  2. Emir reddi geldiğinde (`OnOrderUpdate` ret) robot ne yapar: pozisyonu "reddedildi" diye kapatır, günlük sayıdan
     düşer mi? KURALLAR §4'teki emir anında sayım reddi de sayıyor mu?
  3. Tavan fiyatı Matriks `LimitUp`'tan geliyor. Hazırlıktaki tavanla farklıysa (bedelsiz, temettü, baz düzeltmesi) hangisi
     kullanılır? Fark loglanıyor mu?
- **İlgili yer:** `BekleyeniUygula` (s. 1006-1036), `TavanBazBelirle` (s. 649), `Adim` (s. 1546); KURALLAR §4.

### S2.15: Kendi emrimizle eşleşme ve aynı hissede art arda girişler (ağırlık Faz 2'de)
- **Önem:** orta · **Olasılık:** sık (canlıda ilk 4 günde birkaç kez yaşandı)
- **Senaryo:** ANELE (10 Ara): dünkü 3.408 lot D+1 "10:30 satılacak" durumundayken 10:13'te aynı hisseye 3.099 lotluk
  erken giriş yapıldı (16,00). 10:30'da eski pozisyon 16,09'dan satıldı. 17 dakikada aynı hissede ≈ 100.000 TL'lik
  maruziyet oluştu, net pozisyon neredeyse hiç değişmedi ve iki taraf maliyeti ödendi. Yeni pozisyon kapanışta 15,74'ten
  satıldı (−880 TL). Faz 2'de, D+1 satış emri hisse tavanda kilitliyken (`GOLGE 1030` durumu) piyasa/taban fiyatından
  girilirse en iyi alış olan kendi tavan kuyruk emrimizle eşleşebilir (wash trade).
- **Neden tehlikeli:** Kendi emriyle eşleşme birçok kurumda reddedilir ya da SPK gözetiminde manipülasyon şüphesi
  doğurur. Ayrıca bir seri hissede (KTLEV 7-8-9 Ara, her gün yeniden giriş) tek isimde birikmiş risk var. Seri sonunda
  aynı hissede hem geceden kalan hem yeni pozisyon birlikte bozulur.
  - **Veri:** KTLEV üç gün üst üste girildi (+3.493 / +3.129 / +3.512 TL). DSTKF Şubat 2025'te 4 tavanın ardından
    −%10 geldi.
- **Büyüklük:** Bir hissede 2 × 50.000 TL'lik maruziyet: seri sonunda −%10 ile −10.000 TL. Wash trade riski parasal
  değil, yasal ve hesapla ilgili.
- **Savunucuya sorular:**
  1. Faz 2'de aynı hissede açık alış emri varken satış emri göndermeden önce alış emri iptal ediliyor mu ya da fiyat
     kontrolü yapılıyor mu?
  2. `AyniHisseAcikkenGiris = 1` hakem önerisiyle 2 hafta gölgede izleniyor. Faz 2'ye geçmeden bu kararın verilmesi
     şart mı?
  3. Bir hissede ardışık gün sayısı (seri uzunluğu) hazırlıkta var mı? 3. ve 4. tavan günlerinde pozisyon büyüklüğü ya
     da giriş kuralı değişmeli mi (veriyle sorulmalı)?
- **İlgili yer:** `BekleyeniUygula` aynı hisse kontrolü (s. 1023-1029), `Satis1030` `GOLGE 1030` (s. 1170-1174);
  KURALLAR §2 (aynı hissede yeni giriş yasak değil); oturum 01 E1.7.

### S2.16: Hazırlık dosyasının gelmemesi ya da bozuk model
- **Önem:** orta · **Olasılık:** ara sıra
- **Senaryo:**
  - (a) Akşam görevi çöküyor, hazırlık gelmiyor. Robot doğru şekilde giriş yapmıyor. Ama `_egitimSonu` boş kaldığı için
    `OncekiGunMu` her zaman "evet" diyor: robot önceki gün çalışmadıysa D+2 pozisyonu D+1 gibi işlenir.
  - (b) Hazırlık geliyor ama bir sütun kaymış ya da bir özellik tamamen NaN. Puanlar sistematik olarak yüksek çıkıyor:
    10:00'da 40 aday oluşuyor, 8 giriş ilk yarım saatte doluyor.
  - (c) Model günden güne çok değişiyor (ağaç sayısı 114 → 83 → 189).
- **Neden tehlikeli:** `HazirlikYukle` dosyaların varlığını ve sütun adlarını kontrol ediyor. Değerlerin makullüğünü,
  NaN oranını ya da puan dağılımını kontrol etmiyor. Yanlış model sessizce yanlış işlem açar.
- **Büyüklük:** Bozuk puanla bir günde 8 rastgele giriş. Filtresiz kuyruk getirisi +%0,18'e yakın, erken girişte
  negatif. Günlük −5.000 ile −15.000 TL.
- **Savunucuya sorular:**
  1. Hazırlıkta özellik başına NaN oranı ve 10:00'daki aday sayısı/puan ortalaması geçmiş günlerle karşılaştırılıyor mu?
     Aykırıysa "bugün giriş yok" kararı verilebilir mi?
  2. `egitim_sonu` boşken D+2 / D+1 ayrımı nasıl yapılıyor (H1 ve v1.18'in tersi)?
  3. Akşam görevi hazırlık dosyasıyla birlikte bir doğrulama özeti (satır sayısı, NaN oranı, örnek puanlar) yazıyor mu?
     Robot bunu okuyabilir mi?
- **İlgili yer:** `HazirlikYukle` (s. 418-490), `ModelOku`, `PuanGenel` (s. 693), `OncekiGunMu` (s. 687); oturum 01
  açık konu 3-4 (model kararlılığı, `egitim_sonu` kontrolü).

### S2.17: Pozisyon dosyasının bozulması
- **Önem:** orta · **Olasılık:** nadir
- **Senaryo:** 9 Ara gecesi elektrik kesintisi oluyor. `pozisyonlar.csv` yazılırken disk önbelleği boşaltılmamış.
  Dosyanın 5. satırı yarım kalıyor (`int.Parse` istisnası). `PozisyonlariOku` tek bir `try` içinde okuyor: ilk 4 satır
  belleğe alınıyor, istisnada döngü bitiyor, kalan 3 pozisyon (geceye kalan KTLEV, ODINE, SARAE) sessizce yok oluyor.
  Sonra robot dosyayı eksik haliyle yeniden yazıyor ve `.bak` da bir sonraki yazımda üzerine yazılıyor.
- **Neden tehlikeli:** v1.16 dosyanın tamamen yok olmasına karşı koruyor (`.tmp`/`.bak`), satır düzeyinde bozulmaya karşı
  korumuyor. Faz 2'de yok olan satırlar yetim gerçek pozisyon demek (S2.6).
- **Büyüklük:** Yetim pozisyon başına izlenmeyen 50.000 TL.
- **Savunucuya sorular:**
  1. Bir satır parse edilemezse kalan satırlar okunmaya devam ediyor mu? Hata sayısı UYARI olarak yazılıyor mu? Bozuk
     dosya yeniden yazılmadan önce ayrı bir adla saklanıyor mu?
  2. `.bak` yalnız bir nesil. Günlük kopya (`pozisyonlar_<gün>.csv` gün sonunda) eklenebilir mi (yeni dosya, sütunlar aynı)?
  3. Açılışta "dün akşam X açık pozisyon vardı, bugün Y okundu" karşılaştırması yapılabilir mi? Gün sonu satırı sayıyı
     zaten yazıyor.
- **İlgili yer:** `PozisyonlariOku` (s. 1439-1471), `DosyaYaz` / `KurtarmaYolu` (s. 1376-1407); oturum 01 E1.14.

### S2.18: PC saatinin kayması
- **Önem:** orta · **Olasılık:** ara sıra (saat eşitlemesi kapalıysa günler içinde 10-60 sn kayar)
- **Senaryo:** Windows saat eşitlemesi bozulmuş, PC 45 sn geri. Robotun "09:55:30-10:00" açılış toplama penceresi
  gerçek 09:56:15-10:00:45'e kayıyor: sürekli işlemin ilk 45 saniyesi "açılış" sayılıyor ve puanlar yanlış hesaplanıyor.
  18:00 kararı gerçek 18:00:45'te veriliyor. O an sürekli seans bitmiş, kapanış emir toplaması başlamış, derinlik
  toplama defterini gösteriyor. Kilit/bozulma kararı toplama defteriyle veriliyor. `ErkenAcilisSaniye` ve 10:30 satışı da
  aynı ölçüde kayıyor.
- **Neden tehlikeli:** Bütün zaman pencereleri `DateTime.UtcNow + 3` ile PC saatine bağlı. Hakem bunu "operasyon notu"
  diye kapattı, ama robot kaymayı fark etmiyor.
- **Büyüklük:** Yanlış açılış fiyatıyla puan ve aday listesi bozulur, 18:00 kararları toplama defteriyle verilir.
  Etkisi dolaylı ama bütün pozisyonlara yayılır.
- **Savunucuya sorular:**
  1. Robot PC saati ile veri akışındaki işlem zamanı (son işlem zamanı alanı varsa) arasındaki farkı ölçüp loglayabilir
     mi? Fark 5 sn'yi aşarsa UYARI verilebilir mi?
  2. 18:00 kararı "saat 18:00" yerine "sürekli seansın son geçerli görüntüsü" olarak tanımlanabilir mi?
  3. Kurulum kontrol listesine saat eşitlemesi (w32time, günde bir kez) eklendi mi?
- **İlgili yer:** `TrSimdi` (s. 364), `OnTimer` zaman pencereleri (s. 316-336); oturum 01 E1.14 (operasyon notu).

---

## Düşük

### S2.19: Borsa genelinde teknik arıza, beklenmedik seans değişikliği, yarım gün listesindeki hata
- **Önem:** düşük · **Olasılık:** nadir
- **Senaryo:** BIST'te teknik arıza nedeniyle sürekli işlem 14:00-15:30 arasında duruyor, sonra kapanış saati 18:30'a
  uzatılıyor. Ya da arife yarım günü `yarim_gunler.txt`'de yanlış yazılmış (12:30 yerine 12:40). Robot 18:00'de karar
  veriyor ama seans 18:30'da bitiyor: karar 30 dk erken, kapanış okuması seans bitmeden yapılıyor. Yarım günde liste
  eksikse robot 12:30'dan 18:00'e kadar boş defter okuyor ve 18:00'de hepsini "bilinmiyor → kapanışta sat" diye işliyor.
  5 dk boş defter uyarısı var, ama aksiyon yok.
- **Neden tehlikeli:** Seans saatleri sabit ya da elle girilen bir dosyadan geliyor. `GetSessionTimes` doğrulanmadı
  (oturum 01 açık konu 8).
- **Büyüklük:** Bir günlük bütün kapanış kararları. Seyrek ama tek seferde 3-8 pozisyonu etkiler.
- **Savunucuya sorular:**
  1. "Bütün izlenen hisselerde 5 dk boş defter" uyarısından sonra robot 18:00 kararını o anki görüntüyle mi veriyor?
     Son geçerli görüntüyle karar vermek (kilit durumu donar) daha mı güvenli?
  2. Seans uzatma/kısaltma durumunda Ali'nin elle müdahale yolu var mı (ör. `DUR` benzeri bir `SEANS_BITIS` dosyası)?
- **İlgili yer:** `SeansSaatiOku` (s. 396), `SeansIci` boş defter uyarısı (s. 803-816); KURALLAR §2 (yarım gün);
  oturum 01 E1.12.

---

## Özet tablo

| ID | Ad | Önem | Olasılık | Faz |
|---|---|---|---|---|
| S2.1 | Kilitli pozisyonda tavan erimesi | kritik | sık | her ikisi |
| S2.2 | Kısmi dolumdan sonra tavanın çözülmesi | kritik | sık | her ikisi (iptal: Faz 2) |
| S2.3 | Gece kötü haber, D+1 taban kilidi | kritik | ara sıra | her ikisi |
| S2.4 | Sistemik şok, devre kesici, korelasyon | kritik | nadir | her ikisi |
| S2.5 | VBTS: brüt takas, tek fiyat, emir paketi | kritik | sık | her ikisi (yürütme: Faz 2) |
| S2.6 | Robot ile kurum arasında durum ayrışması | kritik | ara sıra | Faz 2 |
| S2.7 | Sahte kilit, toplu iptal | kritik | ara sıra | her ikisi |
| S2.8 | Bayat/donmuş veri | yüksek | ara sıra | her ikisi |
| S2.9 | Pay bazında işlem durdurma | yüksek | ara sıra | her ikisi |
| S2.10 | Süpürmede fiyat kaçması, emrimizin tavanı kilitlemesi | yüksek | sık | ağırlık Faz 2 |
| S2.11 | 17:59-18:10 bağlantı kopması, kapanışta eşleşmeme | yüksek | ara sıra | her ikisi |
| S2.12 | Gece yeniden başlatma, uyku, güncelleme | yüksek | ara sıra | her ikisi |
| S2.13 | Çift çalışma, yanlış parametre | yüksek | nadir | her ikisi (kritik: Faz 2) |
| S2.14 | Kurum limiti, emir reddi, takas nakdi | orta | ara sıra | Faz 2 |
| S2.15 | Kendi emrimizle eşleşme, aynı hissede art arda giriş | orta | sık | ağırlık Faz 2 |
| S2.16 | Hazırlık yok ya da bozuk model | orta | ara sıra | her ikisi |
| S2.17 | Pozisyon dosyası bozulması | orta | nadir | her ikisi |
| S2.18 | PC saatinin kayması | orta | ara sıra | her ikisi |
| S2.19 | Borsada teknik arıza, seans değişikliği | düşük | nadir | her ikisi |

**Eleştirmenin hakeme genel önerisi (karar değil, gündem):** En büyük üç açık şunlar:
- (1) Gün içinde bozulan pozisyondan çıkış yolunun olmaması (S2.1, S2.2, S2.7): derinlik verisiyle "erime çıkışı" ve
  "kalan emri iptal" gölgeleri.
- (2) Gece/sistemik riskin hiç sınırlanmaması (S2.3, S2.4): gece maruziyeti ve günlük zarar sınırının yalnız log olması.
- (3) Sanal muhasebenin gerçekleşemeyecek çıkışları gerçekleşmiş sayması (S2.3 taban, S2.5 brüt takas/tek fiyat, S2.9
  durdurma). Bu üçüncüsü Faz 2'den önce sanal sonuçların neyi ölçtüğünü değiştirir; tedbir listesi ve "satılamadı"
  durumu olmadan sanal kâr gerçek kârın üst sınırıdır.

Web kaynakları (VBTS tanımları ve BIGEN tedbiri):
[fintables: VBTS nedir](https://fintables.com/arastirma/yazilar/yatirim-stratejileri/volatilite-bazli-tedbir-sistemi-nedir/pdf),
[borsagundem: BIGEN.E tek fiyat (9 Haziran 2026)](https://www.borsagundem.com.tr/borsa-istanbuldan-3-hisseye-tedbir-karari-35).
Brüt takasta aynı gün/D+1 satış kısıtı ve emir paketinin iptal yasağı içerip içermediği aracı kurumla doğrulanmalı.
