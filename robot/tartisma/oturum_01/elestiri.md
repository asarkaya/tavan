# Oturum 01: Eleştirmen raporu (TavanRobot v1.2)

Kapsam: `robot/TavanRobot.cs` (v1.2, commit 75676b7), `KURALLAR.md`, `hazirlik.py`, `robot.py`, `canli_karsilastir.py`,
`kayit/strateji.py`, `kayit/TavanKayit.cs`, canlı çıktılar 7-9 Aralık 2026 (v1.1 ile üretildi) ve hazırlık dosyaları.
Kodda değişiklik yapılmadı. Satır numaraları `TavanRobot.cs` içindir; başka dosya için dosya adı yazılıdır.

Yeniden üretilebilir kontroller (Python, yalnız okuma): `hazirlik.agac_tahmin` ile hazırlık + canlı açılıştan puan yeniden
hesaplandı, bulut puanları (`tahmin/puanlar/<gün>.csv`) ve simülatör işlemleri (`strateji/<gün>/strateji_islemler.csv`)
karşılaştırıldı.

---

### E1.1: v1.2 eşzamanlılık düzeltmesi eksik: hata artık sessiz, kopya alınamayınca defter "kilitli" sayılıyor
- **Önem:** Kritik
- **Nerede:** `Kopya` 946-957; `DefterOku` 608-627; `SinyalBak` 641-645; `KuyrukIlerlet` 728-736
- **Sorun:**
  1. `Kopya(d.AskRows)` beş denemede de başarısız olursa `null` döner. Bu durumda 614. satırdaki `if (satislar != null)` döngüsü atlanır, `satisBos` `true` kalır ve 627. satırda `Kilit = alisF >= Tavan` olur. Yani **satış tarafı okunamayınca robot defteri kilitli sayıyor.** Sonuçları: kuyruk adayında sahte "ilk kilit" girişi (641-645), `OncekiKilit` doğru sanıldığı için `dv` kuyruk dolumu olarak sayılır (737) ve erken süpürmede satışlar `null` geldiği için emrin hepsi kuyruğa düşer (688-698).
  2. `BidRows`/`AskRows` gerçekten `List<T>` ise (v1.1'in yığın izinde `List`1.Enumerator.MoveNextRare` görünüyor) `ToArray()` sürüm kontrolü yapmaz. Bu yüzden InvalidOperationException neredeyse hiç atmaz; yazma sırasında alınan kopya **sessizce yırtık** olur. Liste temizlenip yeniden doldurulurken kopya boş ya da `null` dolu çıkabilir, araya ekleme sırasında kademeler kayabilir. v1.1'de bu durum en azından "OnTimer hata" diye loglanıyordu; v1.2'de iz bırakmıyor.
  3. Kopyalanan şey satır referanslarıdır. `MarketDepthRow` nesneleri yerinde güncelleniyorsa `Price` ile `Size` farklı anlardan okunur.
  4. Tek bir kötü görüntü kalıcı karara dönüşüyor: `KuyrukIlerlet` içinde en iyi alış bir tur tavan dışında okunursa kalan emrin **tamamı** dolmuş sayılıyor (728-736). Sahte kilit tek turda kuyruk girişi açıyor (643). Doğrulama ya da art arda iki tur şartı yok.
- **Kanıt:** Kod yolu yukarıda. v1.1 çıktısında 8 Ara 12:36:09 ve 9 Ara 14:16:49'da `Collection was modified ... at DefterOku` var, yani veri iş parçacığı listeleri OnTimer sırasında gerçekten değiştiriyor. 7 Ara PKART notunda "18:00 derinligi okunamadi" yazıyor: son turda `DefterOk=false` olmuş, yani okuma hataları üretimde de görülüyor. Kopya başarısızlığını ya da yırtık kopyayı sayan bir sayaç yok.
- **Test/doğrulama:** (a) Kod incelemesi: `satislar == null` iken `Kilit` değeri. (b) Masaüstü stres testi: bir iş parçacığı `List<MarketDepthRow>` üzerinde Clear/Insert/RemoveAt yaparken öteki 1 milyon kez `Kopya` çağırsın; null, boş ve sırası bozuk (alış fiyatları azalan değil) kopyalar sayılsın. (c) Canlıda dakika başına "kopya null / satır null / alış kademesi sırası bozuk / satış boş ama Son < Tavan" sayaçları loglansın. Robotun `Kilit` serisi aynı hisselerde TavanKayit `derinlik` kaydıyla saniye saniye karşılaştırılsın.
- **Önerilen yön:** Kopya alınamazsa `DefterOk=false` olsun, kilit sayılmasın. Alınan görüntü tutarlılıktan geçsin (fiyatlar sıralı, null yok, Price>0). Kilit bozulmasıyla dolum ve kuyruk girişi en az iki ardışık tutarlı görüntüyle onaylansın. Okunan değerler (Price, Size) satır başına bir kez yerel değişkene alınsın.

### E1.2: Gün içi yeniden başlatma pozisyonları bozuyor (kuyruk durumu kalıcı değil, 10:00'dan sonra açılışta robot tamamen pasif)
- **Önem:** Yüksek
- **Nerede:** `Poz` 173-178, `PozBaslik` 864, `PozisyonlariYaz` 866-890, `PozisyonlariOku` 892-919; `OnTimer` 240-244; `AcilislariBelirle` 434-441; `AcilisSonrasi` 498-509; `SeansSonu` 804-808
- **Sorun:**
  1. `pozisyonlar.csv` dosyasına `EmirKalan`, `Onumuzde` ve `Kilitledik` yazılmıyor. Seans içinde yeniden başlatınca "kuyrukta" pozisyonun `EmirKalan`'ı 0 okunur. 726. satırdaki filtre (`EmirKalan > 0`) yüzünden bu pozisyon bir daha dolmaz; 18:00'de ya "dolmadi" diye kapanır ya da kısmi dolumun kalanı sessizce kaybolur.
  2. `HazirlikYukle` yalnız 10:00'dan önce çağrılıyor (240), `AcilislariBelirle` yalnız 10:00-10:15 arasında (243). 10:00'dan sonra başlatılan robotta `_piyasaAcik` hiç `true` olmaz, 244. satır her turu keser ve **SeansIci, Satis1030, SeansSonu, KapanisOku o gün hiç çalışmaz.** 438-439. satırdaki "kuyruğu ve 18:00 kararı izlenecek" mesajı yalnız 09:54-10:00 arasında başlatılırsa doğru; bunun dışında ölü dal.
  3. Bunun yan etkisi: dünden kalan "D+1 bekliyor" pozisyonları o gün işlenmez. Ertesi gün `AcilisSonrasi` bu durumu bayat saymadığı için (498-499 listesinde yok) **D+2 açılışını D+1 kararı gibi değerlendirir**. Bugün açılan "kuyrukta/acik" pozisyonlar ise ertesi açılışta "robot önceki gün seans sonunda çalışmıyordu" diye satılır.
- **Kanıt:** Kod yolu yukarıda. Canlıda henüz yeniden başlatma yaşanmadı, ama v1.2'nin kurulması gün içinde yeniden başlatma gerektirebilir.
- **Test/doğrulama:** Sanal saatle masa testi: 7 Ara verisiyle 11:00'de `OnInit`. Beklenen: KTLEV kuyruk emri 13:46'da dolmalı, 18:00'de D+1'e kalmalı. Gerçekleşen (koda göre): hiçbir olay yok. Ayrıca pozisyonlar.csv'yi elle "kuyrukta" satırıyla verip `EmirKalan` değerine bakılsın.
- **Önerilen yön:** emir_kalan, onumuzde ve kilitledik dosyaya yazılsın. Hazırlık yüklemesi saatten bağımsız olsun. Gün içi başlatmada açılış fiyatı `Open` alanından alınsın ve D+1 kararları verilsin; verilemiyorsa durum açıkça "karar_yok" olsun ve ertesi gün D+1 gibi işlenmesin. 10:15 sonrası başlatmada da SeansSonu ve KapanisOku çalışsın.

### E1.3: Erken bacak simülatörün göremediği bir bölgede işlem açıyor (açılışın ilk 30 saniyesi, tavanın %95 altı)
- **Önem:** Yüksek
- **Nerede:** `SinyalBak` 646-652; `DefterOku` 628-636 (`Gecmis` 10:00'da başlıyor); `kayit/TavanKayit.cs` `TavanaYaklasanlariBul` (kayıt eşiği %5, tarama ~5 sn'de bir)
- **Sorun:** `Gecmis` 10:00:00'da dolmaya başlıyor, ilk kayıt açılış seansı fiyatı. Bu yüzden 10:00:30 civarındaki ilk erken sinyalde "hız", sürekli işlem hızı değil **açılış fiyatından o ana kadarki fark**. Simülatör (`strateji.py`) ise yalnız TavanKayit'in kaydettiği tick'lerle çalışıyor. TavanKayit bir hisseyi tavanın %95'ine yaklaşınca kayda alıyor ve simülatör 30 sn öncesine ait bir tick istiyor. Sonuç: açılışı %95'in altında olup hızla yükselen hisselerde **simülatör hiç sinyal üretemez, robot üretir.** Robot kanıtın kapsamadığı bir olay kümesinden işlem açıyor.
- **Kanıt:** 7 Ara UFUK: açılış 111,7, tavan 118,1, oran 0,946 (puanlar.csv), yani %95'in altında. Sinyal 10:00:31'de: `hiz %4.49` = (117,0 − 111,7) / 118,1, yani "önceki fiyat" açılış seansı fiyatı. Simülatörün 7 Ara işlemlerinde UFUK erken yok; karşılaştırmada "Yalnız canlıda: UFUK (erken)". Sonuç −8.231 TL, 7-9 Ara gerçekleşen toplam zararın (−8.748 TL) %94'ü. Ek tutarsızlık: süpürme ortalaması 116,00 ama sinyaldeki Son 117,0 (uz %0,93). Satış kademelerinde son işlemden ucuz emir varmış; ya fiyat ve derinlik eşzamanlı değil ya da sinyal bir sıçramaydı. Sinyal anındaki defter loglanmadığı için hangisi olduğu ayırt edilemiyor.
- **Test/doğrulama:** Kayıt verisinde açılışı tavanın %95 altında olan ve ilk 60 sn içinde %1'e yaklaşan olaylar sayılsın (günlük Yahoo ve 1 dk veriyle). Bunların tutma oranı ve getirisi KURALLAR'daki erken kanıtıyla (+%1,24) karşılaştırılsın. Robot ve simülatör erken girişleri gün gün eşleştirilsin; 7-9 Ara'da yalnız canlıda olanlar ayrıca listelensin.
- **Önerilen yön:** Ya ilk `ErkenSaniye` saniye boyunca erken sinyal verilmesin (önceki fiyat yalnız sürekli seanstan alınsın), ya da TavanKayit eşiği düşürülüp bu bölge simülatörde test edilsin. Sinyal anında Son, önceki fiyat ve ilk 5 satış kademesi loglansın.

### E1.4: "Puan uyumu" yanlış referansa göre ölçülüyor: bulut puanı aynı günün sonuçlarını içeren modelle hesaplanmış
- **Önem:** Yüksek (değerlendirme geçerliliği; kâğıt robotu ve simülatörü de etkiliyor)
- **Nerede:** `canli_karsilastir.py` (puan uyumu bölümü); bulut `tahmin/puanlar/<gün>.csv`; `strateji.py --puan-csv` (P0.75 / P0.6 filtreleri) → `robot.py`
- **Sorun:** C# değerlendirici doğru. 9 Ara'daki 0,021'lik ortalama fark robottan değil, bulut puanının **puanlanan günü eğitimde içeren** modelle üretilmesinden geliyor. Bulut puanı kâğıt robotun ve simülatörün aday filtresinde kullanıldığı için kâğıt sonuçlarında ileriye bakma (look-ahead) var. Canlı ve bulut arasındaki "yalnız bulut / yalnız canlı" aday farkları da bu yüzden anlamsız.
- **Kanıt (hepsi yeniden hesaplandı):**
  - Hazırlık özellikleri ve canlı açılışla, `agac_tahmin` ile 9 Ara: canlı `puan_degme` ile fark ortalama 0,00004, en büyük 0,0087 (en büyük fark logdaki yuvarlanmış XU100/XUTUM değerlerinden). C# ağaç değerlendirmesi Python ile birebir.
  - 41 hazırlık özelliği buluttakiyle aynı: seri, vol20, r20, m_tavan_dun'da fark 0/625; hacim20'de 10-14 hisse, gecmis_tutma'da 1-2 hisse küçük fark var.
  - Açılışa bağlı özellikleri değiştirmek (m_acilis_tavan 0-0,01 arası, XU100/XUTUM ±%0,2) ortalama farkı 0,0213'ten 0,0213-0,0221 aralığına götürüyor; yani farkı açıklamıyor.
  - **Bulut puanını ertesi günün hazırlık modeli (eğitim sonu = puanlanan gün) yeniden üretiyor:** 8 Ara puanları `model_degme_2026-12-09` ile ortalama 0,0013 / en büyük 0,0092 farkla tutuyor (>0,02 olan 0); robotun kendi modeliyle fark 0,0109. 9 Ara puanları `model_degme_2026-12-10` ile 0,0061 tutuyor (>0,02 olan 2); robotun modeliyle fark 0,0213 (>0,02 olan 295-297; XU100/XUTUM loglardan yuvarlak alındı).
  - Model günden güne kararsız: degme ağaç sayısı 114 → 83 → 189 (8, 9, 10 Ara). Erken durdurma kayan son %15 dilime göre yapılıyor (`model.py` `egit_lgb`). Eşiğe yakın adaylar her gün model gürültüsüyle değişebilir.
- **Test/doğrulama:** Akşam görevinin `puanla.py` çağrısındaki `--egitim-sonu` değerine bakılsın (beklenen D−1; bulgu D). Bulut puanı D−1 ile yeniden üretilip canlıyla fark yeniden ölçülsün (beklenen < 0,001). Kâğıt robot ve simülatör 7-9 Ara için D−1 puanlarıyla yeniden çalıştırılsın, aday seti farkı raporlansın.
- **Önerilen yön:** Karşılaştırma ve simülatör için puan, robotun kullandığı hazırlık modeliyle hesaplansın (tek kaynak `model_*_<gün>.csv`). Eğitimde sabit `random_state` ve sabit ağaç sayısı ya da birkaç günlük ortalama düşünülsün; günlük model değişiminin aday setine etkisi izlensin.

### E1.5: Risk katmanı yok: felaket stopu, günlük zarar sınırı, toplam maruziyet ve acil durdurma
- **Önem:** Yüksek
- **Nerede:** Risk yalnız `BekleyeniUygula` 672-674 (günde 8, açık 12); parametreler 49-57. Gün içi çıkış yalnız 18:00 sonrası (`SeansSonu`/`KapanisOku`).
- **Sorun:** Erken girişten sonra fiyat tabana kadar düşse de robot 18:08 kapanışına kadar bekliyor. Günlük ya da kümülatif zarar sınırı, toplam açık TL veya geceye kalan maruziyet sınırı, aynı gün çok sayıda bozulmada yeni girişi durduran bir mekanizma ve parametreyle veya dosyayla tetiklenen acil durdurma yok. AcikMaks=12 gecede 600.000 TL'ye kadar tavan hissesi taşımaya izin veriyor. Sanal aşamada kabul edilebilir, ama gerçek emre geçişte ilk eksik bu olur.
- **Kanıt:** 7 Ara UFUK: 116,00'dan alındı, 96,70'ten satıldı (−%16,6), gün içinde hiçbir kontrol yok. 9 Ara akşamı 7 açık pozisyon geceye kaldı (yaklaşık 350.000 TL, hepsi tavan hissesi, KTLEV üç gün üst üste). KURALLAR §6 sıkı stopları (%0,5, "ilk bozulmada sat") eledi, ama felaket stopu (örneğin −%7) ya da tavan → taban senaryosu hiç test edilmedi. `gecmis_analiz/RAPOR.md` "%2'lik stop daha iyi" diyor; `strateji.py` içinde `stop` ve `zaman` çıkışları zaten var.
- **Test/doğrulama:** `strateji.py` ızgarasında "erken u1 h0.3 d5000k|stop" yalnız geniş stoplarla (%5, %7, %10) 5 yıllık günlük ve 1 dk veride koşulsun; kuyruk getirisi ve en kötü gün dağılımı karşılaştırılsın. Robotta günlük zarar sınırı için canlı günlerin olay sırası yeniden oynatılsın.
- **Önerilen yön:** KURALLAR §4'e "kanıt değil tercih" etiketiyle felaket stopu, günlük zarar sınırı (örneğin −%3 sermaye), toplam ve gece maruziyet sınırı ve `C:\TavanData\robot\DUR` dosyasıyla acil durdurma eklensin; robot bunları uygulasın ve loglasın.

### E1.6: Geceye kalma kararı 17:59 anlık görüntüsüne bakıyor, kapanış seansı sonucuna bakmıyor; derinlik okunamazsa satıyor
- **Önem:** Yüksek
- **Nerede:** `SeansSonu` 773-811 (`kilitli = biliniyor && h.Kilit`); `KapanisOku` 814-826; `strateji.py` `kapanista_kilitli = bool(h.kilit[-1])`
- **Sorun:** KURALLAR §3 "gün tavanda kapandı" diyor; tanım kapanış seansı fiyatı. Robot ise 18:00'den önceki son turun kilit durumuna bakıyor. Kapanış seansında fiyat tavanın altında oluşsa da geceye kalıyor; 18:08:30'da elde tutulan pozisyonların kapanışı hiç kontrol edilmiyor (KapanisOku yalnız "kapanista satilacak" olanlara bakıyor). Simülatörde ise `kilit[-1]` TavanKayit'in son görüntüsü. TavanKayit 18:00'den sonra da aktif hisseleri kaydetmeye devam ettiği için bu görüntü kapanış seansı sonrasını gösterebilir; iki tanım farklı. Son turda `DefterOk=false` ise pozisyon "bilinmiyor" sayılıp satılıyor; o tur tek bir okuma hatasıysa kilitli bir pozisyon D+1 getirisi (+3,6 puan) kaçırılarak satılır.
- **Kanıt:** 7 Ara PKART'ın notunda "18:00 derinligi okunamadi" var. 5 pozisyonun 1'inde son görüntü yok (PKART gerçekte bozulmuştu, zarar oluşmadı). Kod yolları yukarıda.
- **Test/doğrulama:** Geceye kalan her pozisyon için 18:08:30 `Last` ile tavanı karşılaştıran bir log satırı eklensin ve Yahoo kapanışıyla karşılaştırılsın. Geçmiş 1 dk ya da kapanış verisinde "17:59'da kilitli, kapanışta tavanda değil" olaylarının sıklığı ölçülsün.
- **Önerilen yön:** Karar 18:08:30'da kapanış fiyatına göre verilsin (tavanda değilse kapanış seansında sat kuralına uygun). En azından son geçerli görüntü zamanıyla tutulsun ve 18:00'de okuma birkaç kez denensin. Simülatör tanımı aynı şekilde sabitlensin.

### E1.7: Aynı hissede ardışık ve eşzamanlı pozisyon: D+1 10:30 satışı ile aynı gün yeniden alış (churn)
- **Önem:** Orta
- **Nerede:** `SinyalBak`/`BekleyeniUygula` (açık pozisyon kontrolü yok, 666-716); `Satis1030` 760-770; KURALLAR §2 "aynı hissede günde tek pozisyon" ve §3
- **Sorun:** Robot dünden elde tuttuğu hisseye bugün yeni giriş açabiliyor. D+1 "10:30'da sat" kuralı hissenin o gün yeniden aday olup olmadığına ya da 10:30'da tavanda kilitli olup olmadığına bakmıyor. Sonuç: aynı hissede 100.000 TL maruziyet, ucuza satıp pahalıya geri alma ve çift komisyon.
- **Kanıt:** KTLEV: 8 Ara 10:30'da 11,85'ten satıldı, 15:18'de 12,16'dan yeniden alındı (+%2,6). 9 Ara 10:30'da 12,94'ten satıldı, 16:22'de 13,37'den yeniden alındı (+%3,3). BIGEN: 8 Ara 10:01'de yeni pozisyon açıldı, eski pozisyon (2003 lot) 10:30'a kadar elde kaldı ve tavan fiyatından (27,44, kilitli) satıldı. Ertesi gün BIGEN tavanda açtı ve tavanda kapandı.
- **Test/doğrulama:** 2024-2026 günlük veride "D+1 tavanda açmadı ama o gün yeniden aday (puan ≥ eşik, açılış > %2)" olayları için 10:30 satışı ile tutma (D+1 kapanış kuralı) karşılaştırılsın. Robot ve kâğıt defterde aynı hissede çakışan pozisyonlar sayılsın.
- **Önerilen yön:** KURALLAR'a açık kural yazılsın: elde pozisyon varken aynı hissede yeni giriş yok, ya da "D+1 hisse bugün de adaysa ve 10:30'da kilitliyse sat yerine tut" araştırılsın.

### E1.8: Kuyruk dolum modeli doğrulanamıyor ve orantılı iptal varsayımı iyimser
- **Önem:** Orta
- **Nerede:** `KuyrukIlerlet` 720-758 (özellikle 752-756); `SanalEmirYaz` DOLUM açıklaması 748
- **Sorun:** İptaller kuyruğa `Onumuzde/OncekiAlisLot` oranında dağıtılıyor. Girişten hemen sonra bu oran yaklaşık 1; arkamıza gelip iptal eden emirler de önümüzden düşülüyor, bu da dolumu hızlandırıyor. Ayrıca `dv` TotalSize farkından geliyor ve tüm işlemleri kapsıyor; simülatör yalnız tavan fiyatlı ve alıcı yönlü olmayan tick'leri sayıyor. DOLUM satırında `Onumuzde`, `dv` ve iptal ayrıştırması yok, bu yüzden hiçbir dolum sonradan denetlenemiyor. KURALLAR §5 kuyruk dolumunu en büyük iyimserlik olarak sayıyor (tutanların %24'ünden azında dolarsa kuyruk bacağı zarar eder).
- **Kanıt:** 8 Ara KTLEV: "önde 10.970.033 lot" ve 22 sn sonra (15:18:55) 4.111 lot doldu. Simülatör de aynı sonucu veriyor, yani hata ya da iyimserlik ortak modelde. 22 sn'de yaklaşık 133 milyon TL işlem ya da iptal gerekiyor ve hisse günü kilitli kapattı. 7 Ara KTLEV: canlıda 13:46:41'de tek seferde doldu, simülatörde 13:47:12-13:47:29 arasında 6 parçada; aynı mantıkla 30 sn fark var.
- **Test/doğrulama:** 8 Ara TavanKayit `islem_akisi.jsonl` dosyasında KTLEV için 15:18:33-15:18:55 arasında tavandan gerçekleşen adet toplansın. 11 milyon lottan çok küçükse dolum iptal varsayımından geliyordur. "Önümüzdeki iptal oranı" için alt sınır (iptaller önce arkadakilerden) ile üst sınır karşılaştırılıp dolum oranı aralık olarak raporlansın.
- **Önerilen yön:** DOLUM ve kuyruk olaylarına onumuzde_once, dv, iptal ve onumuzde_sonra alanları eklensin. İyimser ve kötümser iki dolum modeli paralel izlensin. Küçük gerçek emirle dolum ölçümü planlansın (araştırma raporunun "ölçülecek tek şey dolum" sonucu).

### E1.9: Bir hissedeki istisna bütün turu ve sonraki işleri iptal ediyor
- **Önem:** Orta
- **Nerede:** `OnTimer` 232-250 (tek try); `SeansIci` 588-598 (hisse başına try yok)
- **Sorun:** `SeansIci` içindeki herhangi bir istisna (DefterOku, KuyrukIlerlet, dosya) o turda kalan bütün hisseleri ve aynı turdaki `Satis1030`, `SeansSonu` ve `KapanisOku` adımlarını atlatıyor. Kalıcı bir istisna (örneğin bir hissenin bozuk derinlik nesnesi) 10:30 satışını o gün hiç çalıştırmayabilir. 18:00 adımları SeansIci 18:00'de durduğu için korunuyor.
- **Kanıt:** 8 ve 9 Ara yığın izleri: istisna `DefterOku → SeansIci → OnTimer` yolunu izleyip tur sonuna kadar yükseldi. v1.2 bu tek nedeni azaltıyor, yapıyı değiştirmiyor.
- **Test/doğrulama:** Masa testinde bir hissenin `GetMarketDepth`'i istisna atacak şekilde taklit edilsin ve 10:30'da "10:30 satilacak" pozisyonlarının satılıp satılmadığına bakılsın.
- **Önerilen yön:** Hisse başına try/catch kullanılsın, hata sayacı hisse ve dakika başına loglansın. Satis1030, SeansSonu ve KapanisOku SeansIci'den bağımsız try bloklarında çalışsın.

### E1.10: Defter ve rapor bütünlüğü: fiyatsız SATIS, SATIS satırı yazılmadan kapatma, maliyet tutarsızlığı
- **Önem:** Orta
- **Nerede:** `Kapat` 833-838 ve `KapanisOku` 821 (`double.NaN` fiyat); `SeansSonu` 788, 800-808 (SATIS yazmadan "kapandi"); `SanalEmirYaz` 848 (NaN → boş); `canli/kumulatif.py` 14 ve 17-18
- **Sorun:** (a) `Last` okunamazsa SATIS satırı boş fiyatla yazılıyor; `kumulatif.py` `float(r['fiyat'])` ile ValueError verip çöker. (b) "D+2 açılışı kaçırıldı" ve "D+1 kararı verilemedi" kapanışları SATIS satırı yazmıyor; kümülatif rapor bu pozisyonları sonsuza kadar açık ve alış fiyatından değerli gösterir. (c) `kumulatif.py` DOLUM satırında pozisyonu ALIS bilgisinin üstüne yazıyor; kısmi erken süpürme + sonraki dolum durumunda süpürülen lot ve fiyat kaybolur. (d) Robot hiç maliyet hesaplamıyor; simülatör %0,05, `robot.py` ve `kumulatif.py` taraf başına %0,075 kullanıyor. Üç kaynak birbirini tutmuyor.
- **Kanıt:** Kod satırları yukarıda. Bugüne kadar tetiklenmedi, ama E1.2 yolları ve veri kesintisi bunları tetikler.
- **Test/doğrulama:** Sentetik `sanal_emirler.csv` dosyasına (i) boş fiyatlı SATIS ve (ii) ALIS (lot>0) + DOLUM satırları konup `kumulatif.py` çalıştırılsın.
- **Önerilen yön:** Her kapanış bir SATIS satırı yazsın (fiyat yoksa `fiyat_kaynak=yok` ve akşam Yahoo doldursun). DOLUM, lotu ve maliyeti biriktirsin. Maliyet tek parametre olarak KURALLAR'da tanımlansın.

### E1.11: KURALLAR'da olmayan kural ve sayım farkları (uyum kuralı, dolmayan emrin günlük sınırı doldurması)
- **Önem:** Orta
- **Nerede:** `DuvarMinKat` 84-86 ve 653-661; `BekleyeniUygula` 672-674 ve 713; `robot.py` 153 ve 182
- **Sorun:** (a) "Duvar ≥ 2 × emir" uyum kuralı yalnız kodda var. KURALLAR §2'de yok, kâğıt robotta ve simülatörde de yok. "Kural kitabı tek kaynak" ilkesine aykırı ve canlı ile kâğıt arasında bilinçsiz fark yaratıyor. (b) Robot dolmayan kuyruk emrini de günlük 8'lik sınıra sayıyor (`_gunlukGiris++` emir anında); kâğıt robot dolmayanları sınırdan önce eliyor. Dolmayan emir çok olan günlerde robot sınıra daha erken ulaşır ve kâğıtla ayrışır. Açık sınırında bekleyen emirlerin sayılması da KURALLAR'da yazılı değil.
- **Kanıt:** 7 Ara INTEK erken sinyali uyum kuralıyla atlandı (12:55:43); INTEK kuyruk emri dolmadı ama 5. giriş sayıldı. 9 Ara sınır tam 8'e ulaştı (SARAE 16:49); arada bir emir dolmasaydı sonraki adaylar kaybedilecekti.
- **Test/doğrulama:** 7-9 Ara olay sırası DuvarMinKat=0 ve "yalnız dolanı say" ayarıyla yeniden oynatılsın, giriş farkı raporlansın.
- **Önerilen yön:** Uyum kuralı ve sayım tanımı KURALLAR'a gerekçesiyle yazılsın ya da koddan kaldırılsın; robot ve kâğıt robot aynı tanımı kullansın.

### E1.12: Seans saatleri sabit; yarım gün ve tatil takvimi yok
- **Önem:** Orta
- **Nerede:** `OnTimer` 240-248 (09:50, 09:55:30, 10:00, 10:15, 10:30, 17:30, 18:00, 18:08:30 sabit); `hazirlik.py` 32-39 (`TATIL` yalnız 2027, bayramlar "yaklaşık")
- **Sorun:** Yarım günlerde (arife) sürekli seans öğlen biter. Robot 18:00'e kadar defter okumaya çalışır, defter boş geldikçe `DefterOk=false` olur. 18:00'de bütün pozisyonlar "bilinmiyor" sayılıp kapanış fiyatından satılır: tavanda kapananlar dahil (E1.6). Kuyruk dolumu da öğleden sonra durur. Tatil yalnız "eşleşen < 30" sezgisiyle anlaşılıyor. Hazırlık takvimi 2027 dini bayramlarını yaklaşık veriyor, arifeler yok; `k_tatil_oncesi` özelliği de bu takvime bağlı. Matriks API'sinde `GetSessionTimes(symbol)` var (teknik doküman s. 30) ama kullanılmıyor. Ayrıca 09:54-09:55:30 arasında başlatılan robot taban almaz ve o gün hiç işlem yapmaz.
- **Kanıt:** Kod satırları yukarıda; doküman satırı "GetSessionTimes(string symbolName): Enstrümanın seans zamanlarını döner."
- **Test/doğrulama:** Saat taklidiyle 2027 arife günü (12:30 kapanış) senaryosu oynatılsın. BIST'in resmi 2027 takvimiyle `TATIL` karşılaştırılsın.
- **Önerilen yön:** Seans saatleri `GetSessionTimes` ile ya da hazırlık dosyasındaki bir "seans_bitis" alanıyla verilsin. Yarım gün listesi KURALLAR'da tutulsun ve hazırlık bunu robota iletsin.

### E1.13: Gözlemlenebilirlik eksik: tur süresi, atlanan turlar, okuma hataları, sinyal anı ve açılış teşhisi loglanmıyor
- **Önem:** Düşük
- **Nerede:** `Nabiz` 921-930; `OnTimer` 231 (atlanan tur sessiz); `OnInit` 220 (`_gun` boşken log kök klasöre gidiyor); `SanalEmirYaz` 842-860
- **Sorun:** Simülatördeki "0,5 sn gecikme" varsayımı tur süresine bağlı. 620 derinlik aboneliği ve TavanKayit ile aynı makinede çalışırken tur süresi ve `Interlocked` yüzünden atlanan tur sayısı ölçülmüyor; TavanKayit nabzı bunu yapıyor. Kopya ya da derinlik okuma hataları sayılmıyor (E1.1). Açılış teşhis satırı ("BazFiyat alanı var/yok", abonelik sayısı) gün klasörüne değil `robot\olaylar.txt` dosyasına gidiyor ve bulut kopyalarında görünmüyor; Baz'ın hangi kaynaktan geldiği bilinmiyor. Erken ve kuyruk girişinde defter görüntüsü kaydedilmiyor (E1.3, E1.8).
- **Kanıt:** 7-9 Ara gün klasörlerinin olaylar.txt dosyalarında açılış teşhis satırı yok. Nabız satırları yalnız aday, giriş, açık ve hazırlık bilgisini veriyor.
- **Test/doğrulama:** Bir gün boyunca tur süresi p50/p99 ve atlanan tur sayısı loglanıp TavanKayit'in "en uzun tur" değeriyle karşılaştırılsın.
- **Önerilen yön:** Nabıza tur sayısı, en uzun tur, atlanan tur, derinlik hatası ve kopya hatası eklensin. OnInit satırı ilk gün klasörüne de yazılsın. Giriş anında ilk 5 kademe ve Son/önceki fiyat ayrı bir CSV'ye yazılsın.

### E1.14: Kalıcılık ve saat sağlamlığı: atomik olmayan dosya değişimi, OnStopped yarışı, PC saatine bağımlılık
- **Önem:** Düşük
- **Nerede:** `PozisyonlariYaz` 883-886 (Delete + Move); `OnStopped` 254-258; `TrSimdi` 262
- **Sorun:** Delete ile Move arasında çökme ya da kilitlenme (antivirüs, OneDrive) olursa `pozisyonlar.csv` kaybolur. Bir sonraki başlatmada `PozisyonlariOku` dosyayı yok sayıp bütün açık pozisyonları sessizce unutur. `.tmp` dosyasından kurtarma yok. `OnStopped`, `_poz` listesini kilitle gezerken OnTimer aynı listeyi kilitsiz değiştirebiliyor (Collection was modified riski). Bütün saat sınırları yerel PC saatinden (`UtcNow + 3`) geliyor; saat kayması 09:50, 10:00 ve 18:00 kararlarını kaydırır.
- **Kanıt:** Kod satırları yukarıda.
- **Test/doğrulama:** Delete'ten sonra istisna taklit edilip yeniden başlatma denensin; OnStopped OnTimer sırasında çağrılsın.
- **Önerilen yön:** `File.Replace` kullanılsın ve başlangıçta `.tmp`/yedekten kurtarılsın. OnStopped OnTimer bayrağını beklesin. Seans saatleri Matriks sunucu zamanı ya da son işlem zaman damgasıyla karşılaştırılsın.

### E1.15: Açılış tespitinde küçük tutarsızlıklar: m_acilis_tavan tanımı, 10:15 kesimi, hep 1 olan bayrak
- **Önem:** Düşük
- **Nerede:** `PuanGenel` 518-524; `AcilislariBelirle` 443-450 ve 467-480 (geç açılış yalnız 10:15'e kadar)
- **Sorun:** C# `m_acilis_tavan` için yalnız açılış seansında işlem görüp tavanda açanları sayıyor ve `_hazir.Count`'a bölüyor; Python tanımı (`ozellikler.py` 109) açılışı olan ve tavanda açan herkes. İşlemsiz kilitli açılışların arttığı sıcak günlerde fark büyür. 10:15'ten sonra ilk işlemini yapan hisse ne puanlanır ne de D+1 kararı alır. `acilis_seansi` bayrağı üç günde de 625/625 hissede 1. 09:50 tabanı ile 09:55 değeri her hissede farklı çıkıyor; bayrak bilgi taşımıyor ve geç açılış dalı fiilen hiç çalışmıyor.
- **Kanıt:** Puanlar 7-9 Ara: `acilis_seansi=0` olan satır 0; açılış = baz olan 212/162/185 hisse de "eşleşti" sayılmış. Duyarlılık: m_acilis_tavan 0 ile 0,01 arasında değişince ortalama puan farkı en fazla yaklaşık 0,001 değişiyor; etki şu an küçük.
- **Test/doğrulama:** 09:50 ve 09:59 `Last`/`TotalSize` değerleri birkaç hisse için loglanıp açılış seansında gerçekten eşleşmeyen hisselerle (Yahoo hacmi 0 olan açılışlar) karşılaştırılsın.
- **Önerilen yön:** Açılış tespiti Matriks'in `Open` ya da seans durumu alanına dayandırılsın; m_acilis_tavan Python tanımıyla aynı yapılsın; 10:15 kesimi kaldırılsın.
