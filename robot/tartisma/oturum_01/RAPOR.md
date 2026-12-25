# Oturum 01: Hakem raporu (TavanRobot v1.2 → v1.18)

Girdi: `elestiri.md` (15 eleştiri), `savunma.md` (5 kabul, 10 kısmen kabul), v1.3-v1.17 commit'leri (`git log 75676b7..`),
`DEGISIKLIK_GUNLUGU.md`, canlı çıktılar 7-9 Aralık 2026. Hakem v1.17 kodunu satır satır okudu, birkaç iddiayı veriyle
yeniden kontrol etti ve küçük, kesin düzeltmeleri v1.18 olarak yaptı. Bu ortamda C# derleyicisi yok; derleme denetimi elle
yapıldı (aşağıda "Güncel sürüm ve kurulum notu").

## Özet

Eleştirmenin 15 tespitinin hepsi özünde doğru çıktı; Savunucu hiçbirini tamamen reddetmedi ve her birini ayrı bir sürümle
(v1.3-v1.17) ele aldı. En önemli düzeltmeler: derinlik okunamayınca robotun defteri "kilitli" sanması giderildi (v1.3),
gün içinde yeniden başlatınca kuyruktaki emirler artık kaybolmuyor (v1.4), bir hissedeki hata artık bütün turu
durdurmuyor (v1.11), dosyalar daha güvenli yazılıyor (v1.16). Strateji sonucunu değiştirecek her şey (erken girişte açılış
bölgesi, felaket stopu, aynı hissede yeniden giriş, kapanışta tavan kontrolü) "gölge" olarak eklendi: robot bugün eskisi
gibi işlem yapıyor, yalnız "şu ayar açık olsaydı ne olurdu" diye yazıyor; bunları açmak Ali'nin kararı. Hakem dört küçük
sorun daha buldu ve v1.18'de düzeltti (en önemlisi: akşam verisi bir gün eksik gelirse robot geceye kalan pozisyonları
sabah yanlışlıkla satabilirdi). Kodda derleme hatası bulunmadı; risk düşük ama robot Matriks'te ilk kez derlenecek.

## Bulunan eksikler

Eleştirmen (E) ve hakem (H) tespitleri. Durum: **giderildi** / **gölgede** (varsayılan eski davranış, karar Ali'de) /
**açık** / **robot dışı**.

| ID | Önem | Tek satır | Durum |
|---|---|---|---|
| E1.1 | Kritik | Kopya alınamayınca defter kilitli sayılıyor, yırtık kopya sessiz, tek görüntüyle karar | giderildi (v1.3); iki görüntü şartı gölgede (`OnayTur`) |
| E1.2 | Yüksek | Gün içi yeniden başlatmada kuyruk durumu kayboluyor, 10:00 sonrası robot pasif, D+2 D+1 gibi işleniyor | giderildi (v1.4, v1.18 ile sağlamlaştı) |
| E1.3 | Yüksek | Erken bacak simülatörün göremediği bölgede (açılışın ilk saniyeleri, tavanın %95 altı) işlem açıyor (UFUK −8.231 TL) | gölgede (`ErkenAcilisSaniye`) |
| E1.4 | Yüksek | Bulut puanı puanlanan günü eğitimde içeren modelle üretiliyor (kâğıt robot ve simülatörde ileriye bakma) | ölçüm giderildi (v1.6); kaynak **robot dışı, açık** |
| E1.5 | Yüksek | Felaket stopu, günlük zarar, maruziyet sınırı, acil durdurma yok | gölgede (`RiskModu`); DUR dosyası eklendi (v1.7) |
| E1.6 | Yüksek | 18:00 kararı tek görüntüye bağlı, okuma hatası kilitli pozisyonu sattırıyor; kapanış kontrol edilmiyor | giderildi (v1.8); kapanış satışı gölgede (`KapanisTavanKontrol`) |
| E1.7 | Orta | Aynı hissede D+1 10:30 satışı ve aynı gün yeniden alış (churn) | gölgede (`AyniHisseAcikkenGiris`) |
| E1.8 | Orta | Kuyruk dolum modeli denetlenemiyor, orantılı iptal iyimser | loglama + kötümser gölge model (v1.10); tick doğrulaması **açık** |
| E1.9 | Orta | Bir hissedeki istisna bütün turu ve 10:30/18:00 adımlarını atlatıyor | giderildi (v1.11) |
| E1.10 | Orta | Fiyatsız SATIS, SATIS yazmadan kapatma, kumulatif.py DOLUM/maliyet tutarsızlığı | robot tarafı giderildi (v1.12); kumulatif.py ve maliyet **robot dışı, açık** |
| E1.11 | Orta | Uyum kuralı KURALLAR'da yok, günlük sınır sayımı kâğıt robottan farklı | KURALLAR'a yazıldı (v1.13); kâğıt robot **robot dışı, açık** |
| E1.12 | Orta | Seans saatleri sabit, yarım gün/tatil takvimi yok | `yarim_gunler.txt` (v1.14); liste ve `TATIL` **Ali / robot dışı** |
| E1.13 | Düşük | Tur süresi, atlanan tur, okuma hatası, sinyal anı defteri loglanmıyor | giderildi (v1.3, v1.5, v1.15) |
| E1.14 | Düşük | Atomik olmayan dosya değişimi, OnStopped yarışı, PC saatine bağımlılık | giderildi (v1.16); saat konusu operasyon notu |
| E1.15 | Düşük | m_acilis_tavan tanımı, 10:15 kesimi, açılış bayrağı | teşhis + gölge (v1.17); KURALLAR ifadesi v1.18'de düzeltildi |
| H1 | Orta | v1.4 `OncekiGunMu` eşitlik arıyordu: akşam verisi bir gün eksik gelirse (`egitim_sonu` = D−2) bütün "D+1 bekliyor" pozisyonlar açılışta "D+1 günü kaçırıldı" diye satılırdı | giderildi (v1.18) |
| H2 | Düşük | v1.4/v1.16 sonrası 10:00 turunda her açılan hisse için iki dosya + `File.Replace` + `.bak` yazılıyordu (~1.200 dosya değişimi, ilk tur uzar) | giderildi (v1.18) |
| H3 | Düşük | "Açılış seansı izlenemedi" uyarısı 09:50-09:54 arasında başlatmada da yazılıyordu (oysa taban 09:54'e kadar alınıyor) | giderildi (v1.18) |
| H4 | Düşük | KURALLAR "m_acilis_tavan Python tanımıyla aynı" diyordu; robot 10:00'da işlemsiz tavan açılışlarını göremez, v1.17 sayımı fiilen değiştirmedi | giderildi (v1.18, belge) |
| H5 | Düşük | Çift kesinti: robot dün kapanışta ve bugün açılışta çalışmadıysa (geç başlatma) dünden kalan "10:30 satılacak"/"kapanışta satılacak" pozisyonlar bugün yanlış nedenle ve bugünün fiyatıyla satılır (bayat kontrolü `AcilisSonrasi`'nda, geç başlatmada çağrılmıyor) | açık |
| H6 | Düşük | D+1 pozisyonu olan hisse 10:15'e kadar hiç işlem görmezse (ör. işlemsiz tavan kilidi) 18:00'de "D+1 kararı verilemedi" diye satılır (v1.2'den beri; v1.17 yalnız logluyor) | açık |
| H7 | Düşük | v1.17'den beri `puanlar.csv`'ye 10:15 sonrası geç açılanlar da satır olarak ekleniyor (sütunlar aynı, aday bayrakları 0). Akşam görevinin satır sayısına ya da "yalnız canlı" listesine etkisi kontrol edilmeli | açık (kontrol) |
| H8 | Düşük (izle) | v1.3 `KademeDogrula` fiyatı 0 ama lotu > 0 olan satırı "yırtık" sayar; Matriks böyle bir satır veriyorsa o hisse hiç okunamaz. Nabızdaki "yirtik defter" sayacı ilk gün izlenmeli | açık (izle) |
| H9 | Düşük | `GOLGE ErkenAcilis` etiketi yalnız ilk 5 sn'yi işaretliyor; ilk sürekli işlem gelene kadar `Last` açılış fiyatında kalır, yani etiket olayları eksik sayabilir | açık (Ali kararına girdi) |
| H10 | Düşük | DUR dosyası varken sinyal veren hisse `BugunGirdi` olur; dosya silinse de o hisse o gün yeniden denenmez | açık (bilinçli kabul edilebilir) |

## Yapılan düzeltmeler

| Sürüm | Eleştiri | Ne değişti | Davranış değişikliği |
|---|---|---|---|
| v1.3 | E1.1 | Kopya `null` → defter okunamadı; `KademeDogrula` (null satır, fiyat ≤ 0, sıra bozukluğu); erken süpürme aynı turun doğrulanmış satış görüntüsünü kullanıyor; kopya/yırtık/şüpheli kilit sayaçları; gölge `OnayTur` | Yalnız hatalı okumalarda. Not: erken süpürme v1.2'de birkaç ms sonra derinliği yeniden okuyordu, şimdi aynı turun görüntüsünü kullanıyor; pratikte aynı, birebir değil |
| v1.4 | E1.2 | `kuyruk_durumu.csv` (yeni dosya); hazırlık saatten bağımsız; 10:15 sonrası "geç başlatma" dalı (kuyruk, 10:30, 18:00, kapanış çalışıyor); D+1 bayatlık `egitim_sonu` ile | Kesintisiz günde yok; yeniden başlatmada pozisyon takibi sürüyor |
| v1.5 | E1.3 | Gölge `ErkenAcilisSaniye`, `GOLGE ErkenAcilis` / `GOLGE Kapsam`, yeni `giris_defter.csv` | Yok |
| v1.6 | E1.4 | `canli_karsilastir.py --hazirlik`: referans puan robotun modeliyle; "Puan genel" satırı | Yok (hakem 9 Ara için çalıştırdı: ortalama fark 0,00003) |
| v1.7 | E1.5 | Gölge risk katmanı (`RiskModu`=0), DUR dosyası, gece maruziyeti kaydı | Yok (DUR yokken) |
| v1.8 | E1.6 | 18:00'de son 60 sn'deki son tutarlı görüntü; 18:08:30 "Kapanis kontrol"; gölge `KapanisTavanKontrol` | Yalnız 17:59 okuma hatasında |
| v1.9 | E1.7 | Gölge `AyniHisseAcikkenGiris`, `GOLGE AyniHisse`, `GOLGE 1030`; KURALLAR §2 | Yok |
| v1.10 | E1.8 | DOLUM açıklamasında kuyruk muhasebesi; paralel kötümser model (`kuyruk_durumu.csv` sonuna 3 sütun) | Yok |
| v1.11 | E1.9 | Adım, hisse ve pozisyon başına try/catch; `IstisnaYaz` | Yalnız istisnalı turlarda |
| v1.12 | E1.10 | Her kapanış SATIS yazıyor; `CikisFiyati` (Last → son bilinen → boş) | Yalnız kenar durumlarda (ek SATIS satırı) |
| v1.13 | E1.11 | KURALLAR §2 uyum kuralı, §4 sayım tanımı; "sınırdan sayılmıştı" logu | Yok |
| v1.14 | E1.12 | `yarim_gunler.txt`; 5 dk boş defter uyarısı | Normal günde yok |
| v1.15 | E1.13 | Nabızda tur süresi/atlanan tur; "Baslangic:" satırı gün klasöründe | Yok |
| v1.16 | E1.14 | `File.Replace` + `.bak`, `.tmp`/`.bak` kurtarma, OnStopped turu bekliyor | Yok (`.bak` dosyaları oluşur) |
| v1.17 | E1.15 | `m_acilis_tavan` sayımı (10:00'da sonuç aynı), `TavanBazBelirle`, `GecAcilisGolge`, "Acilis teshis" | İşlemde yok; `puanlar.csv`'ye 10:15 sonrası satırlar eklenir (H7) |
| **v1.18** | H1-H4 (hakem) | `OncekiGunMu` yalnız `egitim_sonu` > durum tarihi ise "kaçırıldı" der; pozisyonu olmayan hisse için 10:00'da dosya yazılmıyor; uyarı eşiği 09:54; KURALLAR §1 ifadesi | Normal günde yok; akşam verisi eksikse D+1 pozisyonları yanlışlıkla satılmaz |

Denetim notları (her sürüm eleştiriyi gideriyor mu, yeni hata var mı):
- **v1.3:** `satislar == null` artık kilit üretmiyor; doğrulandı. `OnayTur=1` iken `KilitSayac ≥ 1` ve `BozukSayac ≥ 1` koşulları
  v1.2 ile aynı kararı veriyor. `Kilit` yalnız tutarlı turda güncelleniyor (v1.8 buna dayanıyor, doğru).
- **v1.4:** Normal günde `egitim_sonu` gerçekten önceki işlem günü (7-9 Ara loglarında 12-04 / 12-07 / 12-08; Pazartesi için
  Cuma) olduğu için D+1 kararları değişmiyor. Ancak eşitlik karşılaştırması veri eksikliğine kırılgandı → v1.18 (H1).
  Geç başlatmada önceki günden bayat pozisyonlar → H5.
- **v1.8:** 18:00 kararında son geçerli görüntü mantığı doğru; `KapanisOku` ikinci döngüsü yalnız bugün geceye kalanlara
  bakıyor, bugünün tavanını kullanıyor; doğru.
- **v1.10:** Kötümser model iyimser modelin sonucunu etkilemiyor (ayrı alanlar); `EmirKalan = 0` ama `EmirKalanK > 0` olan
  pozisyonlar döngüye giriyor, iyimser dalda yalnız `Onumuzde` güncelleniyor, zararsız.
- **v1.16:** `OnStopped` 5 sn içinde turu alamazsa yine yazar (istisna yakalanır); kabul edilebilir.
- **v1.17:** 10:00'da sayılan bütün hisseler zaten açılış seansında eşleşenler; `m_acilis_tavan` sonucu birebir aynı (H4).
- **Normal gün iddiası ("sonuçlar aynı"):** Hakem kontrolüne göre doğru; istisnalar yalnız erken süpürmenin aynı tur
  görüntüsünü kullanması (ms farkı) ve `puanlar.csv`'deki ek satırlar (H7). Dosya biçimleri: `pozisyonlar.csv` başlığı
  (`PozBaslik`), `sanal_emirler.csv` başlığı ve `puanlar.csv` başlığı v1.2 ile birebir aynı. Emir gönderen çağrı yok
  (Send*/Order/Buy/Sell araması boş).

## Reddedilenler ve gerekçeleri

Savunucunun dışarıda bıraktığı alt maddeler ve hakem kararı:

| Alt madde | Savunucunun gerekçesi | Hakem kararı |
|---|---|---|
| E1.2: gün içi başlatmada açılışı `Open` alanından al | Alan Matriks'te doğrulanmadı; D+1 kararı verilmiyor, 18:00'de "karar verilemedi" | **Savunucu haklı (kapandı).** Doğrulanmamış alana dayanmak derleme/veri riski. İleride `Open` alanı teşhis satırına yazılıp doğrulanırsa yeniden açılabilir (açık konular, düşük) |
| E1.6: kararı 18:08:30'da kapanış fiyatına göre ver | Gerçek emirde kapanış seansı emri fiyat belli olmadan girilir; 18:08-18:10 kapanış fiyatından işlemde karşı taraf garanti değil | **Savunucu haklı (kapandı).** Gerçek emre geçiş hedefine uygun; kapanış kontrolü log + gölge olarak yeterli |
| E1.8: dolum modelini değiştir | Model simülatörle bilerek aynı; değişirse canlı/kâğıt karşılaştırması bozulur. (a) girişte oran 1 iken iptallerin hepsi önümüzdendir; (b) kilitliyken işlemler tavandan olur | **Kısmen ikisi de haklı.** (a) ve (b) teknik olarak doğru, eleştiri bu iki noktada abartılı. Ama "dolum doğrulanamıyor" özü duruyor: 8 Ara KTLEV'de 22 sn'de 11 milyon lot erimesi tick verisiyle kontrol edilmedi → **açık konu** (veri kontrolü) |
| E1.10 (c)(d): kumulatif.py DOLUM birikimi, tek maliyet | Robot dışı / Ali'nin kararı | **Eleştirmen haklı, robot dışı açık konu.** Maliyet tek değeri Ali'nin kararı |
| E1.11 (a): uyum kuralını kaldır | "Tavan yaratmaya dönük emir yok" ilkesinin uygulaması; KURALLAR'a yazıldı | **Savunucu haklı (kapandı).** Kâğıt robota da eklenmeli (robot dışı) |
| E1.11 (b): robot sayımını kâğıda uydur | Canlıda emir anında saymak tek uygulanabilir tanım; kâğıt robot geriye bakıyor | **Savunucu haklı (kapandı).** Düzeltilecek taraf `robot.py` |
| E1.12: `GetSessionTimes` kullan | Dönüş tipi bilinmiyor, derleme riski; `yarim_gunler.txt` eklendi | **Savunucu haklı (şimdilik).** Ayrı küçük bir Matriks test betiğiyle denenebilir (açık konu, düşük) |
| E1.14: PC saatine bağımlılık | TavanKayit ve simülatör de aynı saati kullanıyor; sunucu saati API'si yok | **Savunucu haklı (kapandı), operasyon notuyla:** Windows saat eşitlemesi açık olmalı; 09:55:30-10:00 açılış toplama penceresi ~30 sn'lik kaymaya duyarlı |
| E1.15: açılışı `Open`/seans durumu alanına dayandır | Doğrulanmamış alan; teşhis logu eklendi | **Savunucu haklı (şimdilik).** "Acilis teshis" satırları birkaç gün biriktikten sonra yeniden bakılır |
| E1.15: "acilis_seansi=0 olan satır 0" | 8 Ara 4, 9 Ara 3 satır var | **Savunucu haklı.** Hakem `puanlar.csv`'den doğruladı (8 Ara COSMO, DESPC, EUYO, NUGYO; 9 Ara AKMGY, ULAS, SONME; 7 Ara 0) |
| E1.15: m_acilis_tavan Python tanımıyla aynı yapılsın | v1.17 "aynı yapıldı" dedi | **Eleştirmen haklı (kısmen).** v1.17 sayımı fiilen değiştirmedi; robot 10:00'da işlemsiz tavan açılışlarını göremez. Etkisi ≈ 0,001; KURALLAR ifadesi v1.18'de düzeltildi, kod değişikliği gerekmiyor (kapandı) |

## Hakem kararları (anlaşmazlıklar)

| Konu | Karar | Kısa gerekçe |
|---|---|---|
| E1.1 iki ardışık görüntü şartı | **Ali'nin kararı** (`OnayTur`) | Girişi geciktirir ve simülatör tick tanımından ayrışır; veri `GOLGE OnayTur` satırlarıyla birikiyor |
| E1.2 `Open` alanı | Savunucu haklı (kapandı) | Doğrulanmamış Matriks alanı |
| E1.3 açılış bölgesini kapatma | **Ali'nin kararı** (`ErkenAcilisSaniye`), hakem önerisi aşağıda | Kod hatası değil; ama kural kitabının "kanıtlı kural" ilkesine göre Eleştirmenin argümanı güçlü |
| E1.5 risk eşikleri | **Ali'nin kararı** (`RiskModu`) | Eşikler test edilmedi; önce `strateji.py` stop ızgarası |
| E1.6 18:08:30 kararı | Savunucu haklı (kapandı) | Gerçek emirde uygulanamaz |
| E1.6 kapanışta tavan değilse sat | **Ali'nin kararı** (`KapanisTavanKontrol`) | KURALLAR §3 tanımına yakın ama yürütme riski var |
| E1.7 churn | **Ali'nin kararı** (`AyniHisseAcikkenGiris`) | KURALLAR ihlali değil, birleşik etki test edilmedi |
| E1.8 dolum modeli | Kısmen ikisi de; tick doğrulaması **Eleştirmen haklı (açık)** | Model simülatörle aynı kalmalı, ama doğrulama yapılmadı |
| E1.10 kumulatif.py, maliyet | Eleştirmen haklı (robot dışı açık); maliyet **Ali** | |
| E1.11 uyum kuralı ve sayım | Savunucu haklı (kapandı) | Kâğıt robot düzeltilmeli |
| E1.12 `GetSessionTimes` | Savunucu haklı (şimdilik) | Derleme riski |
| E1.14 PC saati | Savunucu haklı (kapandı), operasyon notu | |
| E1.15 `Open`, 10:15 kesimi | `Open`: Savunucu haklı; 10:15 kesimi: **Ali'nin kararı** (gölgede izleniyor) | |
| E1.15 bayrak tespiti | Savunucu haklı (Eleştirmenin sayımı 8-9 Ara için yanlış) | |
| E1.15 m_acilis_tavan | Eleştirmen haklı (kısmen); v1.18 belge düzeltmesiyle kapandı | |

## Ali'nin karar vermesi gereken konular

Hepsinin varsayılanı bugünkü davranıştır; robot `olaylar.txt`'ye `GOLGE ...` satırlarını yazıyor. Parametreler Matriks'te
robotun parametre ekranından değiştirilir.

| Konu | Şimdi | Hakem önerisi | Gerekçe |
|---|---|---|---|
| `ErkenAcilisSaniye` | 0 | **30** | Erken bacağın kanıtı (+%1,24) simülatörden geliyor ve simülatör açılışın ilk saniyelerini göremiyor. UFUK (7 Ara, −8.231 TL, 7-9 Ara zararının %94'ü) tam bu bölgeden. 5 sn yetmez: ilk sürekli işlem gelene kadar `Last` açılış fiyatında kalır (H9). 30 sn, sinyalin karşılaştırma fiyatının sürekli seanstan gelmesini garanti eder |
| `OnayTur` | 1 | 1 kalsın, 2 hafta `GOLGE OnayTur` say | "EDİLMEDİ" satırları sık çıkarsa (ör. kuyruk girişlerinin %5'inden fazlası) 2 yapın; o zaman simülatör tanımı da aynı şekilde değişmeli |
| `RiskModu` | 0 | 0 kalsın | Eşikler (%7 stop, 6.000 TL günlük zarar, 300.000 TL maruziyet) test edilmedi. Önce `strateji.py` geniş stop ızgarası (%5/%7/%10). Gerçek emre geçmeden önce 1 olmalı |
| `FelaketStopYuzde` / `GunlukZararLimitTL` / `ToplamMaruziyetMaksTL` / `GeceMaruziyetMaksTL` | 7 / 6000 / 300000 / 300000 | Aynı kalsın (yalnız gölge) | Izgara sonucuyla seçilmeli |
| `KapanisTavanKontrol` | 0 | 0 kalsın, 2 hafta "Kapanis kontrol: TAVANDA DEGIL" sıklığına bakın | Nadir ise önemsiz; sık ise 1 yapmak KURALLAR §3 tanımına ("gün tavanda kapandı") daha uygun |
| `AyniHisseAcikkenGiris` | 1 | 1 kalsın, araştırma | KTLEV/BIGEN örnekleri karışık; "D+1 bugün de adaysa ve kilitliyse tut" geçmiş veride test edilmeli |
| 10:15 geç açılış kesimi | sabit | Aynı kalsın | `GOLGE GecAcilis` satırları birikince bakılır |
| Maliyet varsayımı (tek değer) | üç farklı değer | **Taraf başına %0,075** | `robot.py` ve `kumulatif.py` zaten bunu kullanıyor; daha temkinli olanı. `strateji.py` buna uydurulmalı |
| `yarim_gunler.txt` içeriği | dosya yok | BIST resmi 2027 takviminden arifeler | Dosya yoksa yarım günde robot 18:00'e kadar bekler ve kilitli pozisyonları da satar |
| `DuvarMinKat` (uyum kuralı) | 2 | 2 kalsın | Uyum ilkesi; kâğıt robota da eklenmeli |
| Küçük gerçek emirle dolum ölçümü | yok | Planlanmalı | Kuyruk bacağının en büyük belirsizliği dolum (KURALLAR §5) |
| DUR dosyası kullanımı | yok | Bilgi | `C:\TavanData\robot\DUR` adlı boş dosya yeni sanal girişleri durdurur; silince devam eder |

## Robot dışı öneriler

1. **Bulut puanı sızıntısı (E1.4, öncelikli):** Akşam görevindeki `puanla.py` bulut puanını puanlanan günü (D) eğitimde
   içeren modelle üretiyor. Kâğıt robot ve simülatörün `--puan-csv` filtresi bu puanla çalıştığı için kâğıt sonuçlarında
   ileriye bakma var. `--egitim-sonu` D−1 olmalı ya da filtre robotun `model_*_<gün>.csv` modelinden beslenmeli; 7-9 Ara
   kâğıt sonuçları yeniden üretilmeli.
2. Akşam görevi `canli_karsilastir.py`'yi `--hazirlik /mnt/project-files/robot/canli/hazirlik` ile çağırmalı (hakem 9 Ara
   için denedi, çalışıyor).
3. Model kararlılığı: ağaç sayısı günden güne 114 → 83 → 189; sabit `random_state` / ağaç sayısı ya da birkaç günlük ortalama.
4. Akşam görevi hazırlık üretirken `egitim_sonu`'nun gerçekten önceki işlem günü olduğunu kontrol etmeli (veri eksikse
   uyarmalı). v1.18 robot tarafını korur ama eksik veriyle üretilen hazırlık yine eski özellikler demektir.
5. `strateji.py`: `kapanista_kilitli = h.kilit[-1]` 18:00 öncesi son görüntüyle sınırlanmalı (E1.6); geniş stop ızgarası
   %5/%7/%10 (E1.5); maliyet tek değere uydurulmalı.
6. `canli/kumulatif.py`: boş fiyatlı SATIS'ta çökmesin (atlayıp raporlasın); DOLUM'lar lot ve maliyeti biriktirsin
   (ağırlıklı ortalama); maliyet KURALLAR'daki tek değerden okunsun (E1.10).
7. `robot.py` (kâğıt robot): günlük sınır emir anında sayılsın; uyum kuralı (`duvar ≥ 2 × emir`) uygulanabildiği ölçüde
   eklensin (E1.11).
8. `hazirlik.py` `TATIL`: 2027 BIST resmi takvimiyle doğrulanmalı, arifeler eklenmeli (`k_tatil_oncesi` buna bağlı);
   aynı liste `yarim_gunler.txt`'ye yazılmalı (E1.12).
9. Dolum doğrulaması: 8 Ara KTLEV 15:18:33-15:18:55 için TavanKayit `islem_akisi.jsonl` tavan işlem adedi toplanmalı (E1.8).

## Açık konular (sonraki oturumun gündemi, öncelik sırasıyla)

1. **v1.18'in Matriks'te derlenmesi ve ilk canlı gün kontrolü:** derleme hatası varsa düzeltme; ilk gün nabız satırlarında
   "kopya hatasi", "yirtik defter" (H8), "supheli kilit", tur süresi ve "atlanan" değerleri; "Acilis teshis" ve
   "Baslangic:" satırları.
2. **E1.4 bulut puanı sızıntısı** (robot dışı): kâğıt robot/simülatör sonuçlarının geçerliliği buna bağlı.
3. **E1.3 erken bacak kapsamı:** Ali'nin `ErkenAcilisSaniye` kararı; uzun vadede TavanKayit kayıt eşiği düşürülüp bu
   bölge simülatörde test edilmeli. `giris_defter.csv` biriktikçe sinyal anındaki defter incelenmeli.
4. **E1.8 dolum doğrulaması:** tick verisiyle 8 Ara KTLEV; `GOLGE KotumserDolum` ve "Kuyruk modeli" satırlarından iyimser /
   kötümser dolum farkı.
5. **E1.5 stop ızgarası** (`strateji.py`) ve sonucuna göre `RiskModu` eşikleri.
6. **H5 / H6:** geç başlatmada önceki günden bayat pozisyonların doğru kapatılması; açılışı olmayan D+1 hissesinde
   derinlikten tavan kilidi görülerek karar verilmesi.
7. **H7:** akşam görevinin `puanlar.csv`'deki 10:15 sonrası satırlarla doğru çalıştığının kontrolü.
8. `GetSessionTimes` ve `Open` alanlarının ayrı, küçük bir Matriks test betiğiyle denenmesi (E1.12, E1.2, E1.15).
9. Robot dışı düzeltmeler: `kumulatif.py`, `robot.py`, `strateji.py`, `hazirlik.py` (yukarıdaki liste).

## Güncel sürüm ve kurulum notu

- **Güncel sürüm:** TavanRobot **v1.18** (`robot/TavanRobot.cs`, `Surum` sabiti). Kurulum: IQ Algo'da "TavanRobot"
  stratejisinin editörünün tamamını bu dosyayla değiştirip derleyin. Parametre ekranında yeni alanlar görünür; hepsini
  varsayılanda bırakın (yukarıdaki karar tablosu).
- **Derleme denetimi (hakem, elle):** parantez/küme parantezi dengesi betikle kontrol edildi; C# 7.3 üstü sözdizimi yok
  (`out var`, `$"..."`, `?.`, `??=`, switch ifadesi, `new()` yok); yeni `using` yok; tanımsız alan/metot yok; aynı kapsamda
  çakışan yerel değişken yok; değer döndüren her metot her yolda dönüyor; `out` parametreleri her yolda atanıyor. Yeni
  .NET API'leri .NET Framework 4.0+'da var. `MarketDepthRow` tip adı robotta ilk kez açıkça yazılıyor; aynı `using`'lerle
  TavanKayit.cs'de (`IList<MarketDepthRow>`) derleniyor.
- **Matriks'te derleme hatası çıkarsa ilk bakılacak yerler (olasılık sırasıyla):**
  1. `System.Threading.Thread.Sleep(50)` — `OnStopped` (v1.16). Matriks iş parçacığı çağrısını kısıtlıyorsa: satırı silin
     (bekleme döngüsü yalnız dener, beklemeden geçer).
  2. `File.Replace(...)` — `DosyaYaz` (v1.16). Hata verirse `try { File.Replace(gecici, yol, yedek); }` ve altındaki
     `catch (Exception)` satırlarını silin; süslü parantez içindeki kopyala + sil + taşı satırları kalır ve aynı işi yapar.
  3. `TimeSpan.TryParse(c[1].Trim(), CultureInfo.InvariantCulture, out b)` — `SeansSaatiOku` (v1.14). Gerekirse
     `TimeSpan.TryParse(c[1].Trim(), out b)`.
  4. `KademeDogrula(MarketDepthRow[] satirlar, ...)` — v1.3. Tip adı bulunamazsa `BidRows` elemanının tipini yazın.
  5. `System.Diagnostics.Stopwatch` — `OnTimer` (v1.15); TavanKayit'te çalışıyor, sorun beklenmez.
  Hata mesajını satır numarasıyla birlikte iletin; geçmişte `using System.Threading;` derlemeyi bozmuştu, bu yüzden bu
  sürümde de yalnız tam adlar kullanılıyor.
- **Yeni dosyalar:** `robot\kuyruk_durumu.csv` (+ `.bak`), `robot\pozisyonlar.csv.bak`, `<gün>\giris_defter.csv`;
  isteğe bağlı `robot\yarim_gunler.txt`, `robot\DUR`. `pozisyonlar.csv`, `sanal_emirler.csv`, `puanlar.csv` sütunları
  değişmedi.

## Sonraki oturum nasıl başlar

1. Bu rapor ve `tartisma/README.md` okunur; taban sürüm **v1.18** (bu raporun commit'i).
2. Ali'nin bu arada verdiği kararlar (karar tablosu) ve Matriks derleme/ilk gün sonucu varsa oturumun başına yazılır;
   kararla açılan gölge parametreler sürüm olarak işlenir.
3. Eleştirmen `oturum_02/elestiri.md`'yi yazar: önce "Açık konular" listesi (öncelik sırasıyla), sonra v1.18 kodunun
   tamamı ve varsa yeni canlı günlerin çıktıları (`/mnt/project-files/robot/canli/<tarih>/`). Kimlikler `E2.x`.
4. Savunucu `oturum_02/savunma.md` ile yanıtlar; kabul edilen her eleştiri ayrı sürüm (v1.19, v1.20, ...) ve ayrı commit.
5. Oturum kapanınca hakem `oturum_02/RAPOR.md`'yi yazar.
