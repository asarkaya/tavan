# TavanRobot değişiklik günlüğü

`robot/TavanRobot.cs` (Matriks IQ Algo, sanal emirli canlı robot) sürüm geçmişi. Kural: tartışma oturumlarında kabul
edilen (ya da kısmen kabul edilen) her eleştiri ayrı bir sürüm ve ayrı bir commit olur. Sürüm numarası koddaki
`Surum` sabitiyle aynıdır. Kategoriler: **hata düzeltme**, **sağlamlık**, **loglama**, **kalıcılık**,
**KURALLAR uyumu**, **gölge parametre** (strateji kararı; varsayılan eski davranış, yalnız olaylar.txt'ye "GOLGE" satırı
yazar ya da kapalıdır; açıp açmamak Ali'nin kararıdır).

## Geçmiş (oturum öncesi)

| Sürüm | Tarih | Commit | Ne değişti |
|---|---|---|---|
| v1.0 | 2026-12-06 | e79b8f7 | İlk sürüm: hazırlık + iki LightGBM modelini okur, 10:00'da puanlar, erken ve kuyruk bacağında sanal emir, 18:00 geceye kalma, D+1/D+2 çıkışları, `pozisyonlar.csv` kalıcılığı. |
| v1.1 | 2026-12-06 | a643cee | Matriks derlemesi: `using System.Threading;` kaldırıldı (`Interlocked` tam adla), `Emir` metodu yeniden adlandırıldı. 7-9 Aralık canlı çıktıları bu sürümle üretildi. |
| v1.2 | 2026-12-08 | 75676b7 | "Collection was modified" (8 Ara 12:36, 9 Ara 14:16): derinlik listeleri `Kopya` ile kopyalanıp geziliyor. |

## Oturum 01 (2026-12-10, `tartisma/oturum_01/`)

### v1.3 (2026-12-10) — E1.1: derinlik kopyası doğrulanıyor, okunamayan defter kilit sayılmıyor
- **Ne değişti:**
  - `DefterOku`: `Kopya` alış ya da satış tarafında `null` dönerse tur "defter okunamadı" sayılır (`DefterOk=false`). Önceden satış kopyası `null` iken `satisBos=true` kalıyor ve defter **kilitli** sayılıyordu.
  - Yeni `KademeDogrula`: kopyada null satır, fiyat ≤ 0, negatif lot ya da sıra bozukluğu (alışta artan, satışta azalan fiyat) varsa görüntü yırtık sayılır ve tur atlanır. `Price`/`Size` satır başına bir kez okunur.
  - Erken süpürme (`BekleyeniUygula`) derinliği yeniden okumuyor; aynı turun doğrulanmış satış görüntüsünü (`Hisse.SatisF/SatisL`) kullanıyor (yeniden okuma `null` dönünce emrin tamamı kuyruğa düşüyordu).
  - Sayaçlar: kopya hatası, yırtık defter, şüpheli kilit (kilitli görünüyor ama son işlem tavanın altında) nabız satırına yazılır.
  - **Gölge parametre `OnayTur` (varsayılan 1 = v1.2 davranışı):** kuyruk girişi için kilit, kalan emrin dolmuş sayılması için kilit bozulması bu kadar ardışık tutarlı görüntüyle onaylanır. 1 iken tek görüntüyle verilen her karardan sonra "GOLGE OnayTur" satırı bir sonraki görüntüde kararın teyit edilip edilmediğini yazar.
- **Neden:** v1.2'de kopya alınamayınca defter sessizce kilitli sayılabiliyordu (sahte kuyruk girişi, sahte dolum); `List<T>.ToArray()` sürüm kontrolü yapmadığı için yırtık kopya iz bırakmıyordu.
- **Kategori:** hata düzeltme + sağlamlık + loglama; `OnayTur` gölge parametre.
- **Davranış değişikliği:** Yalnız hatalı okumalarda (önceden yanlış karar üretiyordu). Tutarlı defterde sonuç aynı.

### v1.4 (2026-12-10) — E1.2: gün içi yeniden başlatma (kuyruk durumu kalıcı, geç başlatmada pozisyonlar izleniyor)
- **Ne değişti:**
  - Yeni dosya `C:\TavanData\robot\kuyruk_durumu.csv` (`id;emir_kalan;onumuzde;kilitledik`, açık pozisyonlar). `pozisyonlar.csv` biçimi **değişmedi**. Başlangıçta bugünkü "kuyrukta" pozisyonların kalan lotu ve sırası buradan geri yüklenir. Dosya yoksa (eski sürüm) kalan lot = `lot − dolan`, kuyruk sırası ilk kilitli turda "kuyruğun sonu" olarak belirlenir ve loglanır.
  - Hazırlık saatten bağımsız yükleniyor (önce yalnız 10:00'dan önce).
  - 10:15'ten sonra başlatılan robot da "geç başlatma" dalına giriyor: `_piyasaAcik` hazırlık varsa açılıyor; kuyruk, 10:30 satışı, 18:00 kararı ve kapanış okuması çalışıyor (önce o gün hiçbiri çalışmıyordu). Hazırlık sonradan gelirse o anda açılır.
  - D+1/D+2 bayatlık kontrolü: hazırlıktaki `egitim_sonu` (= önceki işlem günü) ile "D+1 bekliyor" pozisyonun durum tarihi karşılaştırılıyor. Robot D+1 günü hiç çalışmadıysa ertesi açılış D+1 kararı gibi işlenmiyor, "D+1 günü kaçırıldı → açılışta satıldı" diye kapanıyor. "D+2 açılışta sat" için de neden metni doğru yazılıyor.
  - 10:30'dan sonra başlatılınca yapılan 10:30 satışı "GEC" notuyla yazılıyor.
- **Neden:** Kuyruk durumu dosyada olmadığı için yeniden başlatmada kuyruk emri bir daha dolmuyordu; 10:00 sonrası başlatmada robot o gün tamamen pasifti ve D+1 pozisyonu ertesi gün D+2 açılışında D+1 gibi değerlendirilebiliyordu.
- **Kategori:** hata düzeltme + kalıcılık. Dosya biçimi: yalnız yeni dosya eklendi.
- **Davranış değişikliği:** Kesintisiz çalışılan günlerde yok. Yeniden başlatmada pozisyon takibi artık sürüyor. Geç başlatmada açılış fiyatı bilinmediği için D+1 kararı yine verilmiyor (18:00'de "karar verilemedi").

### v1.5 (2026-12-10) — E1.3: erken sinyalin açılış bölgesi ve simülatör kapsamı gölgede izleniyor, giriş defteri kaydediliyor
- **Ne değişti:**
  - **Gölge parametre `ErkenAcilisSaniye` (varsayılan 0 = eski davranış):** > 0 olursa erken sinyaldeki "önceki fiyat" en erken 10:00:00 + bu kadar saniyede alınmış olmalı (açılış seansı fiyatı hız hesabına girmez).
  - Gölge loglar: "GOLGE ErkenAcilis" (önceki fiyat sürekli seansın ilk 5 sn'sinden, yani açılış seansı fiyatı) ve "GOLGE Kapsam" (önceki fiyat tavanın %5'inden uzak: TavanKayit o an kaydetmiyordu, akşam simülatörü bu sinyali üretemez). Aynı etiketler pozisyonun `not` alanına da yazılır (sütun biçimi aynı, serbest metin).
  - Yeni dosya `<gün>\giris_defter.csv`: her SINYAL ve UYGULA anında son fiyat, önceki fiyat ve zamanı, en iyi alış ve lotu, ilk 5 satış kademesi.
- **Neden:** 7 Ara UFUK (−8.231 TL, 7-9 Ara gerçekleşen zararın büyük kısmı) sinyalinin hızı açılış fiyatından hesaplanmıştı (111,7 → 117,0 / 118,1 = %4,49) ve simülatör bu bölgeyi göremiyor. Bölgeyi kapatmak sonuçları değiştiren bir strateji kararı olduğu için parametre kapalı bırakıldı.
- **Kategori:** gölge parametre + loglama.
- **Davranış değişikliği:** Yok (varsayılanla).

### v1.6 (2026-12-10) — E1.4: puan uyumu robotun kendi modeline göre ölçülüyor
- **Ne değişti:**
  - `canli_karsilastir.py`: yeni `--hazirlik` seçeneği. Verilirse canlı puanlar, robotun kullandığı `hazirlik_<t>.csv` + `model_degme/yak1_<t>.csv` ile `hazirlik.agac_tahmin` üzerinden yeniden hesaplanan referansla karşılaştırılır (C# `PuanHisse` mantığı: açılış, açılış mesafesi, piyasa geneli, baz farkında fiyat/temettü). Bulut puanı karşılaştırması "bilgi amaçlı" başlığıyla kalır.
  - `TavanRobot.cs`: 10:00'da "Puan genel: m_acilis_tavan=…; m_xu100_acilis=…; m_xutum_acilis=…" satırı tam hassasiyetle yazılır (referans hesap için). Yoksa betik "Puanlandi" satırındaki yuvarlak değerleri kullanır.
- **Doğrulama:** 8 Ara referans fark ortalama 0,00002 (en büyük 0,00005), 9 Ara 0,00003 (en büyük 0,00005). Aynı günlerde bulutla fark 0,0110 / 0,0213. 9 Ara bulut puanı `model_degme_2026-12-10` ile 0,0062 farkla yeniden üretildi: bulut modeli puanlanan günü eğitimde içeriyor (eleştirmenin bulgusu doğrulandı).
- **Kategori:** loglama + değerlendirme düzeltmesi (robot kararlarına etkisi yok).
- **Davranış değişikliği:** Yok. Robot dışı öneriler savunma.md'de (bulutta `puanla.py` eğitim sonu D−1; kâğıt robot/simülatör filtresi).

### v1.7 (2026-12-10) — E1.5: risk katmanı (gölge) ve acil durdurma dosyası
- **Ne değişti:**
  - **Gölge parametreler:** `RiskModu` (0 = gölge, varsayılan; 1 = uygula), `FelaketStopYuzde` (7), `GunlukZararLimitTL` (6000), `ToplamMaruziyetMaksTL` (300000), `GeceMaruziyetMaksTL` (300000). 0 olan sınır kapalı.
    - Felaket stopu: seans içinde son fiyat ortalama maliyetin %X altına inen pozisyon için "GOLGE FelaketStop" (pozisyon başına bir kez). `RiskModu=1` iken en iyi alıştan sanal satış (kalan kuyruk emri iptal).
    - Günlük zarar: bugün kapanan + açık pozisyonların maliyete göre K/Z (maliyetsiz) ~10 sn'de bir. Sınır aşılınca "GOLGE GunlukZarar"; `RiskModu=1` iken o gün yeni giriş yok.
    - Toplam maruziyet: girişte açık tutar + bekleyen emirler + yeni emir. Aşarsa "GOLGE Maruziyet"; `RiskModu=1` iken girilmez.
    - Gece maruziyeti: 18:00'de geceye kalan tutar her gün loglanır; sınır aşılırsa yalnız "GOLGE GeceMaruziyet" (hangi pozisyonun satılacağı tanımsız olduğu için uygulanmıyor).
  - **Acil durdurma:** `C:\TavanData\robot\DUR` dosyası varsa yeni sanal giriş yok (takip sürer). Dosya yokken davranış aynı.
  - KURALLAR §4 güncellendi.
- **Neden:** Gün içi hiçbir zarar kontrolü yoktu (7 Ara UFUK −%16,6); gerçek emre geçişte ilk eksik bu olur. Eşikler kanıtsız olduğu için uygulama kapalı.
- **Kategori:** gölge parametre (risk sınırları) + sağlamlık (DUR dosyası).
- **Davranış değişikliği:** Yok (varsayılanla ve DUR dosyası yokken).

### v1.8 (2026-12-10) — E1.6: 18:00 kararında son geçerli görüntü, kapanış seansı kontrolü (gölge)
- **Ne değişti:**
  - `SeansSonu`: son turda derinlik okunamadıysa son 60 sn içindeki son tutarlı görüntü kullanılır (`Hisse.SonGecerliZaman`; `Kilit` yalnız tutarlı görüntüde güncellendiği için son geçerli kilit durumudur). Tek okuma hatası kilitli pozisyonu "bilinmiyor → kapanışta sat" yoluna sokmaz. Kullanıldığında `not` alanına yazılır.
  - `KapanisOku` (18:08:30): geceye kalan her pozisyon için kapanış fiyatı bugünün tavanıyla karşılaştırılıp "Kapanis kontrol" satırı yazılır; tavanda değilse `not` alanına eklenir.
  - **Gölge parametre `KapanisTavanKontrol` (varsayılan 0):** 1 olursa 17:59'da kilitli olup kapanış seansı tavanın altında oluşan pozisyon kapanış fiyatından sanal satılır (18:08-18:10 kapanış fiyatından işlem). 0 iken "GOLGE KapanisTavan" satırı.
- **Neden:** KURALLAR §3 "gün tavanda kapandı" kapanış fiyatına bakıyor, robot 17:59 görüntüsüne bakıyordu; son tur okunamazsa kilitli pozisyon satılıyordu. Kararın 18:00'de verilmesi gerçek emir için zorunlu (kapanış seansı emri kapanış fiyatı belli olmadan girilir); bu yüzden 18:00 kararı korunup kapanış yalnız kontrol/gölge olarak eklendi.
- **Kategori:** sağlamlık (son geçerli görüntü) + loglama + gölge parametre.
- **Davranış değişikliği:** Yalnız 17:59 okuma hatası olup son 60 sn'de tutarlı görüntü bulunan pozisyonlarda (önce "bilinmiyor" diye satılıyordu, şimdi son geçerli kilit durumuna göre karar).

### v1.9 (2026-12-10) — E1.7: aynı hissede elde pozisyon varken giriş ve 10:30 satışı gölgede
- **Ne değişti:**
  - **Gölge parametre `AyniHisseAcikkenGiris` (varsayılan 1 = izin, eski davranış):** 0 olursa önceki günlerden elde pozisyon varken aynı hisseye yeni giriş yapılmaz. 1 iken "GOLGE AyniHisse" satırı.
  - `Satis1030`: satılan hisse bugün de adaysa ya da o an tavanda kilitliyse "GOLGE 1030" satırı (karar değişmez).
  - KURALLAR §2'ye bu durumun açıkça izinli olduğu ve test edilmediği yazıldı.
- **Neden:** 8 ve 9 Ara KTLEV 10:30'da satılıp aynı gün daha pahalıya yeniden alındı; 8 Ara BIGEN'de iki pozisyon aynı anda açıktı. KURALLAR bu durumu ne yasaklıyor ne tanımlıyordu.
- **Kategori:** gölge parametre + KURALLAR uyumu (belgeleme).
- **Davranış değişikliği:** Yok.

### v1.10 (2026-12-10) — E1.8: kuyruk dolumu denetlenebilir, kötümser model gölgede
- **Ne değişti:**
  - DOLUM açıklamasına kuyruk muhasebesi eklendi: `onde_once`, `islem` (iki tur arası TotalSize farkı), `onde_sonra`, `iptalle dusulen toplam` (iyimser modelin iptal varsayımıyla önümüzden düştüğü lot), `kotumser modelde kalan`. Kilit bozulma dolumunda önde kalan lot ve en iyi alış yazılır. (`sanal_emirler.csv` sütunları aynı; yalnız serbest metin `aciklama`.)
  - **Gölge kötümser model:** iptaller önce arkamızdaki lotlardan düşülür; dolumlar "GOLGE KotumserDolum" satırıyla loglanır, 18:00'de "Kuyruk modeli: iyimser dolan X/lot, GOLGE kötümser dolan Y/lot" satırı yazılır. Pozisyon ve dolum yine iyimser (akşam simülatörüyle aynı) modelden gelir.
  - `kuyruk_durumu.csv` sonuna üç sütun eklendi: `emir_kalan_k;onumuzde_k;iptal_toplam` (v1.4 dosyası; eski 4 sütunlu dosya okunabilir).
- **Neden:** 8 Ara KTLEV'de 10,97 milyon lot öndeyken 22 sn'de dolum; orantılı iptal varsayımı doğrulanamıyordu ve DOLUM satırı bunu denetlemeye yetmiyordu. Modeli değiştirmek simülatörden ayrışmak demek (strateji/ölçüm kararı), bu yüzden kötümser model yalnız gölgede.
- **Kategori:** loglama + gölge model.
- **Davranış değişikliği:** Yok.

### v1.11 (2026-12-10) — E1.9: istisnalar hisse ve adım başına yakalanıyor
- **Ne değişti:**
  - `OnTimer`: HazirlikYukle, TabanAl, AcilisSeansiTopla, AcilislariBelirle, SeansIci, Satis1030, SeansSonu, KapanisOku ayrı try bloklarında.
  - `SeansIci` hisse başına; `Satis1030`, `SeansSonu`, `KapanisOku` ve kapanış kontrolü pozisyon başına try/catch. Bir hissenin istisnası turun kalanını ve sonraki adımları atlatmıyor.
  - Yeni `IstisnaYaz`: aynı yer için günde en fazla 3 ayrıntılı "HATA" satırı (ilkinde yığın izi), toplam sayı nabızda (`istisna N`).
- **Neden:** 8 ve 9 Ara'da `DefterOku` istisnası tek try yüzünden turun kalanını kesti; kalıcı bir hata 10:30 satışını o gün hiç çalıştırmayabilirdi.
- **Kategori:** sağlamlık + loglama.
- **Davranış değişikliği:** Yalnız istisna olan turlarda (diğer hisseler ve adımlar artık işleniyor).

### v1.12 (2026-12-10) — E1.10: her kapanış SATIS satırı yazıyor, çıkış fiyatı kaynağı belli
- **Ne değişti:**
  - "D+2 açılışı kaçırıldı" ve "D+1 kararı verilemedi" kapanışları artık `Kapat` ile **SATIS satırı yazıyor** (fiyat 18:00 son fiyatı, açıklamada `fiyat_kaynak=18:00 …` ve "akşam Yahoo ile değerlenecek"). Önceden SATIS yazılmadan "kapandi" yapılıyor, kümülatif rapor bu pozisyonları sonsuza kadar açık görüyordu.
  - Yeni `CikisFiyati`: `Last` okunamazsa son tutarlı derinlik turundaki son fiyat kullanılır ve açıklamaya `fiyat_kaynak=son_bilinen HH:mm:ss` yazılır; hiçbiri yoksa fiyat yine boş (`fiyat_kaynak=yok`).
  - KURALLAR §4'e maliyet varsayımlarının tutarsız olduğu notu eklendi (karar Ali'de).
- **Neden:** Boş fiyatlı SATIS `kumulatif.py`'yi çökertir; SATIS'siz kapanış raporu bozar.
- **Kategori:** hata düzeltme (defter bütünlüğü) + KURALLAR belgeleme.
- **Davranış değişikliği:** Yalnız bu kenar durumlarda sanal_emirler.csv'ye ek SATIS satırı ve `cikis_fiyat` dolu. `kumulatif.py` (DOLUM birikimi, boş fiyat) robot dışı öneri.

### v1.13 (2026-12-10) — E1.11: uyum kuralı ve sayım tanımı KURALLAR'a yazıldı
- **Ne değişti:**
  - KURALLAR §2: "Duvar ≥ 2 × emir" uyum kuralı gerekçesiyle (§4 tavan yaratmama) ve "kâğıt robotta/simülatörde yok" notuyla yazıldı.
  - KURALLAR §4: günlük sınır emir anında sayılır, açık sınırına bekleyen emirler dahil; `robot.py`'nin dolmayanı önceden elemesinin bilinen fark olduğu yazıldı.
  - Robot: dolmayan emir 18:00'de kapanırken "günlük sınırdan sayılmıştı" satırı (karşılaştırmayı kolaylaştırır). Parametre yorumu güncellendi.
- **Neden:** Kod KURALLAR'da olmayan bir kural uyguluyordu ("kural kitabı tek kaynak" ilkesi). Sayımın emir anında yapılması canlıda tek uygulanabilir tanım olduğu için robot değiştirilmedi; düzeltilmesi gereken taraf kâğıt robot (robot dışı öneri).
- **Kategori:** KURALLAR uyumu + loglama.
- **Davranış değişikliği:** Yok.

### v1.14 (2026-12-10) — E1.12: yarım gün desteği ve erken biten seans uyarısı
- **Ne değişti:**
  - Yeni isteğe bağlı dosya `C:\TavanData\robot\yarim_gunler.txt` (`yyyy-MM-dd;HH:mm` = sürekli seans bitişi). Bugün listedeyse 18:00 kararı, kapanış okuması (bitiş + 8,5 dk) ve son giriş (bitiş − 30 dk) bu saate göre kayar. Dosya yoksa ya da bugün listede değilse 18:00 (eski davranış).
  - İzlenen hisselerin hiçbirinin derinliği 5 dk okunamazsa "seans erken bitmiş olabilir" uyarısı.
  - KURALLAR §2 son giriş saati notu güncellendi.
- **Neden:** Yarım günde robot 18:00'e kadar boş defter okuyup bütün pozisyonları "bilinmiyor" diye kapanıştan satardı. `GetSessionTimes` dokümanda var ama dönüş tipi ve çalıştığı doğrulanmadığı için (derleme riski) kullanılmadı; hazırlık dosyası biçimi de değiştirilmedi.
- **Kategori:** sağlamlık.
- **Davranış değişikliği:** Normal günlerde yok. Liste Ali tarafından doldurulmalı (2027 arifeleri).

### v1.15 (2026-12-10) — E1.13: tur süresi, atlanan tur ve açılış teşhisi loglanıyor
- **Ne değişti:**
  - `OnTimer` süresi `System.Diagnostics.Stopwatch` ile ölçülüyor (TavanKayit'te çalışan API, tam adla). Nabız satırına 10 dk'lık tur sayısı, ortalama ve en uzun tur (ms), 500 ms'yi aşan tur sayısı ve önceki tur bitmediği için atlanan tur sayısı (`Interlocked.Increment`) eklendi. Sayaçlar seans dışında da her 10 dk sıfırlanır.
  - OnInit teşhis satırı (abonelik sayıları, BazFiyat/PClose alanı) ilk gün klasörüne de "Baslangic:" satırı olarak yazılıyor (önce yalnız `robot\olaylar.txt`'ye gidiyordu).
  - (Giriş anı defter görüntüsü v1.5'te `giris_defter.csv` ile, okuma hata sayaçları v1.3'te, istisna sayacı v1.11'de eklendi.)
- **Neden:** Simülatörün 0,5 sn gecikme varsayımı tur süresine bağlı; 620 derinlik aboneliğiyle tur süresi ölçülmüyordu. Teşhis satırı bulut kopyalarında görünmüyordu.
- **Kategori:** loglama.
- **Davranış değişikliği:** Yok.

### v1.16 (2026-12-10) — E1.14: atomik dosya değişimi, kurtarma ve OnStopped yarışı
- **Ne değişti:**
  - `DosyaYaz` (pozisyonlar.csv, kuyruk_durumu.csv): `File.Replace(tmp, asil, .bak)`; desteklenmezse eski dosya önce `.bak`'a kopyalanıp sonra değiştirilir. Delete ile Move arasında çökmede artık dosya kaybolmuyor.
  - Okumada `KurtarmaYolu`: asıl dosya yoksa başlığı doğru `.tmp` ya da `.bak` kullanılır, loglanır ve asıl dosya yeniden yazılır. Önceden pozisyonlar sessizce unutuluyordu.
  - `OnStopped`: süren OnTimer turunun bitmesini en fazla ~5 sn bekler (`Interlocked.CompareExchange` + `System.Threading.Thread.Sleep`, tam adla; yeni using yok), sonra yazar.
- **Reddedilen kısım:** PC saatine bağımlılık. TavanKayit ve akşam simülatörü de aynı PC saatini kullandığı için robotla tutarlı; kullanılan Matriks API'lerinde sunucu saati yok. Öneri: Windows saat eşitlemesi açık tutulsun.
- **Kategori:** kalıcılık + sağlamlık.
- **Davranış değişikliği:** Yok (dosya biçimleri aynı; yanlarında `.bak` dosyaları oluşur).

### v1.17 (2026-12-10) — E1.15: m_acilis_tavan Python tanımıyla aynı, geç açılış gölgede, açılış teşhisi
- **Ne değişti:**
  - `PuanGenel`: `m_acilis_tavan` sayımında "açılış seansında işlem" şartı kaldırıldı (`ozellikler.py`: açılışı olan ve tavanda açan herkes). 10:00'da açılışı belli olanlar zaten açılış seansında eşleşenler olduğu için bugünkü sonuç değişmiyor.
  - `AcilisSonrasi` → tavan/baz kısmı `TavanBazBelirle` olarak ayrıldı (davranış aynı).
  - Yeni `GecAcilisGolge` (10:15-17:30, ~10 sn'de bir): 10:15'ten sonra ilk işlemini yapan hisse puanlanır, `puanlar.csv`'ye `acilis_seansi=0` ve aday bayrakları 0 olarak yazılır; kesim olmasaydı aday olacaksa ya da açık pozisyonu varsa "GOLGE GecAcilis" satırı. Aday yapılmaz, D+1 kararı verilmez (kural aynı).
  - 10:00'da "Acilis teshis" satırı: eşleşti sayılan hisse sayısı, bunlardan açılışı baza eşit olanlar, THYAO/GARAN/ASELS/XU100 için 09:50 ve 09:59 son fiyat/toplam adet.
  - KURALLAR §1'e canlıdaki açılış tanımı ve 10:15 kesimi yazıldı.
- **Doğrulama notu:** Eleştirmenin "acilis_seansi=0 olan satır 0" tespiti 7 Ara için doğru, 8 Ara'da 4, 9 Ara'da 3 hissede geç açılış dalı çalışmış. Açılışı baza eşit 212/162/185 hisse doğrulandı.
- **Kategori:** KURALLAR uyumu (Python tanımı) + loglama + gölge.
- **Davranış değişikliği:** Yok.

### v1.18 (2026-12-10) — Hakem denetimi düzeltmeleri (oturum 01 RAPOR.md)
- **Ne değişti:**
  - `OncekiGunMu` (v1.4 D+1 bayatlık kontrolü): "D+1 günü kaçırıldı" kararı yalnız hazırlıktaki `egitim_sonu` pozisyonun durum tarihinden **sonraysa** verilir. Önceden ikisi eşit değilse (ör. akşam verisi bir gün eksik geldi ve `egitim_sonu` = D−2 oldu) robot çalışmaya devam ettiği halde bütün "D+1 bekliyor" pozisyonlar açılışta "kaçırıldı" diye satılırdı. `egitim_sonu` durum tarihinden önceyse eski (v1.3) davranış: normal D+1 kararı.
  - `AcilisSonrasi`: açık pozisyonu olmayan hisse için `PozisyonlariYaz` çağrılmıyor. v1.4/v1.16 ile her çağrı iki dosya (`pozisyonlar.csv`, `kuyruk_durumu.csv`) + `File.Replace` + `.bak` yazıyordu; 10:00:00 turunda ~600 hisse için ~1.200 dosya değişimi oluyor ve ilk tur uzuyordu. İçerik değişmediği için sonuç aynı.
  - `GunKontrol` uyarısı: "açılış seansı izlenemedi" uyarısı 09:50 yerine 09:54'ten sonra başlatmada yazılır (09:50-09:54 arasında başlayan robot tabanı yine alır ve açılışı izler; uyarı yanlıştı).
  - KURALLAR §1: `m_acilis_tavan` için "Python tanımıyla aynı" ifadesi düzeltildi (robot 10:00'da işlemsiz tavan açılışlarını göremez; fark küçük).
- **Neden:** Hakem denetimi (oturum 01 `RAPOR.md`): v1.4'te veri eksikliğine karşı kırılgan karşılaştırma, v1.16 ile artan 10:00 dosya yükü, yanlış uyarı metni, KURALLAR'da fazla iddialı ifade.
- **Kategori:** hata düzeltme + sağlamlık + KURALLAR belgeleme.
- **Davranış değişikliği:** Normal günde yok. Yalnız akşam verisi eksik geldiğinde D+1 pozisyonları yanlışlıkla satılmaz.

## Ali'nin kararları (2026-12-10, oturum 01 sonrası)

### v1.19 (2026-12-10) — Hakem önerilerinin kabulü
Ali, oturum 01 `RAPOR.md`'deki "Ali'nin karar vermesi gereken konular" tablosundaki hakem önerilerinin hepsini kabul etti.
- **Ne değişti:**
  - `ErkenAcilisSaniye` varsayılanı 0 → **30**: erken sinyalin önceki fiyatı en erken 10:00:30'dan; erken giriş en erken 10:01:00 (E1.3).
  - Maliyet varsayımı tek değer: **taraf başına %0,075** (KURALLAR §4). Canlı robot maliyet hesaplamadığı için kodda değişiklik yok; `strateji.py` (PR #2 dalı) %0,05'ten bu değere çekilmeli (robot dışı açık konu).
  - `robot/yarim_gunler.txt` eklendi: `2027-03-08;12:30` (Ramazan Bayramı arifesi), `2027-10-28;12:30` (Cumhuriyet Bayramı arifesi). Kurban arifesi 15 Mayıs 2027 cumartesi. Kalan 2026 günlerinde yarım gün yok. Tarihler Diyanet 2027 takviminden; BIST 2027 tatil tablosu henüz yayımlanmadı, yayımlanınca saatlerle birlikte doğrulanacak (2026 arifelerinde piyasa 12:40'ta kapandı → sürekli seans 12:30). Dosya PC'de `C:\TavanData\robot\yarim_gunler.txt`.
  - Değişmeyenler (hakem önerisiyle): `OnayTur = 1`, `KapanisTavanKontrol = 0`, `AyniHisseAcikkenGiris = 1` (2 hafta gölge satırları izlenecek), `RiskModu = 0` (önce stop ızgarası), `DuvarMinKat = 2`, 10:15 geç açılış kesimi.
- **Kategori:** strateji kararı (Ali) + KURALLAR uyumu.
- **Davranış değişikliği:** Var: açılışın ilk 30 saniyesindeki erken girişler yapılmaz (7 Ara UFUK gibi). Diğer her şey v1.18 ile aynı.

## Oturum 02 (2026-12-10/11, tartisma/oturum_02/)

Girdi: `senaryolar.md` (Eleştirmen, S2.1-S2.19), `savunma.md`, `kararlar.md` (Hakem; uygulama paketi K2.1-K2.10).
Ortak kural: mod parametrelerinin hepsi varsayılan 0; normal günde alım-satım kararları v1.19 ile aynı. Yeni bilgi
`<gün>\golge.csv`, `olaylar.txt` ve yeni dosyalara yazılır; `pozisyonlar.csv`, `sanal_emirler.csv`, `puanlar.csv`,
`kuyruk_durumu.csv` sütunları ve hazırlık biçimi değişmedi (yalnız açıklama/neden/not metinleri uzayabilir).
Yeni çağrılar karar adımlarından ayrı `try` bloğunda: bir gölge/iz istisnası kilit, dolum ya da giriş kararını atlatmaz.

### v1.20 (2026-12-10) — K2.1: kuyruk izi altyapısı ve erime izleme
- **Senaryo:** S2.1 (Eleştirmenin 1. sorusu), S2.2, S2.7; Savunucunun a8, a9 önerileri.
- **Ne değişti:**
  - Yeni iç sınıflar `KuyrukAn` (zaman, tavandaki alış lotu, toplam adet) ve `GolgeKayit` (pozisyon başına gölge kural
    kaydı; K2.2, K2.3, K2.10 kullanır). `Hisse`'ye kilit dönemi alanları (`KIz` ≤ 35 sn iz, `KilitAktif`, `KilitBas`,
    `KilitBitis`, `KilitSure`, `ZirveLot`, `SonIslemZaman`, `IzSatir`...), `Poz`'a `OndeGiris` ve `Golge` listesi. Hepsi
    yalnız bellekte.
  - Yeni `KuyrukIzi` (`SeansIci`'de `KuyrukIlerlet`'ten hemen sonra, kendi `try`'ında): kilit dönemini, zirveyi, izi ve
    `SonIslemZaman`'ı (TotalSize arttığı tutarlı tur) günceller. `KuyrukIlerlet` bu turun adet artışını `h.SonDv`'ye
    yazar (yalnız atama, dolum aritmetiği aynı).
  - Yeni `KuyrukOlcu`: ortak metrikler (`satis_pencere`, `pencere_sn`, `baski`, `erime`, `hiz5`, `bitis_sn`); `yetisir`
    için kod sabiti `YetismeMs = 1500`.
  - `olaylar.txt` IZ satırları (yalnız hissede dolmuş ya da bekleyen emri olan açık pozisyon varken, hisse başına günde
    en fazla 12, aşılınca bir kez "IZ siniri"): `IZ Kuyruk %50: ...` (kilit dönemi başına bir kez), `IZ Kuyruk bitti: ...`,
    `IZ Kilit yeniden: ...` (bitişten sonraki 60 sn içinde).
  - Kilit bozulurken DOLUM açıklamasına (`sanal_emirler.csv`, yalnız metin): `giris onde O` (yeniden başlatmadan sonra
    `?`), `iptalle dusulen toplam I`, `giristen N sn`, `kilit suresi N sn`.
  - `GOLGE FelaketStop` satırına `, en iyi alista L lot (pozisyon D lot)`.
  - `GolgeYaz` ve `golge.csv` başlığı (kararlar.md'deki 25 sütun). Bu sürüm dosyaya henüz yazmaz.
- **Hakem tasarımından küçük fark:** Kilit dönemi `!h.OncekiKilit` yerine `KilitAktif` bayrağıyla izlenir ve "kuyruk
  bitti" yalnız en iyi alış tavanın altına inince sayılır (hakemin metnindeki tanım). Kilitli görünmeyen ama alışı
  tavanda kalan tek tur (yırtık/toplama görüntüsü) dönemi bitirip `KilitBas`'ı sıfırlamasın diye. Normal akışta aynı.
- **Tanım uyumu (`strateji.py`, PR #2 dalı `kayit/strateji.py`):** `erime` aynı (kilit içi zirveye göre). `baski`:
  simülatör son 30 sn'deki tavan fiyatlı, satıcı yönlü (BidAsk=2) işlem adedini kullanır ve pencereyi kilit başıyla
  sınırlamaz; robotta işlem yönü yok, kilitliyken bütün işlemler tavandan ve satıcı yönlü olduğu için pencere kilit
  başından kesilir (kilitten önceki tavan satışları sayılmaz). Fark yalnız kilidin ilk 30 sn'sinde; K2.2 tetiği zaten
  `pencere_sn ≥ 10` ister. Simülatörde `pencere_sn` koşulu yok.
- **Kategori:** loglama / izleme.
- **Davranış değişikliği:** Yok. Yalnız yeni log satırları ve açıklama metni. Bellek: izlenen hisse başına ≤ ~70 kayıt.
- **Yeni parametre:** Yok (kod sabiti `YetismeMs = 1500`).

### v1.21 (2026-12-10) — K2.2: gölge erime/baskı çıkışı (Ali'nin 1. örneği)
- **Senaryo:** S2.1 (tavan erimesi; G2 "dolmuş pozisyon için gün içi çıkış yolu yok").
- **Ne değişti:**
  - Yeni `ErimeCikisBak` (`KuyrukIzi`'den sonra, kendi `try`'ında). Kapsam: bu hissede `Dolan > 0` ve durum `acik`,
    `kuyrukta` ya da `D+1 tavanda acti` pozisyonlar (kısmen dolmuş kuyruk emri dahil). İki kural, pozisyon başına günde
    birer kez ve ayrı kayıt: `ERIME_BASKI` (`baski ≥ ErimeBaskiYuzde/100` ve `pencere_sn ≥ 10`), `ERIME_ERIME`
    (`erime ≥ ErimeYuzde/100` ve `zirve ≥ 2 × Dolan`). Gölge fiyat bugünkü tavan, gölge lot `min(Dolan, kuyruk)`.
  - Mod 0: `GOLGE ErimeCikis: X (id, durum) kural BASKI baski ..., erime %..., hiz ..., bitis ~N sn, yetisir evet/hayir;
    ErimeCikisModu=1 olsaydi L lot tavandan (T) satilirdi.` + `golge.csv` TETIK (`yetisir = 0` ise açıklama
    "yaris kaybedilebilir").
  - Sonuç satırları: kilit bitince bir kez ARA ("kilit tetikten N sn sonra bitti; simdi en iyi alis F"); 18:00'de
    SONUC_1800 + `GOLGE ErimeCikis sonuc: ...` ("18:00 kilitli: geceye kaldi ..." / "kilitli degil: kapanista satilacak");
    aynı gün `Kapat` içinde SONUC (`gercek_fiyat`, `fark_tl = (golge_fiyat − gercek_fiyat) × golge_lot`, pozitif = kural
    kazandırırdı). Geceye kalanın sonucu `golge_degerlendir.py` ile id üzerinden.
  - Mod 1 (Ali açarsa): yalnız `yetisir = 1` ve `kuyruk ≥ 2 × Dolan` ise; önce kalan emir IPTAL, sonra tavandan SATIS
    ("erime cikisi (KURAL) tavandan"), `PozisyonlariYaz`, `BugunGirdi = true`. Değilse "ErimeCikis uygulanamadi: ... yaris /
    kuyruk yetersiz".
- **Hakem tasarımından farklar:** (1) Gölge kayıtları `p.GolgeErime*` alanları yerine pozisyonun `Golge` listesinde
  (kural başına bir kayıt), çünkü iki kural ayrı değerlendirilecek ve ikisinin de SONUC satırı gerekiyor. (2) Mod 1
  satış fiyatı `p.Tavan` değil **bugünkü** `h.Tavan`: `D+1 tavanda acti` pozisyonunda `p.Tavan` giriş gününün tavanıdır.
- **Kategori:** gölge parametre (strateji kararı Ali'nin).
- **Davranış değişikliği:** Yok (mod 0).
- **Yeni parametreler:** `ErimeCikisModu = 0`, `ErimeBaskiYuzde = 30`, `ErimeYuzde = 30`.
- **Yeni satırlar:** `GOLGE ErimeCikis`, `GOLGE ErimeCikis sonuc`; `golge.csv` kuralları `ERIME_BASKI`, `ERIME_ERIME`
  (olay TETIK, ARA, SONUC_1800, SONUC). KURALLAR.md'ye §8 (gölge kurallar) eklendi.

### v1.22 (2026-12-10) — K2.3: gölge kalan kuyruk emri iptali (Ali'nin 2. örneği)
- **Senaryo:** S2.2 (kısmi dolum + çözülme; EGEPO 9 Ara), S2.7 ile ilgili.
- **Ne değişti:**
  - Yeni `KuyrukIptalGolge` (`ErimeCikisBak`'tan sonra, kendi `try`'ında). Kapsam: bugünkü `EmirKalan > 0` emirler,
    hisse kilitli. Kurallar: `IPTAL_BITIS` (`hiz5 > 0`, `bitis_sn ≤ IptalBitisSn`, `pencere_sn ≥ 3`) ve `IPTAL_BASKI`
    (K2.2'deki baskı koşulu, aynı `ErimeBaskiYuzde`). **Hakem düzeltmesi uygulandı:** bitiş `Onumuzde / hız` değil,
    bütün tavan kuyruğunun `kuyruk / hiz5` süresi.
  - Mod 0: `GOLGE KuyrukIptal: X (id) kural BITIS, kalan K lot (dolan D), onde O, kuyruk A, hiz H lot/sn, kuyruk bitisi ~N
    sn, baski b, yetisir evet/hayir; IptalModu=1 olsaydi kalan K lot iptal edilirdi.` + `golge.csv` TETIK
    (`golge_lot = K`, `golge_fiyat = tavan`).
  - `KuyrukIlerlet`'e iki kanca (yalnız sayaç; dolum aritmetiği aynı): kuyruktan dolumda `KuyrukSonra += al`, bozulmada
    `BozulmaSonra += al0` ve `GOLGE KuyrukIptal sonuc: X (id) bozulmada dolan al0 lot iptal olsaydi dolmazdi (tetikten N sn
    sonra, kural ...)`.
  - 18:00 (`SeansSonu`, IPTAL satırından önce): SONUC_1800 "tetikte kalan K; sonra kuyruktan a, bozulmada b doldu,
    dolmayan c; 18:00 kilitli/degil" + olaylar özet satırı. Aynı gün `Kapat`: SONUC (`golge_lot = a + b`,
    `fark_tl = (gercek_fiyat − tavan) × (a + b)`; negatif = iptal zararı önlerdi, pozitif = kârı kaçırırdı).
  - Mod 1 (Ali açarsa): yalnız `yetisir = 1` ise `IPTAL` sanal emri, `EmirKalan = EmirKalanK = 0`; `Dolan == 0` ise durum
    `kapandi`, `cikis_neden = "iptal (kuyruk bitisi)"` (baskı kuralında "iptal (kuyruk baskisi)"), değilse `acik`. Yarış
    kaybedilecekse "iptal yetismezdi". Günlük giriş sayısı geri alınmaz.
- **Yorum:** "Emir başına bir kez" iki kural için ayrı ayrı uygulandı (K2.2 gibi), iki tetik ayrı değerlendirilebilsin.
- **Kategori:** gölge parametre.
- **Davranış değişikliği:** Yok (mod 0). İyimser/kötümser dolum sonuçları aynı (kancalar yalnız gölge sayacını artırır).
- **Yeni parametreler:** `IptalModu = 0`, `IptalBitisSn = 10`.
- **Yeni satırlar:** `GOLGE KuyrukIptal`, `GOLGE KuyrukIptal sonuc`; `golge.csv` kuralları `IPTAL_BITIS`, `IPTAL_BASKI`.

### v1.23 (2026-12-10) — K2.4: satılabilirlik ve çıkış fiyatı kaynağı etiketleri
- **Senaryo:** S2.3 (gece haber, D+1 taban kilidi; G3), S2.9 (pay bazında durdurma, bayat son fiyat), S2.11 (kapanışta
  eşleşme yok); Savunucunun a6, a7 önerileri.
- **Ne değişti** (yalnız metin; fiyat ve karar aynı):
  - `OnInit`: `LimitDown` alanı yalnız `Enum.TryParse` ile alınır (başlangıç satırında "LimitDown var/yok"). Yeni
    `TabanFiyat`: önce bu alan; yoksa ya da 0 ise `baz × 0,9` fiyat adımına yukarı yuvarlanır (yaklaşık, etikette `taban~`).
  - `AcilisSonrasi` az likit D+1 satışı: açılış ≤ taban + 0,5 adım ise neden metnine
    `" | GOLGE satilamayabilirdi: acilis taban fiyatinda (taban kilidi?)"`.
  - `Satis1030` (defter aynı turda taze): `" | GOLGE satilamazdi: alis yok"` (defter tutarlı ve en iyi alış yok) ya da
    `" | GOLGE kismen: en iyi alista L lot"` (alış lotu < dolan), son fiyat tabandaysa `" | taban"`.
  - `SeansSonu` 18:00'de açık pozisyonu olan hissenin `TotalSize`'ı `h.Toplam1800`'e yazılır. `KapanisOku` 18:08:30'da
    değişmemişse `" | GOLGE kapanista eslesme yok"`, kapanış fiyatı tabandaysa `" | taban"`.
  - `CikisFiyati` kaynağı `Last` iken: bugün hiç işlem yoksa (`TotalSize` hâlâ 09:50 değerinde) `last_bugun_islem_yok`;
    `TotalSize` son görülen değerinde ve son işlem (`SonIslemZaman`, v1.20) 10 dk'dan eskiyse `last_bayat HH:mm`. Mevcut
    kural (kaynak "last" değilse neden metnine yazılır) sayesinde metne girer. Robot son işlemi hiç görmediyse (yeniden
    başlatma) "bayat" denmez (yanlış etiket olmasın).
  - Her etiketli satış (yukarıdakiler ve `last_...` kaynaklı kapanışlar) için `golge.csv` `SATILAMAZ` satırı
    (`gercek_fiyat` = sanal satış fiyatı, açıklama = etiket) ve `GOLGE Satilamaz: X (id) L lot F'den satildi sayildi ama:
    ... (sanal kar ust sinir)`.
- **Kategori:** etiket / sanal dürüstlük.
- **Davranış değişikliği:** Yok. Yalnız `sanal_emirler.csv` açıklaması ve `pozisyonlar.csv` `cikis_neden` metni uzayabilir.
- **Yeni parametre:** Yok. **Yeni satırlar:** `GOLGE Satilamaz`; `golge.csv` kuralı `SATILAMAZ`.

### v1.24 (2026-12-10) — K2.5: veri tazeliği ve seans durumu izleme
- **Senaryo:** S2.8 (donmuş veri), S2.9 (tek hissede durdurma), S2.11 (18:00 arızası), S2.19, S2.4/S2.5 (toplama defteri).
- **Ne değişti** (hepsi yalnız log ve GOLGE):
  - **Global akış nabzı** (`AkisNabzi`, `SeansIci` başında): her turda `XU100` `Last` ve `THYAO` `TotalSize` (abonelikler
    zaten var). 60 sn ikisi de değişmezse bir kez `UYARI veri akisi donuk olabilir: XU100/THYAO 60 sn degismedi (son degisim
    HH:mm:ss)`, `_veriDonuk = true`; akış dönünce `veri akisi geri geldi: donukluk N sn surdu`. Nabız satırına
    `donuk sn toplam` (gün toplamı) ve `capraz defter` (son 10 dk) eklendi.
  - **Donukken gölge:** `BekleyeniUygula`'da `GOLGE VeriDonuk: X (id) donuk veriyle giris (son akis ...); fren olsaydi
    girilmezdi` + `golge.csv` `VERI_DONUK`. `SeansSonu`'nda kilitli kararların (`D+1 bekliyor`, `D+2 acilista sat`)
    notuna `" | 18:00 veri akisi donuktu"`. Karar dondurma yok (hakem kararı; sonraki oturum S3).
  - **Hisse düzeyi tazelik:** `KuyrukIzi` alış lotu ya da toplam adet değiştiğinde `h.SonDegisim`'i günceller; 18:00'de
    geceye kalan kilitli pozisyonun notuna, 15 dk'dan eskiyse `" | 18:00 kilit goruntusu N dk degismedi"`.
  - **Tek hissede boş defter:** `DefterOku` boş defterde `h.BosBas`'ı kurar, tutarlı okumada sıfırlar. Açık pozisyonu olan
    hissenin defteri 2 dk boşsa ve aynı turda başka hisseler okunuyorsa bir kez `UYARI X derinligi 2 dk bos (diger hisseler
    akiyor, ...): islem durdurulmus olabilir`.
  - **Çakışan defter sayacı:** `aF[0] >= sF[0]` ise sayaç; hisse başına günde ilk 3 olay `GOLGE CaprazDefter: X alis A >=
    satis S (toplama ya da yirtik goruntu)`. `DefterOk` **değiştirilmedi**.
  - **18:00 sistem arızası:** bugünkü dolmuş pozisyonların hepsinde derinlik bilinmiyorsa (en az 1) `UYARI 18:00 karari
    derinlik verisi olmadan verildi (n/n bilinmiyor; veri akisi donuk/akiyor)`.
- **Kategori:** izleme / sağlamlık.
- **Davranış değişikliği:** Yok (yalnız log; `pozisyonlar.csv` `not` metni uzayabilir).
- **Yeni parametre:** Yok. **Yeni satırlar:** `UYARI veri akisi donuk olabilir`, `veri akisi geri geldi`, `GOLGE VeriDonuk`,
  `UYARI X derinligi 2 dk bos`, `GOLGE CaprazDefter`, `UYARI 18:00 karari derinlik verisi olmadan verildi`; `golge.csv`
  kuralı `VERI_DONUK`.

### v1.25 (2026-12-10) — K2.6: tek örnek kilidi, parametre satırı, aralık kontrolü
- **Senaryo:** S2.13 (çift çalışma, yanlış parametre); Savunucunun a1, a2 önerileri.
- **Ne değişti:**
  - **Örnek kilidi** `C:\TavanData\robot\calisiyor.lock`, içerik `ornek;pid;makine;baslangic;son_nabiz`
    (`Guid.NewGuid().ToString("N")`, `System.Diagnostics.Process.GetCurrentProcess().Id`, `Environment.MachineName`).
    İlk `OnTimer` turunda `GunKontrol`'den önce bakılır. Dosya yoksa, bizimse ya da `son_nabiz` 120 sn'den eskiyse kilit
    yazılır. Başka örneğin taze kilidi varsa örnek **pasif**: `GunKontrol` ve bütün adımlar atlanır, hiçbir pozisyon ya da
    gün dosyasına yazılmaz, dakikada bir `robot\olaylar.txt`'ye ve `Debug`'a `IKINCI ORNEK: pasif (calisan ornek ..., son
    nabiz ...)`. Pasif örnek 30 sn'de bir yeniden bakar, kilit 120 sn'den eskiyse devralır ("kilit devralindi") ve gün
    dosyalarını yeniden okur. Aktif örnek `son_nabiz`'i 30 sn'de bir günceller (seans dışında ve hafta sonu da).
  - **`OnStopped`:** pasif örnek `PozisyonlariYaz` çağırmaz; aktif örnek yazar ve kilidi yalnız kendisine aitse siler.
  - **Parametre satırı:** `OnInit`'te bütün parametreler tek satırda `_initMesaj`'a (gün klasörüne de gider). Kodda
    varsayılan tablosu (`ParametreKontrol`); farklı her değer için `UYARI parametre varsayilandan farkli: X=… (varsayilan …)`
    hem `Olay` hem `Debug` ile; gün klasörüne de yazılır.
  - **Aralık kontrolü:** `PozisyonTL` 1.000-100.000, `GunlukMaks` 0-12, `AcikMaks` 0-20, `PuanKuyrukYuzde` 50-99,
    `PuanErkenYuzde` 40-99, `FelaketStopYuzde` 0-30, mod parametreleri (`RiskModu`, `KapanisTavanKontrol`,
    `AyniHisseAcikkenGiris`, `ErimeCikisModu`, `IptalModu`; sonraki sürümlerde eklenenler de) 0-1. Dışındaysa
    `_paramHata`: `BekleyeniUygula` DUR gibi `sinyal: parametre hatasi (X=…), girilmedi`; başlangıçta `Debug` ile büyük
    uyarı. Çıkışlar etkilenmez.
  - **Hazırlık yok uyarısı** ekrana da (`Debug`, dosya yolu ile).
- **Hakem tasarımından farklar / ekler:** (1) Kilit dosyası her bakışta kısa süreli `FileShare.None` ile açılıp aynı
  açılışta okunup yazılır; iki örnek aynı anda başlasa bile kontrol + yazma tek adım olduğu için "yaz, sonra geri oku"
  adımı gerekmedi. (2) Kilit dosyası 20 denemede (~10 sn) açılamazsa (izin/disk sorunu) robot kilitsiz devam eder ve
  uyarır (robotun hiç çalışmaması daha kötü). (3) Aktif örnek nabız yazarken kilidin başka örneğe geçtiğini görürse (kendi
  nabzı 120 sn eskimişken devralınmış) pasife geçer, iki örnek aynı anda yazmaz. (4) `OnStopped`, pozisyonlar daha hiç
  okunmamışsa (`_gun` boş: ilk turdan önce durdurma) `pozisyonlar.csv`'yi boş listeyle ezmez. Bu v1.19'da da var olan
  gizli bir veri kaybı yoluydu. (5) `Debug` timer'dan `EkranaYaz` sarmalayıcısıyla (try) çağrılır; Matriks'te timer'dan
  `Debug` daha önce kullanılmamıştı.
- **Bilinen bedel:** Matriks çöküp 2 dk içinde yeniden açılırsa yeni örnek en fazla 2 dk pasif bekler (09:48-09:52
  arasında olursa `TabanAl` kaçabilir; izi olaylarda görünür).
- **Hakem önerisi (elle test):** aynı strateji iki kez başlatılır; ikinci örneğin `IKINCI ORNEK` yazdığı ve
  `pozisyonlar.csv`'ye yazmadığı görülür.
- **Kategori:** sağlamlık.
- **Davranış değişikliği:** Normal günde yok (tek örnek, geçerli parametreler). Yeni dosya: `robot\calisiyor.lock`.
- **Yeni parametre:** Yok.

### v1.26 (2026-12-10) — K2.7: pozisyon dosyasında satır düzeyi sağlamlık ve süreklilik kontrolü
- **Senaryo:** S2.17 (pozisyon dosyası bozulması); Faz 2'de S2.6'nın yetim pozisyonu.
- **Ne değişti:**
  - `PozisyonlariOku`: her satır kendi `try`'ında; kısa satır (`< 17` alan) ve hatalı satır (sayı okunamadı) ayrı sayılır,
    döngü hiçbir satırda kesilmez (önceden bozuk sayılı bir satır sonraki bütün satırları düşürüyordu). Boş satırlar
    sayılmadan atlanır.
  - `KurtarmaYolu(yol, baslik, out bozuk)`: asıl dosya var ama ilk satırı başlık değilse (boş ya da bozuk dosya) bozuk
    sayılır ve `.tmp` / `.bak` başlık kontrolüyle denenir. Kurtarılacak dosya yoksa bozuk asıl dosya yine satır satır
    okunur (ilk satır başlık değilse veri sayılır). Aynı kural `kuyruk_durumu.csv` için `KuyrukBaslik` ile.
  - Bir satır bile atlandıysa ya da başlık bozuksa asıl dosya, yeniden yazılmadan önce
    `robot\pozisyonlar_bozuk_<yyyyMMdd_HHmmss>.csv` olarak kopyalanır; `UYARI pozisyonlar.csv: N satir okunamadi (kisa a,
    hatali b)[, baslik bozuk]; kopya ...` hem `Olay` hem `Debug`.
  - `KapanisOku` sonunda günlük yedek `robot\yedek\pozisyonlar_<gün>.csv` (aynı sütunlar).
  - **Süreklilik:** `KapanisOku` sonunda ve `OnStopped`'ta (aktif örnek, pozisyonlar okunmuşsa) `robot\son_durum.txt`
    (`id;cikis_tarih`, açık pozisyonlarda tarih boş). `GunKontrol` → `PozisyonlariOku` sonrasında okunur; kapanışı 10
    günden eski kimlikler hariç, listede olup bellekte olmayan kimlik varsa `UYARI: dun kayitli X kimligi bugun okunamadi`
    (en fazla 20 satır) + `UYARI VERI KAYBI ...` (Debug da) ve yeni giriş durur
    (`sinyal: veri kaybi (...), girilmedi`). Ali dosyayı düzeltip yeniden başlatınca kontrol yeniden yapılır; kayıp kabul
    edilecekse `son_durum.txt` silinir.
  - `DosyaYaz`: `.tmp` dosyası `FileStream` ile yazılıp `Flush(true)` ile diske boşaltılır, sonra `File.Replace` (mevcut).
- **Hakem tasarımına ek:** Veri kaybı tespit edilmişse `son_durum.txt` yeniden **yazılmaz** (yazılsaydı eksik liste
  kaydedilir ve bir sonraki başlatmada kontrol geçerdi).
- **Kategori:** kalıcılık / sağlamlık.
- **Davranış değişikliği:** Normal günde yok. Yeni dosyalar: `robot\yedek\pozisyonlar_<gün>.csv`, `robot\son_durum.txt`
  (+ `.bak`), bozulmada `robot\pozisyonlar_bozuk_*.csv`. Yeni giriş yalnız veri kaybında durur. `pozisyonlar.csv` biçimi
  aynı; eski dosyalar okunur (ilk kurulumda `son_durum.txt` yok, kontrol atlanır).
- **Yeni parametre:** Yok.

### v1.27 (2026-12-10) — K2.8: girdi ve emir anı doğrulama logları
- **Senaryo:** S2.16 (hazırlık yok / bozuk), S2.14 (tavan farkı), S2.10 (emir anında duvar).
- **Ne değişti:**
  - **Hazırlık doğrulama** (`HazirlikYukle` sonu, kendi `try`'ında): hazırlıkta bulunmayan özellik sayısı ve adları,
    başlıktan kısa olduğu için atlanan satır sayısı, NaN oranı %20'yi aşan özellikler. Tek `Hazirlik kontrol:` satırı;
    sorun varsa `UYARI` önekiyle ve `Debug` ile.
  - **Aday dağılımı** (`PuanGenel` sonu): `Puan dagilimi: aday N (kuyruk k, erken e), puanlanan P, puan_degme ort x, en
    buyuk y, tavan farki T hisse`.
  - **Gölge hazırlık freni** (günde bir kez, `PuanGenel` sonunda): eksik özellik > 0, NaN oranı %50'yi aşan özellik > 2
    ya da aday > 35 ise `GOLGE HazirlikKontrol: bugun giris olmazdi (neden)` + `golge.csv` `HAZIRLIK` (id yok; gün ile
    birleştirilir). Eşikler hakem tablosundaki gibi kod içinde; parametre kararı sonraki oturum.
  - **Tavan farkı** (`TavanBazBelirle`): `LimitUp` ile hazırlık tavanı yarım adımdan fazla farklıysa hisse başına bir kez
    `UYARI tavan farki X: Matriks …, hazirlik …` (günde en fazla 20 satır, sayı dağılım satırında). Kullanılan değer aynı
    (`LimitUp`).
  - **Emir anı duvar gölgesi** (`BekleyeniUygula` erken dalı, süpürmeden önce bu turun `h.Duvar`'ı ve uzaklığı):
    `DuvarMinKat > 0 && duvar < DuvarMinKat × emir` ya da uzaklık > `ErkenUzaklikBinde` ise `GOLGE UyumEmirAni: X (id) duvar
    tur arasinda eridi (...) / uzaklik %u > %l; gercek emirde gonderilmezdi` + `golge.csv` `UYUM_EMIR_ANI`. `Kilitledik`
    pozisyonlarda aynı satıra "emrimiz duvarin tamamini aldi (Kilitledik)" eklenir.
- **Hakem tasarımından fark:** Açılışa bağlı 5 özellik (`hazirlik_<t>_bilgi.txt` `acilisa_bagli`: acilis, acilis_mesafe,
  m_acilis_tavan, m_xu100_acilis, m_xutum_acilis) eksik/NaN sayımından hariç. Hazırlıkta bu sütunlar her gün %100 boş
  (8, 10, 11 Ara dosyalarıyla doğrulandı; robot 10:00'da doldurur); sayılsalardı gölge fren her gün tetiklenirdi.
- **Kategori:** izleme / gölge (log).
- **Davranış değişikliği:** Yok.
- **Yeni parametre:** Yok. **Yeni satırlar:** `Hazirlik kontrol`, `Puan dagilimi`, `GOLGE HazirlikKontrol`,
  `UYARI tavan farki`, `GOLGE UyumEmirAni`; `golge.csv` kuralları `HAZIRLIK`, `UYUM_EMIR_ANI`.

### v1.28 (2026-12-10) — K2.9: yalnız yeni giriş freni (gölge)
- **Senaryo:** S2.4 (sistemik şok; S2.3'ün gece birikimi de dolaylı).
- **Ne değişti:**
  - Yeni `GirisFreniBak` (`SeansIci` sonunda 20 turda bir, `GunlukZararBak` ile aynı yerde, kendi `try`'ında): (i) günlük
    zarar `GunKZ() ≤ −GunlukZararLimitTL`, (iii) endeks `XU100 Last / xu100_onceki_kapanis − 1 ≤ −EndeksFrenBinde/1000`.
    İlk tetikte `_frenNeden` günün geri kalanı için kurulur ve bir kez `GOLGE GirisFreni basladi: neden …, XU100 %x` yazılır.
    Hazırlıkta önceki kapanış yoksa bir kez "endeks freni kullanilamiyor".
  - `BekleyeniUygula`: (ii) maruziyet emir anında (`AcikMaruziyet() + lot × tavan > ToplamMaruziyetMaksTL`). Mod 1:
    `X sinyal: giris freni (neden), girilmedi`, `BugunGirdi = true`. Mod 0: giriş yapılır, **pozisyon kimliğiyle**
    `GOLGE GirisFreni: X (id) girildi; GirisFreniModu=1 olsaydi girilmezdi (neden)` + `golge.csv` `GIRIS_FRENI`. Mevcut
    `GOLGE Maruziyet` ve `GOLGE GunlukZarar` satırları kaldı.
  - Yeni parametreler K2.6 varsayılan tablosunda (`GirisFreniModu` 0-1 aralık kontrolü).
- **Yorum (hakem metni "Mod 1 ise ya da RiskModu == 1 ise"):** `RiskModu = 1` (i) ve (ii)'yi zaten mevcut kodla
  uyguluyor (`_zararDur`, maruziyet dalı); bu sürüm `RiskModu = 1`'e endeks frenini **eklemedi**, böylece `RiskModu`
  davranışı v1.19 ile aynı kaldı ("mevcut davranış korunur"). Endeks freni yalnız `GirisFreniModu = 1` ile uygulanır.
  `GirisFreniModu` çıkış yaptırmaz; felaket stopu `RiskModu`'nda ayrı.
- **Kategori:** gölge parametre (Faz 2 öncesi açılması önerilir).
- **Davranış değişikliği:** Yok (mod 0).
- **Yeni parametreler:** `GirisFreniModu = 0`, `EndeksFrenBinde = 25` (−%2,5).
- **Yeni satırlar:** `GOLGE GirisFreni basladi`, `GOLGE GirisFreni`, `Giris freni: endeks freni kullanilamiyor`;
  `golge.csv` kuralı `GIRIS_FRENI`.

### v1.29 (2026-12-10) — K2.10: kuyruk girişi gölgeleri (en az kilit süresi, açılış bölgesi) ve toplu iptal izi
- **Senaryo:** S2.7 (sahte kilit, toplu iptal; S2.2 ile bağlantılı).
- **Ne değişti:**
  - **Uygulama dalı** (`SinyalBak` kuyruk dalı, `OnayTur` kontrolünden sonra; `KilitSayac` mantığı aynı):
    `MinKilitSn > 0` ve kilit (`h.KilitBas`, v1.20) bu kadar saniye sürmediyse bekle; `KuyrukAcilisSaniye > 0` ve
    `tr < 10:00:00 + N sn` ise bekle. İkisi de varsayılan 0.
  - **Gölge (parametreler 0 iken, kod sabitleri `GolgeMinKilitSn = 60`, `GolgeKuyrukAcilisSn = 30`):**
    - Girişte `golge.csv` `MIN_KILIT` TETIK (id ile; `kilit_sn = tr − KilitBas`) + `GOLGE MinKilit: X (id) giriste kilit N
      sn; ...`. Giriş 10:00:30'dan önceyse ayrıca `KUYRUK_ACILIS` TETIK + `GOLGE KuyrukAcilis: ...`.
    - Takip (`KuyrukIzi` sonunda, yalnız izlenen kayıt varken): kilit referansı doldurmadan biterse
      `GOLGE MinKilit: X (id) kilit N sn surdu, MinKilitSn=60 olsaydi girilmezdi` + ARA; kilit 60 sn'ye ulaşırsa bir kez
      `GOLGE MinKilit: X (id) kilit 60 sn surdu; MinKilitSn=60 ile giris onde A lot ile olurdu (gercek giris onde O)` + ARA.
      Açılış bölgesi için aynısı 10:00:30 sınırıyla.
    - Sonuç: aynı gün `Kapat` içinde SONUC; "girilmezdi" grubunda `fark_tl = −(cikis × dolan − tutar)` (pozitif = kural
      kazandırırdı), engellemeyen grupta boş. Geceye kalanlar `golge_degerlendir.py` ile id üzerinden.
  - **Toplu iptal izi:** kilitli turda `KuyrukIlerlet`'in iptal tanımı (`onceki kuyruk − simdiki − islem`) hisse
    düzeyinde son 10 sn'lik listeye eklenir. Toplam, 10 sn önceki kuyruğun %50'sini geçerse kuyruktaki emir başına bir kez
    `UYARI toplu iptal: X (id) son 10 sn'de I lot iptal (kuyrugun %p'i, 10 sn once K), onde O`. Yalnız log (Faz 2 iptal
    tetiği adayı).
- **Hakem tasarımından fark:** Toplu iptal toplamı `KuyrukIlerlet`'in pozisyon döngüsünün içinde değil, `KuyrukIzi`'de aynı
  formülle hisse düzeyinde hesaplanır; böylece dolum aritmetiğine hiç dokunulmadı ve emir sayısından bağımsız tek
  toplam tutuldu. Giriş anında kilit zaten bitmişse (sinyal ile emir arasında bozulma) kayıt girişte çözülür
  ("giriste kilit bitmisti").
- **Kategori:** gölge parametre + izleme.
- **Davranış değişikliği:** Yok (iki parametre 0).
- **Yeni parametreler:** `MinKilitSn = 0`, `KuyrukAcilisSaniye = 0` (K2.6 varsayılan tablosunda).
- **Yeni satırlar:** `GOLGE MinKilit`, `GOLGE KuyrukAcilis`, `UYARI toplu iptal`; `golge.csv` kuralları `MIN_KILIT`,
  `KUYRUK_ACILIS` (TETIK, ARA, SONUC).
- **Robot dışı (R1): `robot/golge_degerlendir.py`.** Gün klasörlerindeki `golge.csv`'leri okur (varsayılan
  `/mnt/project-files/robot/canli/`, klasör argümanla), `pozisyonlar.csv` ile id üzerinden birleştirir (gün
  klasörlerindeki kopyalardan en sonuncusu ya da `--pozisyonlar`). Kural başına: tetik sayısı, `yetisir = 1` oranı,
  18:00'de kilitli (yanlış alarm adayı) oranı, sonuçlanan tetik, "gölge kural açık olsaydı" TL farkı (maliyetsiz, pozitif =
  kural kazandırırdı; IPTAL için robotun `fark_tl`'sinin işareti çevrilir; D+1 sonuçları `cikis_fiyat`'tan), yalnız
  `yetisir = 1` toplamı, en büyük tek katkı ve payı. `--detay` ile tetik başına CSV, `--bas/--son` ile tarih aralığı.
  Sahte örnek veriyle (/tmp, 2 gün, 16 satır, 7 pozisyon) elle hesaplanan değerlerle aynı sonucu verdi.
- **Derleme notu (v1.25 kodunda, bu commit'te):** örnek kilidi okuma/yazmasında `Encoding.UTF8` yerine dosyada zaten
  kullanılan `new UTF8Encoding(false)` (yeni tip adı yok).

### v1.30 (2026-12-10) — Hakem denetimi (oturum 02 RAPOR.md)
- **Ne değişti** (yalnız tek örnek kilidi, `OnStopped` ve süreklilik kontrolü; alım-satım kodu aynı):
  - **Kilit sahibinin süreci kapanmışsa beklenmez.** `KilitDene`: kilit taze görünse bile, kilidi yazan süreç aynı makinede
    ve bizden farklı bir pid ise ve bu pid ile çalışan süreç yoksa (`Process.GetProcessById` → `ArgumentException`), kilit
    hemen devralınır (`[sureci kapanmis]` notuyla). Önceden Matriks çöküp hemen yeniden açılınca yeni örnek 2 dk pasif
    kalıyor, 09:48-09:52 arasındaysa `TabanAl` kaçabiliyordu. Emin olunamayan her durumda (izin, hata, aynı pid) eski
    120 sn kuralı geçerli. Aynı Matriks içinde iki kez başlatılan strateji aynı pid'dir, bu yolla devralınmaz.
  - **`OnStopped`'tan sonra gelen tur kilidi yeniden oluşturmaz.** `OnStopped` başında `_durduruldu` (volatile) kurulur;
    `OrnekKilidi` bu bayrak varken kilit dosyasına dokunmaz. Önceden `OnStopped` kilidi sildikten sonra Matriks bir tur daha
    çağırırsa durmuş örnek kilidi yeniden yazar, bir sonraki başlatma 2 dk "IKINCI ORNEK" diye beklerdi. Tur engellenmez
    (v1.19 davranışı); Matriks nesneyi `OnInit` ile yeniden başlatırsa bayrak ve kilit durumu `OnInit`'te sıfırlanır.
  - **`OnStopped` yazma şartı:** `!_pasif && _gun dolu` (önceden ayrıca `_kilitBizde`). Kilit adımı istisna verse bile
    çalışmış aktif örnek pozisyonları diske yazar.
  - **`SurekliKontrol`:** `son_durum.txt` 10 günden eskiyse (robot uzun süre çalışmadı ya da arada eski sürüm çalıştı)
    karşılaştırma yapılmaz, bir satır yazılır. O tarihte açık olup sonra kapanan pozisyonlar 10 gün sonra dosyadan normal
    yolla düştüğü için yanlış "VERI KAYBI" ve yeni giriş durması olurdu. 10 günden yeni dosyada bu mümkün değildir
    (kapanış tarihi ≥ dosya tarihi).
- **Denetimde bakılan ve değişmeyenler:** emir çağrısı yok; dört CSV başlığı aynı; yeni `using` yok; C# 8 sözdizimi yok;
  bütün yeni `[Parameter]`'lar varsayılan tablosunda; mod parametreleri 0 iken giriş/çıkış/dolum kararları v1.19 ile aynı
  (yalnız açıklama/neden/not metinleri uzar). Ayrıntı: `oturum_02/RAPOR.md`.
- **Kategori:** sağlamlık (hakem düzeltmesi).
- **Davranış değişikliği:** Normal günde yok. Matriks çöküp yeniden açılınca bekleme yok; 10 günden eski `son_durum.txt`
  yeni girişi durdurmaz.

## Oturum dışı (Ali'nin isteği, 13 Ara)

### v1.31 (2026-12-13) — Gölge: yalnız erken aday hissede kuyruk girişi (KUYRUK_ALT)
- **Neden:** İlk hafta analizi (`robot/analiz/hafta1_RAPOR.md`): HEDEF (8 Ara) ve SARAE (7 Ara) yalnız erken adaydı
  (puan_degme < 0,75), erken sinyal oluşmadan tavana kilitlendi ve kaçtı (D+1 +%10 / +%4,3). Geçmiş testte (Ek 3)
  puan_degme 0,70-0,75 ve puan_yak1 ≥ 0,60 grubu tavandan girişte +%1,86 (393 olay, 5 yılın hepsi pozitif), ama
  dolum yarıya inince başa baş. Ali gölge olarak bugünden eklenmesini istedi.
- **Ne değişti:**
  - Yeni parametreler `KuyrukErkenAltModu = 0`, `KuyrukErkenAltYuzde = 70` (parametre satırında, aralık 0-1 / 50-99).
  - `Puanla`: `h.KuyrukAlt = Erken && !Kuyruk && puan_degme >= KuyrukErkenAltYuzde/100`. Mod 1 ise `h.Kuyruk = true`.
  - `SinyalBak` (mod 0): böyle bir hisse `OnayTur` ile onaylı kilide girince bir kez `GOLGE KuyrukErkenAlt` satırı ve
    golge.csv `KUYRUK_ALT TETIK` (golge_fiyat = tavan, golge_lot = PozisyonTL / tavan, açıklamada öndeki lot).
  - `SeansSonu`: bu hisseler için `KUYRUK_ALT SONUC_1800` ("18:00 kilitli: geceye kalirdi" / "kilitli degil: kapanista
    satilirdi", gercek_fiyat = 18:00 son fiyat).
  - `golge_degerlendir.py`: KUYRUK_ALT sonucu tam dolum varsayımıyla: kilitliyse (ertesi günün puanlar.csv açılışı − tavan) × lot,
    değilse (18:00 son − tavan) × lot. Kimliksiz gölge satırları artık sembolle ayrılıyor (aynı gün birden çok hisse).
- **Kategori:** gölge parametre. **Davranış değişikliği:** yok (mod 0).

### v1.32 (2026-12-25) — Emir anı uyum/uzaklık kontrolü (UyumEmirAniModu), Faz 2 yer tutucusu
- **Neden:** Ali robotun son hâlini 25 Ara akşamı kesinleştirmek istedi (`robot/analiz/son_surum/RAPOR.md`). 14-24 Ara
  canlı sanal günlerde `UYUM_EMIR_ANI` gölgesi 4 kez tetiklendi (SDTTR, LYDHO, IZFAS, POLHO), dördü de zararlı
  (toplam ~13,7 bin TL). Üçünde sinyalden bir tur sonra fiyat tavandan %1'den fazla uzaklaşmıştı; gerçek emirde zaten gönderilmezdi.
- **Ne değişti:**
  - Yeni parametre `UyumEmirAniModu = 0` (aralık 0-1). 1 ise `BekleyeniUygula`'da erken giriş, emir anında `UyumEmirAni`
    (duvar erimesi / uzaklık) ya da süpürme duvarın tamamını alacaksa yapılmaz; `BugunGirdi` kurulmaz, sonraki sinyaller beklenir.
    0 ise v1.27 gölge davranışı aynen sürer.
  - Yeni parametre `GercekEmirModu = 0` (aralık 0-0): yer tutucu. Bu sürümde emir gönderen kod yok; 0 dışı değer parametre hatası.
- **Kategori:** gölge parametre + yer tutucu. **Davranış değişikliği:** yok (varsayılanlarla). Açma kararı Ali'nin.
