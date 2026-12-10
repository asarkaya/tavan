# Oturum 01: Savunucu yanıtı (TavanRobot v1.2 → v1.17)

Eleştiri: `oturum_01/elestiri.md`. Her eleştiri kod ve veriyle yeniden kontrol edildi. Kabul edilen ya da kısmen kabul
edilen her eleştiri ayrı bir sürüm ve commit oldu (ayrıntı: `tartisma/DEGISIKLIK_GUNLUGU.md`). Strateji kararı
niteliğindeki her şey **gölge parametre** olarak eklendi: varsayılan değer eski davranışı korur, tetiklenseydi ne
olacağı `olaylar.txt`'ye `GOLGE …` satırıyla yazılır. Emir gönderen kod yok. Yeni `using` yok. `pozisyonlar.csv`,
`sanal_emirler.csv`, `puanlar.csv` ve hazırlık dosyalarının sütunları değişmedi.

Bu ortamda C# derleyicisi yok (dotnet kurulumu bu oturumda izinli değildi). Değişiklikler elle tekrar okundu ve
parantez dengesi betikle denetlendi. Yalnız mevcut kodda, TavanKayit.cs'de ya da .NET'te bulunan API'ler kullanıldı.
Yeni kullanılanlar: `System.Diagnostics.Stopwatch` (TavanKayit.cs'de çalışıyor), `System.Threading.Thread.Sleep` ve
`Interlocked.Increment` (tam adla), `File.Replace`, `File.ReadLines`, `TimeSpan.TryParse(string, IFormatProvider, out)`.
Yeni Matriks API'si kullanılmadı.

## Özet

| Eleştiri | Karar | Sürüm | Kategori |
|---|---|---|---|
| E1.1 Eşzamanlılık / sahte kilit | Kabul | v1.3 | hata düzeltme + sağlamlık + gölge (`OnayTur`) |
| E1.2 Gün içi yeniden başlatma | Kabul | v1.4 | hata düzeltme + kalıcılık |
| E1.3 Erken bacak açılış bölgesi | Kısmen kabul | v1.5 | gölge (`ErkenAcilisSaniye`) + loglama |
| E1.4 Puan uyumu referansı | Kabul | v1.6 | değerlendirme düzeltmesi (+ robot dışı öneri) |
| E1.5 Risk katmanı | Kısmen kabul | v1.7 | gölge (`RiskModu` ve eşikler) + DUR dosyası |
| E1.6 18:00 kararı / kapanış | Kısmen kabul | v1.8 | sağlamlık + gölge (`KapanisTavanKontrol`) |
| E1.7 Aynı hissede churn | Kısmen kabul | v1.9 | gölge (`AyniHisseAcikkenGiris`) + KURALLAR |
| E1.8 Kuyruk dolum modeli | Kısmen kabul | v1.10 | loglama + gölge kötümser model |
| E1.9 İstisna yayılımı | Kabul | v1.11 | sağlamlık |
| E1.10 Defter bütünlüğü | Kısmen kabul | v1.12 | hata düzeltme (+ robot dışı öneri) |
| E1.11 KURALLAR dışı kural / sayım | Kısmen kabul | v1.13 | KURALLAR uyumu (+ robot dışı öneri) |
| E1.12 Yarım gün / takvim | Kısmen kabul | v1.14 | sağlamlık |
| E1.13 Gözlemlenebilirlik | Kabul | v1.15 | loglama |
| E1.14 Kalıcılık / saat | Kısmen kabul | v1.16 | kalıcılık + sağlamlık |
| E1.15 Açılış tespiti | Kısmen kabul | v1.17 | KURALLAR uyumu + loglama + gölge |

Hiçbir eleştiri tamamen reddedilmedi. Reddedilen alt maddeler aşağıda gerekçesiyle yazılı.

---

### E1.1: v1.2 eşzamanlılık düzeltmesi eksik: hata artık sessiz, kopya alınamayınca defter "kilitli" sayılıyor
- **Karar:** Kabul.
- **Doğrulama:** v1.2 `DefterOku` kod yolu okundu: `Kopya(d.AskRows)` `null` dönünce `satislar != null` bloğu atlanıyor, `satisBos = true` kalıyor ve `Kilit = alisF >= Tavan` oluyor. Hata doğru. `Enumerable.ToArray` `ICollection<T>.CopyTo` kullanır; `List<T>.CopyTo` `Array.Copy` yapar ve sürüm kontrolü yoktur. Yırtık kopyanın sessiz olacağı da doğru. v1.1 yığın izi (8 Ara 12:36, 9 Ara 14:16) `List`1.Enumerator` gösteriyor; TavanKayit.cs `IList<MarketDepthRow>` olarak kullanıyor. Tek görüntüyle karar konusunda 9 Ara EGEPO örneği var: 10:00:05'te kuyruğa girdi, 16 sn sonra "kilit bozulurken" doldu (hisse o gün gerçekten bozuldu ve kapanış 3,63 < 3,89, yani bu örnekte karar doğru olabilir).
- **Gerekçe:** Okuma hatasının kilit sayılması açık bir hata. Görüntü doğrulaması ve satır başına tek okuma maliyetsiz. "İki ardışık görüntü" şartı ise akşam simülatörünün tick tanımından ayrışır ve girişleri geciktirir. Bu bir strateji/ölçüm kararı olduğu için parametre oldu.
- **Yapılan değişiklik (v1.3):** `DefterOku` yeniden yazıldı. Kopya `null` olursa `DefterOk=false`. Yeni `KademeDogrula` null satırı, fiyat ≤ 0'ı ve sıra bozukluğunu yakalar, `Price`/`Size` satır başına bir kez okunur. Erken süpürme aynı turun doğrulanmış satış görüntüsünü kullanır (önce yeniden okuyordu ve `null` gelince emrin tamamı kuyruğa düşüyordu). Kopya hatası, yırtık defter ve şüpheli kilit sayaçları nabızda. Gölge `OnayTur` (varsayılan 1): 1 iken her tek-görüntü kararından sonra "GOLGE OnayTur … teyit edildi / EDİLMEDİ" satırı.
- **Kategori:** hata düzeltme + sağlamlık + loglama; `OnayTur` gölge parametre.

### E1.2: Gün içi yeniden başlatma pozisyonları bozuyor
- **Karar:** Kabul.
- **Doğrulama:** `Poz.EmirKalan/Onumuzde/Kilitledik` dosyaya yazılmıyordu. Okumada 0 kalıyor ve `KuyrukIlerlet` filtresi (`EmirKalan > 0`) emri bir daha işlemiyordu. `HazirlikYukle` yalnız 10:00'dan önce, `AcilislariBelirle` yalnız 10:00-10:15 arasında çağrılıyordu. 10:15 sonrası başlatmada `_piyasaAcik` hiç `true` olmuyordu, `SeansIci`/`Satis1030`/`SeansSonu`/`KapanisOku` çalışmıyordu. "D+1 bekliyor" ertesi gün bayat sayılmadığı için D+2 açılışı D+1 gibi işlenebiliyordu. Üçü de doğru.
- **Gerekçe:** Kalıcılık ve kesintiden sonra doğru devam etmek hata düzeltmesidir. Gün içi başlatmada açılış fiyatını `Open` alanından almak, çalıştığı doğrulanmamış bir Matriks alanına dayanır. Bunun yerine D+1 kararı verilmiyor; pozisyon 18:00'de açıkça "D+1 kararı verilemedi" diye kapanıyor (eleştirmenin "karar_yok" seçeneği).
- **Yapılan değişiklik (v1.4):** Yeni `kuyruk_durumu.csv` (`id;emir_kalan;onumuzde;kilitledik`, v1.10'da sonuna 3 sütun eklendi). `pozisyonlar.csv` aynı kaldı. Eski dosyayla geriye uyum: kalan lot = `lot − dolan`, kuyruk sırası ilk kilitli turda "kuyruğun sonu" olarak belirlenir. Hazırlık saatten bağımsız yükleniyor. 10:15 sonrası başlatma "geç başlatma" dalına giriyor: pozisyon takibi, 10:30 satışı ("GEC" notuyla), 18:00 kararı ve kapanış okuması çalışıyor. D+1 bayatlığı hazırlıktaki `egitim_sonu` (önceki işlem günü) ile kontrol ediliyor: D+1 günü robot hiç çalışmadıysa pozisyon "D+1 günü kaçırıldı" diye açılışta satılıyor.
- **Kategori:** hata düzeltme + kalıcılık.

### E1.3: Erken bacak simülatörün göremediği bir bölgede işlem açıyor
- **Karar:** Kısmen kabul.
- **Doğrulama:** 7 Ara UFUK: sinyal 10:00:31, `Gecmis` ilk kaydı 10:00:00'daki son fiyat (açılış 111,7). (117,0 − 111,7) / 118,1 = %4,49, logdaki `hiz %4.49` ile aynı. Uzaklık %0,93 → Son ≈ 117,0. TavanKayit.cs'de kayıt eşiği `TavanaUzaklikYuzde`, tarama ~5 sn'de bir (satır 145, 183); açılış 111,7 tavanın %5,4 altında olduğu için simülatörde 30 sn önceki tick yok. Sonuç −8.231 TL (pozisyonlar.csv: 116,0 alış, 96,7 satış). Bulgu doğru.
- **Gerekçe:** Sinyal, yazılı kurala ("son 30 sn'de ≥ %0,3 yükseliş") teknik olarak uyuyor; bu bir kod hatası değil, **kanıtın kapsamadığı bölge** sorunu. Bölgeyi kapatmak sonuçları değiştiren bir strateji kararı, Ali'nin kararı. Tek olaydan (UFUK) kural çıkarmak da aşırı uyum riski taşır.
- **Yapılan değişiklik (v1.5):** Gölge `ErkenAcilisSaniye` (varsayılan 0): > 0 olursa "önceki fiyat" en erken 10:00:00 + N sn'de alınmış olmalı. "GOLGE ErkenAcilis" (önceki fiyat açılış seansı fiyatı) ve "GOLGE Kapsam" (önceki fiyat tavanın %5'inden uzak: simülatör göremez) satırları; aynı etiketler pozisyonun `not` alanına da yazılıyor. Yeni `giris_defter.csv`: SINYAL ve UYGULA anında son, önceki fiyat ve zamanı, en iyi alış, ilk 5 satış kademesi (Son 117,0 ile süpürme ortalaması 116,0 arasındaki fark bundan sonra ayırt edilebilecek).
- **Kategori:** gölge parametre + loglama.

### E1.4: "Puan uyumu" yanlış referansa göre ölçülüyor
- **Karar:** Kabul.
- **Doğrulama:** Bağımsız yeniden hesap (`hazirlik.agac_tahmin`, hazırlık + canlı açılış + logdaki piyasa geneli). 9 Ara: robotun modeliyle canlı fark ortalama 0,00003; bulutla fark 0,0213 (>0,02 olan 296). Aynı özellikler `model_degme_2026-12-10` ile bulutu 0,0062 farkla (>0,02 olan 2) yeniden üretiyor. Bulut puanı puanlanan günü eğitimde içeren modelden geliyor. Eleştirmenin rakamları birebir tuttu.
- **Gerekçe:** Robot doğru; ölçüm yanlış referans kullanıyordu. Kâğıt robot ve simülatördeki ileriye bakma robot dışında.
- **Yapılan değişiklik (v1.6):** `canli_karsilastir.py`: yeni `--hazirlik` seçeneği. Canlı puan, robotun kendi hazırlık modeliyle yeniden hesaplanan referansla karşılaştırılıyor; bulut karşılaştırması "bilgi amaçlı" başlığıyla kaldı. Deneme: 8 Ara 0,00002 / 9 Ara 0,00003. Robot 10:00'da "Puan genel: m_acilis_tavan=…; m_xu100_acilis=…; m_xutum_acilis=…" satırını tam hassasiyetle yazıyor.
- **Kategori:** değerlendirme düzeltmesi + loglama.
- **Robot dışı öneri:** (1) Akşam görevinde bulut puanı (`puanla.py`) eğitim sonu D−1 ile üretilmeli, ya da kâğıt robot ve simülatörün `--puan-csv` filtresi robotun `model_*_<gün>.csv` modelinden beslenmeli. 7-9 Ara kâğıt sonuçları D−1 puanlarıyla yeniden çalıştırılmalı. (2) Akşam görevi `canli_karsilastir.py`'yi `--hazirlik <hazırlık klasörü>` ile çağırmalı. (3) Model kararsızlığı (ağaç sayısı 114 → 83 → 189) için sabit `random_state`/ağaç sayısı ya da birkaç günlük ortalama düşünülmeli.

### E1.5: Risk katmanı yok
- **Karar:** Kısmen kabul (eksiklik doğru; eşikler kanıtsız olduğu için yalnız gölgede).
- **Doğrulama:** Gün içi tek risk kontrolü giriş sayısı/açık sayısı. UFUK −%16,6 gün içinde hiçbir kontrolle karşılaşmadı. 9 Ara akşamı 7 pozisyon (~348.000 TL) geceye kaldı. KURALLAR §6 yalnız sıkı stopları eledi; geniş felaket stopu test edilmedi. Doğru.
- **Gerekçe:** Stop ve zarar sınırı sonuçları doğrudan değiştirir ve KURALLAR'a göre "kanıt değil tercih". Varsayılan uygulamak Ali'nin kararını önceden vermek olur. Acil durdurma dosyası ise dosya yokken etkisiz bir operasyon aracı, doğrudan eklendi.
- **Yapılan değişiklik (v1.7):** `RiskModu` (0 = gölge, varsayılan), `FelaketStopYuzde` 7, `GunlukZararLimitTL` 6000, `ToplamMaruziyetMaksTL` 300000, `GeceMaruziyetMaksTL` 300000. Her biri için "GOLGE …" satırı. `RiskModu=1` iken felaket stopu en iyi alıştan sanal satar, günlük zarar ve maruziyet yeni girişi durdurur. Gece maruziyeti her iki modda yalnız kaydedilir (hangi pozisyonun satılacağı tanımsız). `C:\TavanData\robot\DUR` dosyası varsa yeni giriş yok. KURALLAR §4 güncellendi.
- **Kategori:** gölge parametre + sağlamlık (DUR).
- **Robot dışı öneri:** `strateji.py` ızgarasında `stop` çıkışı %5/%7/%10 ile 5 yıllık günlük ve 1 dk veride denenmeli; eşikler bu sonuçla seçilmeli.

### E1.6: Geceye kalma kararı 17:59 anlık görüntüsüne bakıyor
- **Karar:** Kısmen kabul.
- **Doğrulama:** `SeansSonu` `biliniyor && h.Kilit` (son turun görüntüsü) kullanıyordu. `KapanisOku` yalnız "kapanışta satılacak"lara bakıyordu. 7 Ara PKART notu "18:00 derinliği okunamadı"; PKART gerçekten bozulmuştu (5,6 < 6,1), sonuç değişmezdi. Doğru.
- **Gerekçe / ret kısmı:** "Kararı 18:08:30'da kapanış fiyatına göre ver" önerisi gerçek emir için uygulanamaz: kapanış seansında satış emri kapanış fiyatı belli olmadan (18:00-18:05) girilmeli. 18:08-18:10 kapanış fiyatından işlem aşaması var ama karşı taraf garanti değil. Bu yüzden 18:00 kararı korundu; kapanış kontrolü yalnız log ve gölge oldu. Tek okuma hatasının kilitli pozisyonu sattırması ise hata, düzeltildi.
- **Yapılan değişiklik (v1.8):** Son tur okunamazsa son 60 sn içindeki son tutarlı görüntü kullanılıyor (`SonGecerliZaman`; `Kilit` yalnız tutarlı turda güncellendiği için son geçerli değer). 18:08:30'da geceye kalan her pozisyon için "Kapanis kontrol" satırı (bugünün tavanıyla); tavanda değilse `not` alanına yazılıyor. Gölge `KapanisTavanKontrol` (0): 1 olursa kapanış fiyatından sanal satış, 0 iken "GOLGE KapanisTavan".
- **Kategori:** sağlamlık + loglama + gölge parametre.
- **Robot dışı öneri:** `strateji.py` `kapanista_kilitli = h.kilit[-1]` 18:00'den önceki son görüntüyle sınırlanmalı (TavanKayit 18:00 sonrasını da kaydedebiliyor).

### E1.7: Aynı hissede ardışık ve eşzamanlı pozisyon (churn)
- **Karar:** Kısmen kabul.
- **Doğrulama:** pozisyonlar.csv: KTLEV 8 Ara 10:30'da 11,85'ten satıldı, 15:18'de 12,16'dan yeniden alındı; 9 Ara 12,94'ten satıldı, 16:22'de 13,37'den alındı. BIGEN 8 Ara 10:01'de yeni pozisyon açtı, eski pozisyon 10:30'da 27,44'ten satıldı. Doğru.
- **Gerekçe:** KURALLAR'ı çiğnemiyor: "günde tek pozisyon" bugünkü girişler için, D+1 10:30 kuralı ayrı bir kural. Churn'ün zararlı olduğu da kanıtlı değil (iki kural ayrı ayrı kanıtlı, birlikte test edilmemiş). Yasaklamak ya da "kilitliyse tut" strateji kararı.
- **Yapılan değişiklik (v1.9):** Gölge `AyniHisseAcikkenGiris` (1 = izin, eski davranış) ve "GOLGE AyniHisse" satırı. `Satis1030`'da hisse bugün de adaysa ya da kilitliyse "GOLGE 1030". KURALLAR §2'ye durumun izinli olduğu ve test edilmediği yazıldı.
- **Kategori:** gölge parametre + KURALLAR belgeleme.

### E1.8: Kuyruk dolum modeli doğrulanamıyor ve orantılı iptal iyimser
- **Karar:** Kısmen kabul.
- **Doğrulama:** 8 Ara KTLEV: önde 10.970.033 lot, 22 sn sonra 4.111 lot doldu. DOLUM satırında ayrıştırma yok, doğru. Ancak iki nokta abartılı: (a) girişte önümüzdeki lot tüm kuyruk olduğu için oran 1 iken iptallerin hepsi gerçekten önümüzdendir; oran ancak arkamıza yeni emir geldikçe düşer. Asıl iyimserlik, sonradan gelip iptal eden emirlerin orantılı dağıtılması. (b) Kilitliyken (satış boş, en iyi alış tavanda) işlemler fiilen tavandan olur; `dv` ile tavan tick'leri arasındaki fark yalnız kilidin tur içinde kısa süre bozulduğu anlarda oluşur. `islem_akisi.jsonl` ile tick doğrulaması bu oturumda yapılmadı (ağ bağlamasında tarama yapmamak için).
- **Gerekçe:** Model akşam simülatörüyle bilerek aynı; değiştirmek canlı ve kâğıt karşılaştırmasını bozar. Denetlenebilirlik ve kötümser alt sınır ise maliyetsiz.
- **Yapılan değişiklik (v1.10):** DOLUM açıklamasına `onde_once`, `islem`, `onde_sonra`, `iptalle dusulen toplam`, `kotumser modelde kalan` alanları eklendi. Kilit bozulma dolumunda önde kalan lot ve en iyi alış yazılıyor. Paralel kötümser model (iptaller önce arkamızdan): "GOLGE KotumserDolum" satırları ve 18:00'de "iyimser dolan X / kötümser dolan Y". `kuyruk_durumu.csv` sonuna `emir_kalan_k;onumuzde_k;iptal_toplam`.
- **Kategori:** loglama + gölge model.
- **Robot dışı öneri:** 8 Ara KTLEV 15:18:33-15:18:55 için `islem_akisi.jsonl` tavan işlem adedi toplanmalı. Küçük gerçek emirle dolum ölçümü planlanmalı (Ali'nin kararı).

### E1.9: Bir hissedeki istisna bütün turu ve sonraki işleri iptal ediyor
- **Karar:** Kabul.
- **Doğrulama:** v1.2 `OnTimer` tek try; `SeansIci` içinde hisse başına try yok. 8/9 Ara yığın izleri `DefterOku → SeansIci → OnTimer`. Doğru.
- **Yapılan değişiklik (v1.11):** Her adım ayrı try. `SeansIci` hisse başına, `Satis1030`/`SeansSonu`/`KapanisOku`/kapanış kontrolü pozisyon başına try/catch. `IstisnaYaz`: yer başına günde en fazla 3 ayrıntılı "HATA" satırı, sayı nabızda.
- **Kategori:** sağlamlık + loglama.

### E1.10: Defter ve rapor bütünlüğü
- **Karar:** Kısmen kabul.
- **Doğrulama:** (a) `KapanisOku` `Last` okunamazsa `NaN` fiyat yazıyordu; `canli/kumulatif.py` `float(r['fiyat'])` boş değerde çöker (dosya okundu). (b) "D+2 açılışı kaçırıldı" ve "D+1 kararı verilemedi" kapanışları SATIS yazmıyordu. (c) `kumulatif.py` her DOLUM'da pozisyonu üzerine yazıyor; birden çok kısmi dolumda yalnız sonuncusu kalır (eleştirmenin söylediğinden de geniş). (d) Maliyet: `strateji.py` 0,0005, `robot.py` `maliyet_taraf` ve `kumulatif.py` 0,00075. Hepsi doğru.
- **Gerekçe:** (a) ve (b) robot tarafında düzeltildi. (c) ve (d) robot dışında: `kumulatif.py` bu dalda değil, maliyetin tek değeri Ali'nin kararı.
- **Yapılan değişiklik (v1.12):** Her kapanış SATIS satırı yazıyor (18:00 son fiyatı, `fiyat_kaynak=…` ve "akşam Yahoo ile değerlenecek"). Yeni `CikisFiyati`: `Last` yoksa son tutarlı turun son fiyatı (`fiyat_kaynak=son_bilinen HH:mm:ss`); o da yoksa fiyat boş kalır. KURALLAR §4'e maliyet tutarsızlığı notu eklendi.
- **Kategori:** hata düzeltme + KURALLAR belgeleme.
- **Robot dışı öneri:** `kumulatif.py`: boş fiyatı atlayıp raporlasın (çökmesin); DOLUM lot ve maliyeti biriktirsin (ALIS lot>0 + DOLUM'lar toplanarak ağırlıklı ortalama); maliyet sabiti KURALLAR'daki tek değerden okunsun.

### E1.11: KURALLAR'da olmayan kural ve sayım farkları
- **Karar:** Kısmen kabul.
- **Doğrulama:** `DuvarMinKat` yalnız kodda vardı. 7 Ara INTEK sinyali bu kuralla atlandı (12:55:43). `robot.py` `secim` dolmayan emirleri günlük sınırdan önce eliyor (satır ~153), robot emir anında sayıyor. Doğru.
- **Gerekçe / ret kısmı:** (a) Kural kitabı tek kaynak olmalı: uyum kuralı KURALLAR'a gerekçesiyle yazıldı. Kaldırmak, "tavan yaratmaya dönük emir yok" ilkesini gevşetmek olurdu. (b) **Robotun sayımı değiştirilmedi:** canlıda emrin dolup dolmayacağı emir anında bilinmez, emir anında saymak tek uygulanabilir tanım. Kâğıt robotun dolmayanı önceden elemesi geriye bakmadır; düzeltilecek taraf kâğıt robot.
- **Yapılan değişiklik (v1.13):** KURALLAR §2 (uyum kuralı, "kâğıt robotta/simülatörde yok" notu) ve §4 (sayım tanımı) güncellendi. Robot dolmayan emri kapatırken "günlük sınırdan sayılmıştı" satırı yazıyor.
- **Kategori:** KURALLAR uyumu + loglama.
- **Robot dışı öneri:** `robot.py` günlük sınırı emir anında saysın (dolmayanı sınırdan sonra elesin) ve uyum kuralını (`duvar ≥ 2 × emir`) simülatör çıktısı izin verdiği ölçüde uygulasın.

### E1.12: Seans saatleri sabit; yarım gün ve tatil takvimi yok
- **Karar:** Kısmen kabul.
- **Doğrulama:** 09:50 / 10:00 / 10:15 / 10:30 / 17:30 / 18:00 / 18:08:30 sabitleri ve `hazirlik.py` `TATIL` (yalnız 2027, bayramlar yaklaşık) doğrulandı. Yarım günde 18:00'e kadar boş defter, sonra "bilinmiyor → kapanışta sat" yolu doğru.
- **Gerekçe / ret kısmı:** `GetSessionTimes` dokümanda var ama dönüş tipi ve TavanKayit'te çalıştığı görülmedi. Matriks derleyicisi hassas olduğu için kullanılmadı. Hazırlık dosyası biçimi de kurala göre değiştirilmedi. Tatil algılama ("eşleşen < 30") çalışıyor, dokunulmadı. Takvimi BIST resmi kaynağından doldurmak bu ortamda yapılamaz (Ali).
- **Yapılan değişiklik (v1.14):** İsteğe bağlı `C:\TavanData\robot\yarim_gunler.txt` (`yyyy-MM-dd;HH:mm`). 18:00 kararı, kapanış okuması (+8,5 dk) ve son giriş (−30 dk) bu saate göre kayar; dosya yoksa 18:00. İzlenen hiçbir hissenin derinliği 5 dk okunamazsa "seans erken bitmiş olabilir" uyarısı. KURALLAR §2 notu.
- **Kategori:** sağlamlık.
- **Robot dışı öneri:** `hazirlik.py` `TATIL` 2027 BIST resmi takvimiyle doğrulanmalı ve arifeler eklenmeli (`k_tatil_oncesi` özelliği buna bağlı); aynı liste `yarim_gunler.txt`'ye yazılmalı.

### E1.13: Gözlemlenebilirlik eksik
- **Karar:** Kabul.
- **Doğrulama:** Nabız yalnız aday/giriş/açık/hazırlık yazıyordu. OnInit satırı `_gun` boşken `robot\olaylar.txt`'ye gidiyordu; 7-9 Ara gün klasörlerinde yok. Doğru.
- **Yapılan değişiklik (v1.15):** Nabıza 10 dk'lık tur sayısı, ortalama ve en uzun tur (ms), >500 ms tur sayısı, atlanan tur sayısı eklendi (v1.3'teki kopya/yırtık/şüpheli kilit ve v1.11'deki istisna sayaçlarıyla birlikte). OnInit teşhisi gün klasörüne "Baslangic:" satırı olarak yazılıyor. Giriş anı defteri v1.5'te eklendi.
- **Kategori:** loglama.

### E1.14: Kalıcılık ve saat sağlamlığı
- **Karar:** Kısmen kabul.
- **Doğrulama:** Delete + Move arasındaki pencere, `.tmp`'den kurtarma olmaması ve `OnStopped`'ın OnTimer'la yarışı doğru.
- **Gerekçe / ret kısmı:** PC saatine bağımlılık reddedildi. TavanKayit ve akşam simülatörü de aynı PC saatini kullanıyor (iç tutarlılık); kullanılan Matriks API'lerinde sunucu saati yok. Windows saat eşitlemesinin açık tutulması yeterli.
- **Yapılan değişiklik (v1.16):** `DosyaYaz`: `File.Replace(tmp, asıl, .bak)`, desteklenmezse önce `.bak` kopyası alınır. `KurtarmaYolu`: asıl dosya yoksa başlığı doğru `.tmp`/`.bak` okunur, loglanır ve asıl dosya geri yazılır. `OnStopped` süren turu en fazla ~5 sn bekliyor.
- **Kategori:** kalıcılık + sağlamlık.

### E1.15: Açılış tespitinde küçük tutarsızlıklar
- **Karar:** Kısmen kabul.
- **Doğrulama:** `ozellikler.py`: `m_acilis_tavan = acilis_tavanda toplamı / n` (açılış seansı şartı yok); C# `AcilisSeansindaIslem` şartı koyuyordu. Doğru. Açılışı baza eşit 212/162/185 hisse doğrulandı. **Eleştirmenin bir tespiti yanlış:** `acilis_seansi=0` olan satır 7 Ara'da 0, ama 8 Ara'da 4 (COSMO, DESPC, EUYO, NUGYO), 9 Ara'da 3 (AKMGY, ULAS, SONME). Geç açılış dalı fiilen çalışıyor.
- **Gerekçe:** Python tanımıyla eşitlemek KURALLAR/model uyumu. 10:15 kesimini kaldırmak yeni aday ve D+1 kararı üretir (strateji); gölgede izlendi. Açılışı `Open` alanına dayandırmak doğrulanmamış bir alan gerektiriyor; bunun yerine teşhis logu eklendi.
- **Yapılan değişiklik (v1.17):** `m_acilis_tavan` açılışı belli olup tavanda açan herkesi sayıyor (10:00'da sonuç değişmiyor). `TavanBazBelirle` ayrıldı. Yeni `GecAcilisGolge` (10:15-17:30): geç açılanlar puanlanıp `puanlar.csv`'ye aday bayrağı 0 olarak yazılıyor; "GOLGE GecAcilis" satırı. 10:00'da "Acilis teshis" satırı (eşleşen sayısı, açılışı baza eşit sayısı, THYAO/GARAN/ASELS/XU100 09:50 ve 09:59 değerleri). KURALLAR §1 notu.
- **Kategori:** KURALLAR uyumu + loglama + gölge.

---

## Ali'nin karar vermesi gereken gölge parametreler

| Parametre | Varsayılan (eski davranış) | Önerilen deneme | Gölge satırı |
|---|---|---|---|
| `OnayTur` | 1 | 2 | `GOLGE OnayTur` |
| `ErkenAcilisSaniye` | 0 | 5-30 | `GOLGE ErkenAcilis`, `GOLGE Kapsam` |
| `RiskModu` | 0 (gölge) | 1 (yalnız eşikler test edildikten sonra) | `GOLGE FelaketStop/GunlukZarar/Maruziyet/GeceMaruziyet` |
| `FelaketStopYuzde` | 7 | strateji.py ızgarasıyla | |
| `GunlukZararLimitTL` | 6000 | | |
| `ToplamMaruziyetMaksTL` | 300000 | | |
| `GeceMaruziyetMaksTL` | 300000 (yalnız kayıt) | | |
| `KapanisTavanKontrol` | 0 | 1 | `GOLGE KapanisTavan` |
| `AyniHisseAcikkenGiris` | 1 | 0 | `GOLGE AyniHisse`, `GOLGE 1030` |
| Kötümser kuyruk modeli | yalnız log | — | `GOLGE KotumserDolum`, "Kuyruk modeli" |
| Geç açılış kesimi (10:15) | sabit | — | `GOLGE GecAcilis` |

Diğer kararlar: maliyet varsayımının tek değeri (KURALLAR §4), `yarim_gunler.txt` içeriği, küçük gerçek emirle dolum ölçümü.

## Kurulumda dikkat
- Robotu Matriks'te yeniden derleyin. Derleme hatası çıkarsa en olası yerler: `File.Replace` (v1.16), `System.Threading.Thread.Sleep` (v1.16), `TimeSpan.TryParse(…, CultureInfo, out)` (v1.14). Hatayı olaylarıyla iletin.
- Yeni dosyalar: `robot\kuyruk_durumu.csv` (+`.bak`), `robot\pozisyonlar.csv.bak`, `<gün>\giris_defter.csv`; isteğe bağlı `robot\yarim_gunler.txt`, `robot\DUR`.
- Akşam görevi `canli_karsilastir.py`'yi `--hazirlik` ile çağırmalı (robot dışı).
