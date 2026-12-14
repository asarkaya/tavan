# Oturum 02: Hakem kararları (kötü senaryolar → iyileştirme paketi)

Girdi: `senaryolar.md` (Eleştirmen, S2.1-S2.19), `savunma.md` (Savunucu), taban sürüm **TavanRobot v1.19**
(`robot/TavanRobot.cs`, 1588 satır; satır numaraları bu dosyaya göre), `oturum_01/RAPOR.md`, `DEGISIKLIK_GUNLUGU.md`,
canlı çıktılar `/mnt/project-files/robot/canli/2026-12-07..10/`. Hakem kritik iddiaları kodda satır satır, birkaçını
canlı dosyalarla yeniden kontrol etti. Bu belge kod değiştirmez; uygulanacak paketi (v1.20-v1.29) tanımlar.

---

## Ali için özet

**Bugün (v1.19) robot ne yapar?**
- **Tavan erimesi (S2.1):** Kilitli ve dolmuş pozisyonda 18:00'e kadar hiçbir şey yapmaz. Kuyruğu okur ama ne yazar ne
  karar verir. Fiyat düşse de pozisyonu 18:08'de kapanış fiyatından satar (tek iz: %7 altında bir "GOLGE FelaketStop" satırı).
- **Kısmi dolum + çözülme (S2.2):** Kalanı iptal etme kararı yok. Tavan çözüldüğü turda kalan 700 lot tavandan "dolmuş"
  sayılır. Bu borsa kuralına uygun, yani sanal sonuç dürüst ama koruma yok.

**Bu oturumdan sonra (v1.29) ne yapacak?**
- Alım-satım kararları aynı kalır.
- Erimeyi kayda geçirir ve iki tür GOLGE satırı yazar: "şimdi tavandan satsaydık şu fiyattan şu kadar lot satardık",
  "kalan emri şimdi iptal etseydik şu kadar lot dolmazdı". Gerçekte ne olduğunu (tavan tuttu mu, gerçek çıkış fiyatı,
  TL farkı) aynı kimlikle yeni `golge.csv` dosyasına yazar.
- Ayrıca: ikinci örnek kilidi, bozuk dosya koruması, donmuş veri uyarısı, "satılamazdı" etiketi, giriş freni gölgesi.
- Bu iki kuralı açmak senin kararın: en az 10 iş günü veriden sonra (bölüm 4). Faz 2'den önce bölüm 5'teki liste
  tamamlanmalı.

---

## 1. Senaryo değerlendirmesi

"Savunucu doğru mu" sütunu, Savunucunun robotun bugünkü davranışı için anlattıklarının kodla uyumunu söyler. Önem,
hakemin yeniden değerlendirmesidir.

| Senaryo | Önem (hakem) | Savunucu doğru mu | Hakem kararı |
|---|---|---|---|
| S2.1 Tavan erimesi | **kritik** | **Evet.** Gün içi çıkış yalnız `FelaketStopBak` `RiskModu==1` dalında (s. 870-876). `KuyrukIlerlet` dolmuş pozisyonu döngüye almaz (s. 1089). Erime hiçbir yere yazılmıyor. | **Eleştirmen haklı (açık var). Savunucu UFUK itirazında haklı.** Canlı `sanal_emirler.csv` 7 Ara: "erken: 423 lot supuruldu, ort 116", 10:00:31. Bu bir kilit erimesi değil, ve v1.19 bu girişi yapmazdı. "Kuyruk bitmeden çıkılsaydı −75 TL" sonradan bakınca söylenebilir (KTLEV 8 Ara). Karar: **izleme (K2.1) + gölge erime çıkışı (K2.2).** Açma kararı veriyle. |
| S2.2 Kısmi dolum + çözülme | **kritik** | **Evet.** Bozulma dalı (s. 1098-1108) kalan emri tavandan doldurur. İptal dalı yok. EGEPO 9 Ara canlıda doğrulandı: 10:00:05 giriş (önde 1.319.308), 10:00:21 "kilit bozulurken kalan 12853 lot doldu". | **Senaryo doğru, sanal model doğru, koruma yok.** Savunucunun gölge tetiği **düzeltildi**: `bitis = Onumuzde / hız` öne gelmiş her emirde (Onumuzde = 0) hemen tetiklenir. Yerine bütün tavan kuyruğunun bitiş süresi kullanılacak. **Gölge kalan emir iptali (K2.3).** |
| S2.3 Gece haber, D+1 taban kilidi | **kritik** (sanal dürüstlük + Faz 2) | **Evet.** `AcilisSonrasi` s. 642 açılış fiyatından, `Satis1030` s. 1175 `Last`'tan satış yazar. Hiçbiri alış tarafına bakmıyor (G3). "Satılamadı" durumu yok. | **Eleştirmen haklı.** Şimdi: satılabilirlik ve fiyat kaynağı **etiketi** (K2.4, karar değişmez). "Satış bekliyor" durumu ve gece sınırı Faz 2 / Ali. KAP taraması robot dışı. |
| S2.4 Sistemik şok | **kritik** (nadir) | **Evet.** XU100 gün içinde okunmuyor. `_zararDur` yalnız `RiskModu=1` iken kuruluyor (s. 856). Eşik hesapları (8 × %1,5 ≈ 6.000 TL; maruziyet 7. girişte) doğru. | **Eleştirmen haklı.** Savunucunun "yalnız yeni giriş freni" ayrımı doğru. **Gölge giriş freni (K2.9)**, Faz 2'de açık olması önerilir. Çakışan defter algısı önce yalnız sayaç (K2.5): `DefterOk=false` yapmak 10:00 turlarını etkileyebilir. |
| S2.5 VBTS tedbirleri | **kritik** (sanal sonuçların geçerliliği) | **Evet.** Hazırlıkta ve kodda tedbir bilgisi yok. | **Eleştirmen haklı.** Önce robot dışı tedbir listesi ve geçmiş işlemlerin ayrıştırılması (d3). Robotun okuması dosya hazır olunca (sonraki oturum). Faz 2'de tedbirli hisse aday olmaz (ön koşul). |
| S2.6 Robot-kurum ayrışması | **kritik** (yalnız Faz 2) | **Evet.** Küçük düzeltmesi de doğru: dosya varsa önde lot dosyadan gelir (s. 1494), kuyruğun sonuna yalnız satır yoksa konur. | **Faz 2 ön koşulu** (emir katmanı, mutabakat, paralel deneme). Sanalda yapılacak iş yok. |
| S2.7 Sahte kilit, toplu iptal | **yüksek** (Eleştirmen: kritik) | **Evet.** Kuyruk tetiği tek görüntü. `BekleyeniUygula` kilidi yeniden kontrol etmiyor (s. 1067). Kuyruk bacağında açılış yasağı yok. | **Kısmen ikisi de haklı.** Mekanizma gerçek ama tek canlı örnek (EGEPO) iptal mi işlem mi, bilinmiyor. Zarar sıradan bir bozulmadan farklı değil. **Gölge en az kilit süresi / açılış bölgesi + toplu iptal izi (K2.10)**, bozulma DOLUM açıklamasına iptal alanları (K2.1). |
| S2.8 Bayat veri | **yüksek** | **Evet.** `SonGecerliZaman` okuma zamanı (s. 923). Donmuş kilit görüntüsü taze sayılır. "Collection was modified" itirazında **Savunucu haklı** (v1.3'te kapandı). | **İzleme (K2.5).** Donmada karar dondurma, Savunucunun önerdiği gibi doğrudan değil, önce yalnız uyarı ve GOLGE olarak eklenir: XU100'ün Matriks'teki güncelleme sıklığı bilinmiyor, yanlış alarm riski var. |
| S2.9 Pay bazında durdurma | **orta-yüksek** | **Evet.** "last" kaynaklı satış neden metnine işaret eklemez (s. 1264). | **Etiket (K2.4: bayat son fiyat) + tek hisse durdurma uyarısı (K2.5).** "Durduruldu" durumu Faz 2 ön koşulu. |
| S2.10 Süpürmede kayma, tavanı kendimiz kilitleme | **orta** (Faz 2'de yüksek) | **Evet, Eleştirmen yarı haklı.** Süpürme sinyalden bir tur sonraki defterle yapılıyor (s. 1046-1056). 7-10 Ara'daki 13 erken girişin hiçbiri kuyruğa kalmadı (canlıda doğrulandı). Emir anında duvar yeniden kontrol edilmiyor. | **Emir anı duvar gölgesi (K2.8).** Erken emir tipi (Tavan + KİE önerisi) Faz 2 kararı. |
| S2.11 17:59-18:10 kopma | **yüksek** | **Büyük ölçüde evet. Bir düzeltme:** 18:00'den sonra `SeansIci` çalışmaz (s. 328), dolayısıyla 18:00 turu kaçsa bile "toplama defteri" okunmaz. Karar 60 sn kuralıyla son görüntüden verilir. Robot 18:00'den sonra yeniden başlatıldıysa `_hisse` boş olur ve hepsi "bilinmiyor → sat" olur. | **18:00 sistem arızası satırı (K2.5).** "Son bilinen kilit" gölgesi **sonraki oturum**. Savunucunun beklenen değer hesabı (kör satış ≈ −3 puan) akla yatkın ama kanıtı uzun kilitlerin dayanma eğrisi. Kapanış emri tipi Faz 2. |
| S2.12 Gece yeniden başlatma | **yüksek** | **Evet** (geç başlatma dalı s. 569-577, "karar verilemedi" s. 1235-1240, H5). | Asıl savunma robot dışı: **bekçi + kurulum listesi (d1, d2).** H5 ve geç başlatmada D+1 gölgesi **sonraki oturum** (yalnız hata yolunda çalışır). |
| S2.13 Çift çalışma, yanlış parametre | **yüksek** (Faz 2'de kritik) | **Evet.** İki örnek aynı kimliği üretir (s. 1038). Parametre değerleri hiçbir yere yazılmıyor (s. 292-294). | **Eleştirmen haklı. Örnek kilidi + parametre satırı + aralık kontrolü (K2.6).** |
| S2.14 Ret, nakit, takas | **orta** (Faz 2) | **Evet.** `LimitUp` ile hazırlık tavanı farklıysa loglanmıyor (s. 651-659). | **Tavan farkı logu (K2.8).** Gerisi Faz 2. |
| S2.15 Kendi emrimizle eşleşme | **düşük-orta** | **Evet. Savunucu haklı:** ANELE 10 Ara'da erken emir tamamen süpürülmüştü, bekleyen alış yoktu. | Faz 2'de satış öncesi alış emirlerini iptal etme sırası (ön koşul). Sanalda iş yok. |
| S2.16 Hazırlık yok / bozuk | **orta** | **Evet.** Eksik özellik sessizce NaN (s. 452, 464), kısa satır sessizce atlanır (s. 456). | **Hazırlık doğrulama logu ve gölge "bugün giriş olmazdı" satırı (K2.8).** `egitim_sonu` yedeği sonraki oturum. |
| S2.17 Pozisyon dosyası bozulması | **orta** | **Evet. İtirazı da doğru:** kısa satır sessizce atlanır (s. 1450), satır sayısı tamam ama sayısı bozuk bir satır döngüyü bitirir (s. 1454/1466). Başlığı bozuk dosya kurtarmayı tetiklemez (s. 1393). | **Kısmen ikisi de haklı. Satır düzeyi sağlamlık (K2.7).** |
| S2.18 PC saati kayması | **orta** | **Evet** (bütün pencereler `TrSimdi`). | **Robot dışı (w32time, d2).** Kayma ölçümü `LastTickTime` doğrulanınca sonraki oturumda. |
| S2.19 Borsa arızası, seans değişikliği | **düşük** | **Evet.** | `SEANS_BITIS` dosyası ve `GetSessionTimes` testi **sonraki oturum / robot dışı**. Bütün hisselerde boş defter uyarısı zaten var. |

**Genel tespitlerin hakem kontrolü:**
- **G2 "dolmuş pozisyon için gün içi çıkış yolu yok": doğru.** `Kapat` çağıranlar `AcilisSonrasi` (s. 631-642),
  `Satis1030` (s. 1175), `SeansSonu` (s. 1233, 1240), `KapanisOku` (s. 1264, 1281) ve `FelaketStopBak` (yalnız
  `RiskModu == 1`, s. 874). `D+1 tavanda acti` pozisyonları da gün içinde korumasız.
- **G3 "satışlar alıcı varlığına bakmıyor": doğru.** Beş çağıranın hiçbiri `AlisFiyat` ya da `AlisLot`'a bakmıyor.
  Felaket stopu bile tam lotu en iyi alıştan tek fiyatla satmış sayıyor (s. 867).
- **S2.2'de kalan emrin dolmuş sayılması: doğru ve borsaya uygun.** Ölçüt "en iyi alış tavanda değil" (s. 1088, 1098).
  Satış tarafında tavanda kademe belirmesi, tavandaki alışlar bitmeden olamayacağı için ayrıca bakılması gerekmiyor.
  Gerçekte 700 lotluk emrimiz kuyrukta olsaydı, alış tavanın altına inmeden önce dolmuş olurdu. Not: emir hiç
  doldurulmadan kilit bozulmuşsa (emir girildikten sonraki ilk turda), sanal model yine tavandan tam dolum yazar. Gerçek
  tavan limitli alış bu durumda satış kademelerini daha iyi fiyattan alırdı. Model fiyatta hafif kötümser, dolumda
  gerçekçi.

---

## 2. Uygulama paketi (uygulama sırasıyla)

### Ortak kurallar (bütün K2.x'ler)
- Her karar ayrı bir sürüm, ayrı commit, `Surum` sabiti ve `DEGISIKLIK_GUNLUGU.md` kaydı. Sıra aşağıdaki gibi.
- Emir gönderen çağrı yok. `pozisyonlar.csv`, `sanal_emirler.csv`, `puanlar.csv`, `kuyruk_durumu.csv` sütunları ve
  hazırlık biçimi değişmez. Açıklama, `cikis_neden` ve `not` alanlarına metin eklemek serbest (v1.8 ve v1.12'deki gibi),
  `;` yerine `,` kullanılır.
- Yeni `using` yok. C# 7.3 (yerel fonksiyon, tuple, `out var`, `?.` kullanılabilir ama gerekmez; `is not`, `switch`
  ifadesi, `??=` gibi 8.0 sözdizimi yok). Matriks API'si olarak yalnız kodda geçenler: `GetMarketData`,
  `GetMarketDepth`, `SymbolUpdateField.*`, `Enum.TryParse` ile alan adı, `Debug`, `AddSymbol*`. Yeni Matriks alanı
  gerekiyorsa (`LimitDown`) `Enum.TryParse` ile alınır, alan yoksa ona bağlı özellik sessizce yedeğe düşer.
- **Ortak gölge dosyası (K2.1'de kurulur):** `C:\TavanData\robot\<gun>\golge.csv`, yeni dosya. Ekleme `lock(_kilit)`
  altında yapılır, `SanalEmirYaz` desenindeki gibi. Başlık:
  ```
  zaman;id;sembol;kural;olay;durum;dolan;emir_kalan;tavan;golge_fiyat;golge_lot;alis_lot;zirve_lot;kilit_sn;satis_pencere;pencere_sn;baski;erime;hiz5;bitis_sn;yetisir;son;gercek_fiyat;fark_tl;aciklama
  ```
  - `kural`: `ERIME_BASKI`, `ERIME_ERIME`, `IPTAL_BASKI`, `IPTAL_BITIS`, `SATILAMAZ`, `VERI_DONUK`, `UYUM_EMIR_ANI`,
    `HAZIRLIK`, `GIRIS_FRENI`, `MIN_KILIT`, `KUYRUK_ACILIS`.
  - `olay`: `TETIK` (kural tetiklendi), `ARA` (kilit bitti / yeniden kuruldu), `SONUC_1800` (18:00 kilit durumu),
    `SONUC` (pozisyonun gerçek çıkışı aynı gün oldu).
  - Boş alan boş yazılır. Her TETIK satırı `olaylar.txt`'ye de tek bir "GOLGE ..." satırı olarak gider (oturum 01
    geleneği).
  - **Gün aşırı sonuç robotta tutulmaz.** Robot her gün `PozisyonlariOku` ile belleği dosyadan yeniden kurar (s. 1441),
    bu yüzden gölge alanları bellekte kalmaz. Geceye kalan pozisyonun gerçek çıkışı `pozisyonlar.csv`'deki
    `cikis_fiyat`'tan **id ile** birleştirilir (robot dışı değerlendirme betiği, bkz. Ertelenenler R1). Robot yalnız aynı
    gün kapanan pozisyonlar için `SONUC` satırını yazar.
- **Ortak metrik tanımları** (K2.1'de hesaplanır, K2.2/K2.3/K2.10 kullanır). Hepsi yalnız tutarlı (`DefterOk`) ve
  kilitli turlarda güncellenir:
  - `kuyruk` = `h.AlisLot` (tavandaki alış lotu).
  - `zirve` = bu kilit döneminde görülen en büyük `kuyruk`.
  - `satis_pencere` = son 30 sn'de (kilit daha kısaysa kilit başından beri) `TotalSize` artışı. Kilitliyken her işlem
    tavandan ve satıcı yönlüdür (`KuyrukIlerlet`'in `dv` mantığı, s. 1112).
  - `pencere_sn` = bu pencerenin gerçek uzunluğu.
  - `baski` = `satis_pencere / kuyruk`.
  - `erime` = `1 − kuyruk / zirve`.
  - `hiz5` = son ~5 sn'de kuyruğun azalma hızı (lot/sn). İşlem ve iptal birlikte, yeni gelen alışlar düşülmüş.
    Negatifse kuyruk büyüyor demektir.
  - `bitis_sn` = `hiz5 > 0 ? kuyruk / hiz5 : boş`. **Bütün tavan kuyruğunun** bitmesine kalan tahmini süre.
  - `yetisir` = `bitis_sn` boş ya da `bitis_sn ≥ 1,5` ise "1", değilse "0". 1,5 sn = tur (≤ 0,5) + veri + Matriks →
    kurum → borsa gecikmesi için kaba varsayım (`YetismeMs = 1500`, kod sabiti). Faz 2 paralel denemesinde ölçülüp
    güncellenecek.
  - **Tanım uyumu:** `strateji.py`'de (PR #2 dalı) `baski` / `erime` tanımları farklıysa, uygulayıcı robot tanımını
    `strateji.py`'ye uydurur ve farkı günlüğe yazar. Gölge ile simülatör aynı şeyi ölçmeli.

---

### K2.1 → v1.20: Kuyruk izi altyapısı ve erime izleme
- **Senaryo:** S2.1 (Eleştirmenin 1. sorusu: "hangi satır loglanır? hiçbiri"), S2.2, S2.7. Savunucunun a8 ve a9
  önerileri.
- **Ne yapılacak:**
  1. **Veri yapısı.** Yeni iç sınıf `KuyrukAn { public DateTime T; public double Lot, Top; }`. `Hisse`'ye yeni alanlar:
     `List<KuyrukAn> KIz`, `DateTime KilitBas = DateTime.MinValue`, `double ZirveLot`, `bool Iz50Log`, `int IzSatir`,
     `DateTime SonIslemZaman = DateTime.MinValue` (K2.4 kullanır). `Poz`'a: `double OndeGiris = double.NaN`. Bu alanlar
     yalnız bellekte tutulur, dosyaya yazılmaz.
  2. **Yeni `KuyrukIzi(Hisse h, DateTime tr)`.** `SeansIci`'de `KuyrukIlerlet`'ten hemen sonra, `FelaketStopBak`'tan
     önce çağrılır (s. 795-796). `KuyrukIlerlet` `h.OncekiToplam`'ı bu turun `TotalSize`'ı yaptığı için ek
     `GetMarketData` çağrısı gerekmez.
     - `h.Kilit && (!h.OncekiKilit || h.KilitBas == MinValue)` ise: `KilitBas = tr`, `ZirveLot = AlisLot`, `KIz` temizlenir,
       `Iz50Log = false`. Eğer `KilitBas` önceden doluysa ve aradaki kesinti 60 sn'den kısaysa "IZ Kilit yeniden"
       satırı yazılır (aşağıda).
     - `h.Kilit` ise: `ZirveLot = max(ZirveLot, AlisLot)`, `KIz`'e `(tr, AlisLot, OncekiToplam)` eklenir, 35 sn'den eski
       kayıtlar atılır.
     - `!h.Kilit` ise `KilitBas` bir sonraki kilide kadar korunur (K2.10'un "kilit kaç sn sürdü" hesabı için). Bozulma
       anında süre `KilitSure` olarak saklanır.
     - `dv > 0` (`TotalSize` arttı) olan her tutarlı turda `h.SonIslemZaman = tr`.
     - Yardımcı `bool KuyrukOlcu(Hisse h, out double satisP, out double pencere, out double baski, out double erime,
       out double hiz5, out double bitis)`. Ortak metrik tanımlarına göre hesaplar. `KIz` 2 kayıttan azsa `false` döner.
  3. **IZ satırları.** Yalnız bu hissede `Dolan > 0` ya da `EmirKalan > 0` olan açık bir pozisyon varken yazılır
     (adaylar için yazılmaz). Hisse başına günde en fazla 12 satır, sınır aşılınca bir kez "IZ sınırı" notu düşülür.
     - **%50 erime** (kilit dönemi başına bir kez): `IZ Kuyruk %50: X zirve Z -> A (kilit HH:mm:ss'den beri, M dk),
       30 sn satis S (baski b), hiz H lot/sn, bitis ~N sn; pozisyon id1(dolan/kalan)...`
     - **Kuyruk bitti** (önceki tur kilitli, bu tur en iyi alış tavanın altında): `IZ Kuyruk bitti: X HH:mm:ss, kilit
       suresi M dk, zirve Z, son kilitli kuyruk A, simdi en iyi alis F (lot L), son S; pozisyon ...`
     - **Kilit yeniden** (bitişten sonraki 60 sn içinde tekrar kilit): `IZ Kilit yeniden: X (bitisten N sn sonra), kuyruk A`.
  4. **Bozulma DOLUM açıklaması** (s. 1107), yalnız metin. Eklenecekler: `giris onde` (`OndeGiris`; yeniden başlatmadan
     sonra "?"), `iptalle dusulen toplam` (`IptalToplam`), `giristen N sn` (`GirisSaat` ile `tr` farkı), `kilit suresi
     N sn`. `OndeGiris`, `BekleyeniUygula`'da `p2.Onumuzde` atandığı satırda (s. 1058, 1067) kopyalanır. Eleştirmenin S2.7
     1. sorusu (önümüzdeki lotun ne kadarı iptalle eridi) böylece cevaplanabilir hale gelir.
  5. **`GOLGE FelaketStop` satırına** (s. 880) `, en iyi alista L lot (pozisyon D lot)` eklenir. Felaket stopunun tek
     fiyat varsayımının ne kadar iyimser olduğu görülür.
  6. `golge.csv` yazıcısı `GolgeYaz(Poz p, Hisse h, string kural, string olay, double golgeFiyat, int golgeLot,
     double gercekFiyat, double farkTL, string aciklama)` burada eklenir. Metrik sütunlarını `KuyrukOlcu`'dan doldurur.
     K2.1'in kendisi bu dosyaya yazmaz.
- **Kategori:** izleme / loglama.
- **Normal günde davranış değişir mi:** Hayır. Yalnız yeni log satırları. Bellek: izlenen hisse başına ≤ 70 kayıt.
- **Derleme riski:** Düşük. Yalnız `List`, `DateTime` ve mevcut yardımcılar kullanılıyor. Dikkat: `KuyrukIzi` hissenin
  try bloğu içinde çağrılmalı (s. 787-801). Pozisyon araması `_poz.Where(...).ToList()` deseniyle yapılmalı (döngü
  sırasında `_poz` değişebilir).

### K2.2 → v1.21: Gölge erime/baskı çıkışı (Ali'nin 1. örneği)
- **Senaryo:** S2.1.
- **Yeni parametreler (varsayılan bugünkü davranış):**
  - `[Parameter(0)] ErimeCikisModu`: 0 = yalnız gölge, 1 = sanal satış.
  - `[Parameter(30)] ErimeBaskiYuzde`: baskı eşiği, 30 = 0,30. 0 = bu tetik kapalı.
  - `[Parameter(30)] ErimeYuzde`: zirveden erime eşiği, %. 0 = kapalı.
- **Tetik.** Her tutarlı ve kilitli turda, `KuyrukIzi`'den sonra çağrılan yeni `ErimeCikisBak(Hisse h, DateTime tr)`.
  Kapsam: bu hissedeki `Dolan > 0` ve `Durum ∈ {acik, kuyrukta, D+1 tavanda acti}` pozisyonlar (kısmen dolmuş kuyruk
  emri dahil). Her kural pozisyon başına günde bir kez tetiklenir. İkisi ayrı ayrı loglanır ki ayrı değerlendirilsin.
  - `ERIME_BASKI`: `baski ≥ ErimeBaskiYuzde/100` ve `pencere_sn ≥ 10`. Kilidin ilk saniyelerindeki küçük kuyruk yanlış
    alarm üretmesin diye.
  - `ERIME_ERIME`: `erime ≥ ErimeYuzde/100` ve `zirve ≥ 2 × Dolan`. Kuyruk zaten bizim lot büyüklüğündeyse oran anlamsız.
- **Gölge fiyat ve lot.** Kilit sürerken tavandan satış kuyruğun önündeki alışlarla hemen eşleşir:
  `golge_fiyat = Tavan`, `golge_lot = min(Dolan, kuyruk)`. `yetisir = 0` ise TETIK satırına `aciklama = "yaris
  kaybedilebilir"` yazılır. Değerlendirmede bu tetikler ayrı gruplanır.
- **Eylem, mod 0 (varsayılan):**
  - `olaylar.txt`: `GOLGE ErimeCikis: X (id, durum) kural BASKI baski 0,42 (30 sn satis S / kuyruk A), erime %E (zirve Z),
    hiz H lot/sn, bitis ~N sn, yetisir evet; ErimeCikisModu=1 olsaydi D lot tavandan (T) satilirdi.`
  - `golge.csv` TETIK satırı.
  - Bellekte: `p.GolgeErimeZaman`, `p.GolgeErimeFiyat`, `p.GolgeErimeLot`, `p.GolgeErimeKural` (ilk tetik).
- **Sonuç satırları:**
  - **Kilit bittiğinde** (`IZ Kuyruk bitti` anında), tetiklenmiş pozisyon için `golge.csv` ARA satırı:
    `aciklama = "kilit tetikten N sn sonra bitti; simdi en iyi alis F"`. Yanlış alarm mı, erken uyarı mı, bunu ölçer.
  - **`SeansSonu`** (18:00): tetiklenmiş her pozisyon için SONUC_1800 satırı. `aciklama = "18:00 kilitli: geceye kaldi
    (sonuc D+1, id ile birlestirilecek)"` ya da `"18:00 kilitli degil: kapanista satilacak"`. `olaylar.txt`'ye de
    `GOLGE ErimeCikis sonuc: ...`.
  - **`Kapat` içinde** (aynı gün çıkış): `p.GolgeErimeZaman` doluysa SONUC satırı. `gercek_fiyat = fiyat`,
    `fark_tl = (golge_fiyat − gercek_fiyat) × golge_lot`. Pozitif değer, çıkış kuralının kazandıracağı tutardır.
    Maliyet iki yolda da tek satış olduğu için yok sayılır.
  - **Geceye kalanlar:** `fark_tl` boş. Değerlendirme betiği `pozisyonlar.csv`'deki `cikis_fiyat` ile id üzerinden
    hesaplar.
- **Eylem, mod 1 (Ali açarsa):**
  - Yalnız `yetisir = 1` ve `kuyruk ≥ 2 × Dolan` ise uygulanır. Değilse "ErimeCikis uygulanamadi: kuyruk yetersiz /
    yaris" satırı yazılır.
  - Önce `EmirKalan > 0` ise `IPTAL` satırı yazılır ve `EmirKalan = EmirKalanK = 0` yapılır (S2.15 sırası: iptal, sonra
    satış).
  - Sonra `Kapat(p, tr, p.Tavan, "erime cikisi (" + kural + ") tavandan")`, `PozisyonlariYaz()`, `h.BugunGirdi = true`
    (aynı gün aynı hisseye yeniden giriş olmasın).
  - `ERIME_ERIME` kuralı yalnız `ErimeYuzde > 0` ise uygulanır. Hakem önerisi: mod 1 açılırsa `ErimeYuzde = 0` yapılsın.
    Simülatör %30 erime çıkışını zararlı buldu (savunma.md S2.1 tablosu).
- **Kategori:** gölge parametre (strateji kararı Ali'nin).
- **Normal günde davranış değişir mi:** Hayır (mod 0).
- **Derleme riski:** Düşük. `Kapat`, `SanalEmirYaz` ve `PozisyonlariYaz` mevcut. Dikkat: mod 1 `_poz` üzerinde
  `.ToList()` kopyasıyla dönmeli. `FelaketStopBak` deseni (s. 863) örnek alınabilir.

### K2.3 → v1.22: Gölge kalan kuyruk emri iptali (Ali'nin 2. örneği)
- **Senaryo:** S2.2 (S2.7 ile de ilgili).
- **Yeni parametreler:**
  - `[Parameter(0)] IptalModu`: 0 = gölge, 1 = sanal iptal.
  - `[Parameter(10)] IptalBitisSn`: bütün tavan kuyruğunun tahmini bitişi bu kadar saniyenin altına inerse tetik.
    0 = kapalı.
  - Baskı tetiği K2.2 ile aynı eşiği kullanır (`ErimeBaskiYuzde`). İki gölge aynı tanımla karşılaştırılabilir olsun diye
    ayrı parametre açılmadı.
- **Savunucu tasarımından fark (hakem düzeltmesi):** Savunucunun önerdiği `bitis = Onumuzde / hız` kullanılmaz. Emir
  kuyruğun önüne geldiğinde `Onumuzde = 0` olur ve her emir dolmaya başlarken tetik çalışırdı. Tutan tavanda öne gelip
  dolmak istenen sonuçtur. Tehlike, bütün kuyruğun bitmesidir (bozulma). Bu yüzden tetik
  `bitis_sn = kuyruk / hiz5` üzerinden tanımlanır.
- **Tetik.** Yeni `KuyrukIptalGolge(Hisse h, DateTime tr)`, `KuyrukIzi`'den sonra çağrılır. Kapsam: bugünkü
  `EmirKalan > 0` emirler, hisse kilitli. Emir başına bir kez tetiklenir:
  - `IPTAL_BITIS`: `hiz5 > 0`, `bitis_sn ≤ IptalBitisSn` ve `pencere_sn ≥ 3`.
  - `IPTAL_BASKI`: K2.2'deki baskı koşulu.
- **Eylem, mod 0:**
  - `olaylar.txt`: `GOLGE KuyrukIptal: X (id) kural BITIS, kalan K lot (dolan D), onde O, kuyruk A, hiz H lot/sn,
    kuyruk bitisi ~N sn, yetisir evet/hayir; IptalModu=1 olsaydi kalan K lot iptal edilirdi.`
  - `golge.csv` TETIK satırı (`golge_lot = K`, `golge_fiyat = tavan`).
  - Bellekte: `p.GolgeIptalZaman`, `p.GolgeIptalKalan = K`, `p.GolgeIptalYetisir`, `p.GolgeIptalKuyrukSonra = 0`,
    `p.GolgeIptalBozulmaSonra = 0`.
- **Tetikten sonra sayım** (`KuyrukIlerlet` içine iki küçük kanca):
  - Kuyruktan dolum dalında (s. 1122) `p.GolgeIptalZaman` doluysa `p.GolgeIptalKuyrukSonra += al`.
  - Bozulma dalında (s. 1105) `p.GolgeIptalBozulmaSonra += al0`. `olaylar.txt`'ye `GOLGE KuyrukIptal sonuc: X (id)
    bozulmada dolan al0 lot iptal olsaydi dolmazdi (tetikten N sn sonra)` yazılır.
- **Sonuç satırları:**
  - **`SeansSonu`** (IPTAL satırından önce, s. 1200): `golge.csv` SONUC_1800 satırı. `aciklama = "tetikte kalan K;
    sonra kuyruktan a, bozulmada b doldu, dolmayan c; 18:00 kilitli/degil"`. Ayrıca `olaylar.txt`'ye bir özet satır.
  - **`Kapat`** (aynı gün çıkış): SONUC satırı. `golge_lot = a + b` (iptal olsaydı alınmayacak lot),
    `fark_tl = (gercek_fiyat − Tavan) × (a + b)`.
    - Negatif `fark_tl`: iptal zararı önlerdi (bozulan tavan).
    - Pozitif `fark_tl`: iptal kârı kaçırırdı (tutan tavan; gerçek sonuç çoğunlukla D+1'de).
  - **Geceye kalanlar:** id ile robot dışında birleştirilir. Gece sonucu tutan tavanda, kaçırılan kârın asıl kısmıdır.
- **Eylem, mod 1:**
  - Yalnız `yetisir = 1` ise uygulanır. Yarış kaybedilecekse iptal yapılmamış sayılır ve "iptal yetismezdi" yazılır.
  - `SanalEmirYaz(p, "IPTAL", "kuyruk iptali (" + kural + "): kalan K lot", p.Tavan, K)`, `EmirKalan = EmirKalanK = 0`.
  - `Dolan == 0` ise `DurumYap(p, "kapandi")`, `CikisNeden = "iptal (kuyruk bitisi)"`, `CikisTarih = _gun` (bugünkü
    "dolmadi" kapanışıyla aynı biçim, s. 1211). Değilse durum `acik` olur. `PozisyonlariYaz()`.
  - Günlük giriş sayısı geri alınmaz (KURALLAR §4: emir anında sayım).
- **Kategori:** gölge parametre.
- **Normal günde davranış değişir mi:** Hayır (mod 0).
- **Derleme riski:** Düşük. Dikkat: `KuyrukIlerlet` kancaları yalnız sayaç artırmalı. Mevcut dolum aritmetiğine
  dokunulmamalı. Hakem denetiminde iyimser/kötümser modelin sonuçlarının değişmediği kontrol edilecek.

### K2.4 → v1.23: Satılabilirlik ve çıkış fiyatı kaynağı etiketleri
- **Senaryo:** S2.3 (taban kilidi), S2.9 (durdurma, bayat son fiyat), S2.11 (kapanışta eşleşme yok). Savunucunun a6 ve a7
  önerileri.
- **Ne yapılacak** (yalnız metin, fiyat ve karar aynı):
  1. **Taban fiyatı.** `OnInit`'te `_fTabanVar = Enum.TryParse("LimitDown", true, out _fTaban)` (s. 290'daki `BazFiyat`
     deseni). `TabanFiyat(h)` önce bu alandan okur. Alan yoksa ya da 0 ise `baz × 0,9`'u fiyat adımına yukarı yuvarlar
     (yaklaşık; bu durum etikette "taban~" diye belirtilir).
  2. **`AcilisSonrasi` az likit satışı** (s. 642): `h.Acilis ≤ taban + 0,5 adım` ise neden metnine
     `" | GOLGE satilamayabilirdi: acilis tabanda (taban kilidi?)"` eklenir.
  3. **`Satis1030`** (s. 1175; bu turda `SeansIci` önce çalıştığı için defter taze):
     - `hb.DefterOk && hb.AlisFiyat == 0` ise `" | GOLGE satilamazdi: alis yok"`.
     - `hb.AlisLot < p.Dolan` ise `" | GOLGE kismen: en iyi alista L lot"`.
     - `son ≤ taban + 0,5 adım` ise `" | taban"`.
  4. **`KapanisOku`** (s. 1262): `SeansSonu`'nda (18:00) açık pozisyonu olan her hisse için `TotalSize` hissede saklanır
     (`h.Toplam1800`). 18:08:30'da `TotalSize` değişmemişse neden metnine `" | GOLGE kapanista eslesme yok"`, kapanış
     fiyatı tabandaysa `" | taban"` eklenir.
  5. **`CikisFiyati` bayatlığı** (s. 1292):
     - `Last > 0`, ama `TotalSize` hissenin son görülen değerine eşit ve `h.SonIslemZaman` 10 dk'dan eskiyse,
       kaynak `"last_bayat HH:mm"` olur.
     - Bugün hiç işlem görmemişse (`TotalSize` hâlâ 09:50 `TabanToplam`'a eşit) kaynak `"last_bugun_islem_yok"` olur.
     - Mevcut s. 1264 kuralı (`kyn != "last"` ise ek yazılır) sayesinde neden metnine otomatik girer.
  6. Her etiketli satış için `golge.csv` SATILAMAZ satırı ve `olaylar.txt`'de bir GOLGE satırı yazılır. Kâr raporu bu
     satışları "üst sınır" diye ayırabilir.
- **Kategori:** etiket / sanal dürüstlük.
- **Normal günde davranış değişir mi:** Hayır. Fiyatlar ve kararlar aynı, yalnız neden metni uzar. Akşam tarafındaki
  `canli_karsilastir.py` açıklamayı yalnız ilk 60 karakteriyle gösteriyor, ayrıştırmıyor (hakem kontrol etti).
- **Derleme riski:** Düşük. `LimitDown` doğrudan enum üyesi olarak **yazılmamalı**, yalnız `Enum.TryParse` ile
  alınmalı.

### K2.5 → v1.24: Veri tazeliği ve seans durumu izleme
- **Senaryo:** S2.8 (donmuş veri), S2.9 (tek hissede durdurma), S2.11 (18:00 arızası), S2.19, S2.4/S2.5 (toplama defteri).
- **Ne yapılacak** (hepsi yalnız log ve GOLGE):
  1. **Global akış nabzı.** Sürekli seansta her turda `Veri("XU100", Last)` ve `Veri("THYAO", TotalSize)` okunur
     (ikisinin aboneliği zaten var, s. 279 ve 286). Değer değiştiğinde `_akisSonDegisim = tr` olur. 60 sn hiç
     değişmezse bir kez `UYARI veri akisi donuk olabilir: XU100/THYAO 60 sn degismedi (son degisim HH:mm:ss)` yazılır ve
     `_veriDonuk = true` olur. Akış dönünce `veri akisi dondu, N sn surdu` yazılır. Nabız satırına `donuk sn toplam`
     eklenir.
  2. **Donukken gölge.**
     - `BekleyeniUygula`'da `_veriDonuk` ise `GOLGE VeriDonuk: X (id) donuk veriyle giris; fren olsaydi girilmezdi`
       yazılır.
     - `SeansSonu`'nda `_veriDonuk` ise her kilitli kararın notuna `" | 18:00 veri akisi donuktu"` eklenir.
     - Davranış değişmez. Hakem kararı: Savunucunun önerdiği karar dondurma (`DefterOk = false` muamelesi), XU100'ün
       Matriks'teki güncelleme sıklığı ilk 10 günde görülmeden açılmaz (sonraki oturum).
  3. **Hisse düzeyi tazelik notu.** `SeansSonu`'nda geceye kalan (`kilitli`) her pozisyon için `AlisLot` ve
     `TotalSize`'ın son değiştiği an (`KuyrukIzi`'de `h.SonDegisim` olarak tutulur) 15 dk'dan eskiyse not alanına
     `" | 18:00 kilit goruntusu N dk degismedi"` eklenir.
  4. **Tek hissede boş defter.** `DefterOku`'da boş defter dalında (s. 917) `h.BosBas` ilk kez kurulur, tutarlı bir
     okumada sıfırlanır. `SeansIci`'de açık pozisyonu olan bir hissenin defteri 2 dk boşsa, ve aynı turda başka hisseler
     okunuyorsa (`okunan > 0`), bir kez `UYARI X derinligi 2 dk bos (diger hisseler akiyor): islem durdurulmus olabilir`
     yazılır.
  5. **Çakışan defter sayacı.** `DefterOku`'da `aF.Count > 0 && sF.Count > 0 && aF[0] >= sF[0]` ise `_caprazDefter++`,
     hisse başına günde ilk 3 olay için `olaylar.txt`'ye `GOLGE CaprazDefter: X alis A >= satis S (toplama ya da yirtik
     goruntu)` yazılır. `DefterOk` **değiştirilmez**. Sayaç nabıza eklenir. 10:00:00-10:00:05 ve 18:00 civarında kaç
     kez görüldüğü, ileride `DefterOk = false` yapılıp yapılmayacağına karar verdirir.
  6. **18:00 sistem arızası satırı.** `SeansSonu`'nda bugünkü açık pozisyonların hepsi `biliniyor = false` ise (en az 1
     pozisyon varsa) `UYARI 18:00 karari derinlik verisi olmadan verildi (n/n bilinmiyor; veri akisi donuk/akiyor)`
     yazılır.
- **Kategori:** izleme / sağlamlık.
- **Normal günde davranış değişir mi:** Hayır.
- **Derleme riski:** Düşük. Yalnız mevcut `Veri` yardımcısı kullanılıyor. Dikkat: XU100 için `TotalSize` değil `Last`
  kullanılmalı (endeks).

### K2.6 → v1.25: Tek örnek kilidi, parametre satırı, aralık kontrolü
- **Senaryo:** S2.13. Savunucunun a1 ve a2 önerileri.
- **Ne yapılacak:**
  1. **Örnek kilidi** `C:\TavanData\robot\calisiyor.lock`. İçerik tek satır:
     `ornek;pid;makine;baslangic;son_nabiz`. `ornek` = `Guid.NewGuid().ToString("N")`, `pid` =
     `System.Diagnostics.Process.GetCurrentProcess().Id` (tam ad), `makine` = `Environment.MachineName`.
     - **İlk `OnTimer` turunda, `GunKontrol`'den önce** kontrol edilir. Dosya yoksa, bize aitse, ya da `son_nabiz`'i
       120 sn'den eskiyse kilit yazılır. Aynı turda geri okunur. İçerik bizim değilse (aynı anda başlayan iki örnek)
       pasif moda geçilir.
     - Başka bir örneğe ait taze kilit varsa `_pasif = true` olur. Pasif örnek `GunKontrol`'ü ve bütün adımları atlar,
       hiçbir pozisyon ya da gün dosyasına yazmaz. Her dakika `robot\olaylar.txt`'ye ve `Debug`'a `IKINCI ORNEK: pasif
       (calisan ornek X, son nabiz HH:mm:ss)` yazar. 30 sn'de bir kilide yeniden bakar. Kilit 120 sn'den eskiyse devralır
       ve `kilit devralindi` yazar.
     - Aktif örnek kilidin `son_nabiz` alanını 30 sn'de bir günceller (seans dışında ve hafta sonu da).
     - **`OnStopped`:** pasifse `PozisyonlariYaz` **çağrılmaz**. Aktifse yazar ve kilidi yalnız kendisine aitse siler.
       Bu, Savunucu tasarımında eksik kalan kritik ayrıntı: pasif örnek dururken diğerinin dosyasını ezmemeli.
     - Bilinen bedel: Matriks çöküp 2 dk içinde yeniden açılırsa yeni örnek en fazla 2 dk pasif bekler. 09:48-09:52
       arasında olursa `TabanAl` kaçabilir. Bunun izi olaylarda görünür.
  2. **Parametre satırı.** `OnInit`'te bütün `[Parameter]` değerleri tek satırda `_initMesaj`'a eklenir (gün klasörüne de
     gider). Kodda bir varsayılan tablosu tutulur. Varsayılandan farklı her değer için hem `Olay` hem `Debug` ile
     `UYARI parametre varsayilandan farkli: X=… (varsayilan …)` yazılır. Not: v1.20 ve sonrasında eklenen her yeni
     parametre bu tabloya da eklenmeli.
  3. **Aralık kontrolü.** Aralıklar: `PozisyonTL` 1.000-100.000, `GunlukMaks` 0-12, `AcikMaks` 0-20,
     `PuanKuyrukYuzde` 50-99, `PuanErkenYuzde` 40-99, `FelaketStopYuzde` 0-30, mod parametreleri 0-1. Dışındaysa
     `_paramHata = true` olur. `BekleyeniUygula` DUR dosyası gibi davranır: `sinyal: parametre hatasi (X=…), girilmedi`.
     Başlangıçta `Debug` ile ekrana büyük uyarı basılır. Çıkışlar etkilenmez.
  4. **Hazırlık yok uyarısı ekrana.** `HazirlikYukle`'nin "dosyalar yok" satırı (s. 429) `Debug` ile de basılır.
     `KlasorYolu` hatası sessiz kalmaz.
- **Kategori:** sağlamlık (hata durumunda koruyucu).
- **Normal günde davranış değişir mi:** Hayır. Tek örnek ve geçerli parametrelerle aynı.
- **Derleme riski:** Orta-düşük. `Process` ve `Guid` standart .NET, tam adla yazılmalı. Pasif kapı `OnTimer`'ın en başında
  `try` içinde olmalı ve `_calisiyor` bayrağını `finally`'de bırakmalı (mevcut yapı korunur). Hakem denetiminde iki örnekle
  elle test önerilir: aynı strateji iki kez başlatılır, ikinci örneğin pasif olduğu ve `pozisyonlar.csv`'ye yazmadığı
  görülür.

### K2.7 → v1.26: Pozisyon dosyasında satır düzeyi sağlamlık ve süreklilik kontrolü
- **Senaryo:** S2.17 (Faz 2'de S2.6'nın yetim pozisyonu).
- **Ne yapılacak:**
  1. **Satır başına try.** `PozisyonlariOku` (s. 1444-1466): her satır kendi `try` bloğunda okunur. Kısa satır
     (`c.Length < 17`) ve hatalı satır ayrı ayrı sayılır. Döngü hiçbir satırda kesilmez.
  2. **Başlık kontrolü.** `KurtarmaYolu` genişletilir. Asıl dosya var ama ilk satırı `PozBaslik` değilse dosya bozuk
     sayılır ve `.tmp` / `.bak` dosyaları başlık kontrolüyle denenir (bugünkü yok-dosya dalıyla aynı). Aynı kural
     `kuyruk_durumu.csv` için `KuyrukBaslik` ile uygulanır.
  3. **Bozuk dosyanın saklanması.** Bir satır bile atlandıysa ya da başlık bozuksa, dosya yeniden yazılmadan **önce**
     `robot\pozisyonlar_bozuk_<yyyyMMdd_HHmmss>.csv` olarak kopyalanır. `UYARI pozisyonlar.csv: N satir okunamadi (kisa
     a, hatali b); kopya ...` hem `Olay` hem `Debug` ile yazılır.
  4. **Günlük yedek.** `KapanisOku` sonunda `robot\yedek\pozisyonlar_<gun>.csv` yazılır (`File.Copy`, aynı sütunlar).
  5. **Süreklilik kontrolü.** `KapanisOku` sonunda ve `OnStopped`'ta (aktif örnekse) `robot\son_durum.txt` yazılır:
     dosyadaki bütün kimlikler (açık ve kapalı). `GunKontrol` → `PozisyonlariOku` sonrasında bu liste okunur. Listede olup
     `_poz`'da hiç bulunmayan kimlik varsa (kapanan pozisyonlar 10 gün dosyada kaldığı için normalde olmaz):
     - `UYARI: dun kayitli X kimligi bugun okunamadi` yazılır.
     - `_veriKaybi = true` olur ve yeni giriş durur (DUR gibi, neden yazılır).
     - Ali dosyayı düzeltip robotu yeniden başlatınca kontrol yeniden yapılır. Kayıp bilerek kabul edilecekse
       `son_durum.txt` silinir.
     - 10 günü dolup düşen kapalı kimlikler istisnadır: `son_durum.txt`'ye kapanış tarihiyle yazılır ve 10 günden eski
       olanlar karşılaştırmaya alınmaz.
  6. **Diske boşaltma.** `DosyaYaz`'da `.tmp` dosyası `new FileStream(gecici, FileMode.Create, FileAccess.Write)` ile
     yazılır, `Flush(true)` çağrılır (System.IO zaten `using`'de). Sonra `File.Replace` (mevcut).
- **Kategori:** kalıcılık / sağlamlık.
- **Normal günde davranış değişir mi:** Hayır. Yeni dosyalar oluşur: `yedek\`, `son_durum.txt`. Yeni giriş yalnız veri
  kaybında durur.
- **Derleme riski:** Düşük. `FileStream.Flush(bool)` .NET 4.0+. Dikkat: `using (var fs = ...)` bloğu C# 7.3'te geçerli,
  `using var` (8.0) yazılmamalı.

### K2.8 → v1.27: Girdi ve emir anı doğrulama logları
- **Senaryo:** S2.16 (bozuk hazırlık), S2.14 (tavan farkı), S2.10 (emir anında duvar).
- **Ne yapılacak:**
  1. **Hazırlık doğrulama** (`HazirlikYukle` sonu, s. 467):
     - Hazırlıkta bulunmayan özellik sayısı ve adları (`ozIdx < 0`).
     - Başlıktan kısa olduğu için atlanan satır sayısı (s. 456).
     - NaN oranı %20'yi aşan özellikler ve oranları.
     - Hepsi tek bir `Hazirlik kontrol:` satırında. Sorun varsa `UYARI` önekiyle ve `Debug` ile.
  2. **Aday dağılımı** (`PuanGenel` sonu): aday sayısı, kuyruk/erken ayrımı, `puan_degme` ortalaması ve en büyüğü
     (`Puan dagilimi:` satırı).
  3. **Gölge hazırlık freni.** Şu koşullardan biri varsa günde bir kez `GOLGE HazirlikKontrol: bugun giris olmazdi
     (neden)` satırı ve `golge.csv` HAZIRLIK satırı yazılır:
     - eksik özellik > 0,
     - NaN oranı %50'yi aşan özellik sayısı > 2,
     - aday sayısı > 35.
     Davranış değişmez. Eşikler canlı 4 günün dağılımına göre geniş tutuldu (aday 10-19). Parametreye dönüştürme kararı
     10 günlük satırlardan sonra (sonraki oturum).
  4. **Tavan farkı** (`TavanBazBelirle`, s. 651-660): `LimitUp > 0 && hz != null && hz.Tavan > 0 && |LimitUp − hz.Tavan|
     > Adim/2` ise hisse başına bir kez `UYARI tavan farki X: Matriks …, hazirlik …` yazılır. Kullanılan değer değişmez
     (`LimitUp`).
  5. **Emir anı duvar gölgesi** (`BekleyeniUygula` erken dalı, s. 1043): süpürmeden önce bu turun `h.Duvar`'ı ve uzaklığı
     yeniden hesaplanır. Şu durumlarda `GOLGE UyumEmirAni: X (id) duvar tur arasinda eridi (D < k x emir) / uzaklik %u;
     gercek emirde gonderilmezdi` satırı ve `golge.csv` UYUM_EMIR_ANI satırı (id ile) yazılır:
     - `DuvarMinKat > 0 && h.Duvar < DuvarMinKat × emirTL`, ya da
     - uzaklık `ErkenUzaklikBinde`'yi aşıyor.
     Ayrıca `Kilitledik` pozisyonlar için (bugün hiç olmadı) aynı dosyaya bir satır yazılır.
- **Kategori:** izleme / gölge (log).
- **Normal günde davranış değişir mi:** Hayır.
- **Derleme riski:** Düşük.

### K2.9 → v1.28: Yalnız yeni giriş freni (gölge)
- **Senaryo:** S2.4 (S2.3'ün gece birikimi de dolaylı).
- **Yeni parametreler:**
  - `[Parameter(0)] GirisFreniModu`: 0 = gölge, 1 = uygula.
  - `[Parameter(25)] EndeksFrenBinde`: XU100'ün önceki kapanışa göre düşüşü (binde). 25 = −%2,5. 0 = kapalı.
- **Tetik.** `SeansIci` sonunda, 20 turda bir (`GunlukZararBak` ile aynı yerde). Üç koşul:
  - (i) **Günlük zarar:** `GunKZ() ≤ −GunlukZararLimitTL`. Bugünkü hesap.
  - (ii) **Maruziyet:** `AcikMaruziyet() + lot × tavan > ToplamMaruziyetMaksTL`. Emir anında, `BekleyeniUygula`'da.
  - (iii) **Endeks:** `Veri("XU100", Last) / _xu100Onceki − 1 ≤ −EndeksFrenBinde/1000`. `_xu100Onceki` hazırlık bilgi
    dosyasından gelir (s. 443). NaN ise "endeks freni kullanilamiyor" bir kez yazılır.
  - (i) ve (iii) günün geri kalanında `_frenNeden`'i kurar (ilk tetikte bir kez `GOLGE GirisFreni basladi: neden …,
    XU100 %x` satırı).
- **Eylem.** `BekleyeniUygula`'nın sınır kontrollerinde (s. 1022 sonrası):
  - Mod 1 ise ya da `RiskModu == 1` ise (mevcut davranış korunur), `X sinyal: giris freni (neden), girilmedi` ve
    `BugunGirdi = true`.
  - Mod 0 ise giriş yapılır ve **pozisyon kimliğiyle** `GOLGE GirisFreni: X (id) girildi; GirisFreniModu=1 olsaydi
    girilmezdi (neden)` satırı ve `golge.csv` GIRIS_FRENI satırı yazılır. Engellenecek her işlemin sonucu böylece id ile
    birleştirilebilir.
  - Mevcut `GOLGE Maruziyet` ve `GOLGE GunlukZarar` satırları kalır. Yeni satırlar onları tekrarlamaz, yalnız id ekler.
- **Felaket stopuyla ilişki:** `GirisFreniModu` çıkış yaptırmaz. `RiskModu` (felaket stopu + fren) ayrı kalır. Böylece
  Ali freni stopu açmadan açabilir. Savunucunun bu ayrımı doğru.
- **Kategori:** gölge parametre (Faz 2 öncesi açılması önerilir).
- **Normal günde davranış değişir mi:** Hayır (mod 0).
- **Derleme riski:** Düşük.

### K2.10 → v1.29: Kuyruk girişi gölgeleri (en az kilit süresi, açılış bölgesi) ve toplu iptal izi
- **Senaryo:** S2.7 (S2.2 ile bağlantılı).
- **Yeni parametreler:**
  - `[Parameter(0)] MinKilitSn`: kilit bu kadar saniye kesintisiz sürmeden kuyruk girişi yok. 0 = bugünkü davranış.
    Gölge referansı 60 sn (kod sabiti `GolgeMinKilitSn`).
  - `[Parameter(0)] KuyrukAcilisSaniye`: 10:00:00 + N sn'den önce kuyruk sinyali yok. Gölge referansı 30 sn.
- **Ne yapılacak:**
  1. **Uygulama dalı.** `SinyalBak` kuyruk dalında (s. 964-968), `OnayTur` kontrolünden sonra:
     - `MinKilitSn > 0 && (tr − h.KilitBas).TotalSeconds < MinKilitSn` ise `return` (bekle).
     - `KuyrukAcilisSaniye > 0 && tr < 10:00 + N sn` ise `return`.
     - `h.KilitBas` K2.1'den gelir.
  2. **Gölge (parametreler 0 iken):**
     - **Girişte:** `kilit_sn = tr − KilitBas` `golge.csv` MIN_KILIT TETIK satırına yazılır (id ile). Giriş 10:00:30'dan
       önceyse ayrıca KUYRUK_ACILIS satırı yazılır.
     - **Takip:** kilit `GolgeMinKilitSn` dolmadan biterse, `IZ Kuyruk bitti` anında `GOLGE MinKilit: X (id) kilit N sn
       surdu, MinKilitSn=60 olsaydi girilmezdi` ve `golge.csv` ARA satırı yazılır.
     - Kilit 60 sn'ye ulaşırsa bir kez `GOLGE MinKilit: X (id) kilit 60 sn surdu; MinKilitSn=60 ile giris onde A lot ile
       olurdu (gercek giris onde O)` yazılır. Aradaki fark, gecikmeli girişin dolum kaybının ölçüsüdür.
     - Sonuç: aynı gün çıkışta `Kapat` içinde SONUC satırı. Geceye kalanlar id ile birleştirilir.
  3. **Toplu iptal izi.** `KuyrukIlerlet`'in iptal hesabında (s. 1146) hesaplanan `iptal`, hissenin son 10 sn'lik iptal
     toplamına eklenir (K2.1 halka listesiyle ya da hisse başına küçük bir liste). Bu toplam 10 sn önceki kuyruğun
     %50'sini geçerse, kuyruktaki emir başına bir kez `UYARI toplu iptal: X (id) son 10 sn'de I lot iptal (kuyrugun %p'i),
     onde O` yazılır. Faz 2 iptal tetiği adayı. Şimdilik yalnız log.
- **Kategori:** gölge parametre + izleme.
- **Normal günde davranış değişir mi:** Hayır (iki parametre 0).
- **Derleme riski:** Düşük. Dikkat: `KilitBas` kilit bozulunca sıfırlanmamalı, bir sonraki kilit başında yenilenmeli
  (K2.1). `MinKilitSn > 0` iken `h.KilitSayac` mantığı (s. 966) aynen kalmalı.

### Paketin denetim notu (her sürümde hakem bakacak)
- `grep` ile emir çağrısı yok (`Send`, `Order`, `Buy`, `Sell`).
- Dört CSV'nin başlık sabitleri değişmemiş.
- Yeni `using` yok.
- Her yeni `[Parameter]` K2.6 varsayılan tablosunda.
- Mod parametreleri 0 iken `sanal_emirler.csv` içeriği v1.19 ile aynı olmalı. Tek fark, K2.1 ve K2.4'ün açıklama metni
  ekleri.

---

## 3. Ertelenenler

### Faz 2 ön koşulu (gerçek emirden önce şart, bu pakette yok çünkü sanalda karşılığı yok ya da emir kodu gerektiriyor)
| No | Konu | Senaryo | Gerekçe |
|---|---|---|---|
| F1 | Emir katmanı: gönderim, `OnOrderUpdate` durum makinesi, gerçek `FilledQty` → `dolan`, sanal model yalnız gölge | S2.6, S2.2, S2.14 | Emir kodu bu çalışmanın dışında. Robotun en büyük yeni modülü. |
| F2 | Açılışta ve yeniden başlatmada kurum mutabakatı (`GetRealPositions`, açık emirler); fark varsa yeni giriş durur | S2.6 | Yetim/hayalet pozisyonun tek çaresi. |
| F3 | İptal altyapısı ve sıra: iptal → `Canceled` onayı → satış; satıştan önce aynı hissedeki alış emirleri iptal | S2.2, S2.15 | K2.3'ün gerçek karşılığı. Yarış süresi F7'de ölçülecek. |
| F4 | Çıkış emirleri: tavandan sat (limit tavan, dolmayanı iptal edip alışlara), kapanışta taban limit, eşleşmezse D+1 açılışta | S2.1, S2.11 | K2.2 mod 1'in gerçek karşılığı. |
| F5 | "Satış bekliyor" durumu (taban kilidi, brüt takas, durdurma) ve akşam görevinin bu durumu tanıması | S2.3, S2.5, S2.9 | Yeni durum değeri, sütun değişmez. Akşam görevi önce hazırlanmalı. |
| F6 | Tedbirli hisse aday olmaz (KURALLAR §1 maddesi), kurumdan brüt takas kuralı yazılı | S2.5 | Brüt takasta çıkış planı geçersiz. |
| F7 | Paralel deneme: günde 1-2 küçük gerçek emir + sanal paralel, en az 2 hafta. Gecikme ve iptal yarışı ölçümü | S2.6, S2.2, S2.10 | `yetisir` varsayımının (1,5 sn) kalibrasyonu. |
| F8 | Erken bacak emir tipi kararı (hakem önerisi: Tavan + KİE), emirden hemen önce duvar kontrolü, KURALLAR §2, simülatör uyumu | S2.10 | KURALLAR §4 "tavan yaratmama" ilkesi. K2.8 gölgesi kanıt toplar. |
| F9 | Sabit üst sınırlar kodda (parametreyle aşılamaz), fiyat adımı `GetPriceStepForBistViop` | S2.13, S2.14 | K2.6 aralığı parametre hatasını yakalar. Faz 2'de kod sabiti olmalı. |
| F10 | Ret işleme, sermaye/nakit (T+2) planı | S2.14 | Kurum davranışı gerekiyor. |
| F11 | Geç başlatmada D+1 kararını derinlikten vermek (H6, `GecBaslatmaD1`) | S2.12 | Faz 2'de 7 pozisyonun gün boyu korumasız kalmaması için. Önce sonraki oturumda gölge (S1). |
| F12 | Felaket stopu açılacaksa satışın derinlikte kademe kademe ilerleyerek modellenmesi | S2.1 | K2.1'in "en iyi alışta L lot" alanı ön veri. |

### Robot dışı / işletim (Ali, akşam görevi, kurum)
| No | Konu | Senaryo |
|---|---|---|
| R1 | **Gölge değerlendirme betiği** (`canli_karsilastir.py` eki): günlerin `golge.csv` dosyaları + `pozisyonlar.csv` (id ile) → kural başına tetik sayısı, yanlış alarm oranı (18:00'de kilitli), `yetisir` oranı, Σ`fark_tl` (D+1 dahil), en büyük tek katkı. **Paketle birlikte yazılmalı.** Açma kararları buna dayanır. | S2.1, S2.2, S2.4, S2.7 |
| R2 | Yerel bekçi betiği (Görev Zamanlayıcı 09:45 / 10:05 / 17:55, `olaylar.txt` tazeliği → telefona bildirim) | S2.12 |
| R3 | Kurulum kontrol listesi: Windows Update aktif saatleri ve otomatik yeniden başlatma kapalı, uyku kapalı, Matriks otomatik başlatma/giriş, w32time eşitlemesi, UPS, mobil hat | S2.11, S2.12, S2.18 |
| R4 | VBTS tedbir listesi (`tedbir_<tarih>.csv`), 7 Ara'dan geriye işlemlerin tedbirli/tedbirsiz ayrıştırılması | S2.5 |
| R5 | Kurumdan yazılı bilgi: brüt takasta satış, emir paketinde iptal yasağı, bağlantı kopunca emir iptali, self-trade önleme, kapanış seansı emir tipleri | S2.5, S2.6, S2.11, S2.15 |
| R6 | Akşam/sabah KAP taraması → `gece_uyari_<tarih>.txt` | S2.3 |
| R7 | TavanKayit kaydıyla: EGEPO 9 Ara erimesinde işlem/iptal payı; Matriks'in durdurma ve toplama sırasında derinliği nasıl gösterdiği | S2.7, S2.9, S2.4 |
| R8 | Matriks test betiği: `GetSessionTimes`, `Open`, `LastTickTime`, `LimitDown` (oturum 01 açık konu 8) | S2.18, S2.19, S2.4 |
| R9 | Analizler (`strateji.py`, robot filtresiyle, ≥ 20 gün): baskı/erime/iptal ızgarası, XU100 −%2,5 günlerinde girişler, seri uzunluğu, erken kayma | S2.1, S2.2, S2.4, S2.10, S2.15 |
| R10 | Kriz günü talimatı: telefondan uzak masaüstüyle `DUR` dosyası | S2.4 |
| R11 | Hazırlık özet dosyası (satır, NaN, puan dağılımı, önceki günle fark) | S2.16 |

### Sonraki oturum (robot içi, bu pakete sığmadı ya da önce bu paketin verisi gerekiyor)
| No | Konu | Senaryo | Neden bekliyor |
|---|---|---|---|
| S1 | H5 düzeltmesi (geç başlatmada bayat pozisyon kontrolü) + `GecBaslatmaD1` gölgesi | S2.12 | Yalnız hata yolunda çalışıyor. Asıl savunma R2/R3. |
| S2 | `SonKilitDakika` gölgesi (18:00'de veri yoksa son bilinen kilit) + `SEANS_BITIS` elle seans bitişi dosyası | S2.11, S2.19 | K2.5'in 18:00 arıza satırları sıklığı göstersin. |
| S3 | Veri donması ve çakışan defterde karar dondurma (`DefterOk = false`) | S2.8, S2.4, S2.5 | K2.5 sayaçlarıyla yanlış alarm oranı görülmeden davranış değişmemeli. |
| S4 | `TedbirYukle` + `TedbirliAday` parametresi | S2.5 | R4 dosyası henüz yok. Biçimi kesinleşince. |
| S5 | `HazirlikFreni` parametresi, `egitim_sonu` boşken yedek (önce gölge) | S2.16 | K2.8 logları eşikleri doğrulasın. |
| S6 | PC saati / veri saati kayma ölçümü | S2.18 | R8 ile `LastTickTime` doğrulanmadan derleme riski var. |
| S7 | Gece maruziyet sınırının sıralı uygulanması (`GeceSinirModu`), sektör/tema yoğunlaşma sınırı | S2.3, S2.4, S2.15 | Kanıt yok, strateji tercihi. Sektör dosyası gerekiyor. |

---

## 4. Ali'nin kararları ve açma ölçütleri

Bütün gölgelerin ortak ölçütü: **en az 10 iş günü gölge verisi ve kurala özgü en az tetik sayısı.** Tetik sayısı
yetmezse süre 20 iş gününe uzar. Karar R1 betiğinin tablosuyla verilir. "Fark" maliyetsiz TL'dir (iki yolda da tek
satış). D+1/D+2 sonuçları id ile dahil edilir.

| Gölge (sürüm) | En az veri | Açma koşulu (hepsi) | Hakem beklentisi / önerisi |
|---|---|---|---|
| `ErimeCikisModu`, kural BASKI (v1.21) | 10 gün, ≥ 15 tetik | Σ`fark_tl` > 0 (D+1 dahil). En büyük tek işlem Σ'nin %50'sinden azını oluşturur. `yetisir = 1` oranı ≥ %70. Aynı dönemde `strateji.py` (R9) aynı yönde. | Simülatör başa baş ile hafif olumlu arasında (+1,6 / +10 bin TL, 7 gün). Açılırsa `ErimeYuzde = 0` ile açılsın. |
| `ErimeCikisModu`, kural ERIME (v1.21) | aynı | aynı | Simülatör zararlı (−1,2 / −11,6 bin TL). **Kapalı kalması beklenir.** Yalnız güçlü gölge kanıtıyla. |
| `IptalModu` (v1.22) | 10 gün, `yetisir = 1` olan ≥ 10 tetik | `yetisir = 1` olan tetiklerde Σ`fark_tl` < 0 (iptal net zarar önlüyor), kaçırılan D+1 kârı dahil. Tetiklerin yarısından fazlası yarış kaybı (`yetisir = 0`) ise açılmaz. | Simülatörde robot filtresiyle net −1,9 bin TL. Şu an kanıt yok. Gölge önce `yetisir` gerçekliğini gösterecek. |
| `GirisFreniModu` (v1.28) | 10 gün | Normal günlerde endeks freni ≤ 1 gün tetiklenmiş olmalı (gürültü değil). Engellenecek girişlerin Σ sonucu belirgin pozitif değil. | **Faz 2'ye geçerken 1 yapılması önerilir.** Çıkış yaptırmaz, kârlı pozisyonu kesmez. Sanal fazda açıp açmamak Ali'nin tercihi. |
| `MinKilitSn` / `KuyrukAcilisSaniye` (v1.29) | 10 gün, ≥ 20 kuyruk girişi | "Girilmezdi" grubunun (kilit 60 sn dolmadan bozulan) Σ sonucu negatif ve mutlak değeri, "60 sn sonra daha arkadan girilirdi" grubunda dolum kaybıyla kaçacak tahmini kârdan büyük. | Simülatörde +2,7 bin TL (6 olay). Yön olumlu, kanıt az. `OnayTur` kararıyla birlikte verilmeli. |
| Veri donması / çakışan defter freni (sonraki oturum S3) | 10 gün | Sıfır yanlış alarm (donuk uyarısı gerçek bir kesintiyle eşleşmeli) | Yanlış alarm yoksa sonraki sürümde karar dondurma eklenir. |
| Önceki oturumdan süren gölgeler: `OnayTur`, `RiskModu`, `AyniHisseAcikkenGiris`, `KapanisTavanKontrol` | — | Oturum 01 raporundaki gibi | Değişmedi. `AyniHisseAcikkenGiris` için 2 haftalık gölge süresi bu oturumun sonunda doluyor. Karar bir sonraki oturum gündemine. |

Ali'nin ayrıca vermesi gereken kararlar (ölçüte bağlı değil, tercih):
1. **Paketin sırası** onaylanıyor mu? Hakem önerisi: K2.1-K2.3 önce, çünkü gölge verisi ne kadar erken başlarsa açma
   kararı o kadar erken verilir.
2. **Faz 2 erken emir tipi:** Tavan + KİE (hakem önerisi) ya da Tavan + GÜN. KİE seçilirse KURALLAR §2'deki "kalanı
   kuyruğa girer" ifadesi ve simülatör buna göre değişir.
3. **Tedbirli hisse politikası:** Faz 2'de aday olmasın (hakem önerisi). Sanal fazda izlenmeye devam etsin.
4. **Gece maruziyeti:** 9 Ara'daki gibi 350 bin TL'yi geceye taşımak kabul mü? Sınır uygulanacaksa (S7) hangi sırayla?
5. **Faz 2 başlangıç tutarı:** pozisyon başı (ör. 5.000 TL) ve günlük gerçek emir sayısı (ör. 1-2).

---

## 5. Faz 2 kontrol listesi

Gerçek emre geçiş ancak aşağıdakilerin hepsi işaretlenince ve **Ali yazılı onay verince** yapılır.

**Sanal faz**
- [ ] v1.29 (ya da sonrası) ile **en az 10 kesintisiz iş günü** sanal çalışma. Bekçi uyarısı ve `IKINCI ORNEK` / veri
      kaybı uyarısı olmayacak.
- [ ] Bu 10 günde `HATA`, `UYARI pozisyonlar.csv`, `UYARI veri akisi donuk` satırlarının her biri incelenmiş ve
      açıklanmış.
- [ ] R1 gölge raporu en az bir kez üretilmiş. K2.2, K2.3 ve K2.9 kararları verilmiş (açık ya da bilerek kapalı).
- [ ] Sanal kâr, K2.4 etiketli satışlar (satılamazdı / eşleşme yok / bayat fiyat) ve R4 tedbirli işlemler ayrılarak
      yeniden okunmuş ("gerçekleşebilir sanal kâr").
- [ ] `tur` süresi (nabız): ortalama ve en uzun tur kabul edilebilir. `>500 ms` turlar seyrek.

**İşletim**
- [ ] R3 kurulum listesi uygulanmış (Windows Update, uyku, otomatik başlatma, saat eşitlemesi, UPS, yedek hat).
- [ ] R2 bekçi çalışıyor. Telefona deneme bildirimi gelmiş.
- [ ] R10 kriz talimatı: telefondan `DUR` koyma denenmiş.
- [ ] Yarım gün listesi (`yarim_gunler.txt`) BIST 2027 takvimiyle doğrulanmış.

**Kurum (R5, yazılı)**
- [ ] Brüt takas ve emir paketi kuralları, bağlantı kopunca emirlerin durumu, self-trade önleme, kapanış seansı emir
      tipleri, emir başına lot/tutar sınırları, alım gücü ve T+2 takas.

**Kod (Faz 2 ön koşulları)**
- [ ] F1 emir katmanı. F2 mutabakat (fark varsa yeni giriş durur).
- [ ] F3 iptal sırası (iptal onayı → satış). F4 çıkış emirleri (tavandan sat, kapanışta taban limit, D+1 yedeği).
- [ ] F5 "satış bekliyor" durumu ve akşam görevinin bu durumu tanıması.
- [ ] F6 tedbirli hisse aday değil (KURALLAR §1).
- [ ] F8 erken emir tipi kararı uygulanmış, emirden hemen önce duvar kontrolü yapılıyor.
- [ ] F9 kodda sabit üst sınırlar (pozisyon TL, açık, günlük). K2.6 örnek kilidi çalışıyor.
- [ ] F10 ret işleme. F11 geç başlatmada D+1 kararı.
- [ ] `GirisFreniModu = 1`.
- [ ] Gerçek emir kodu ayrı bir parametreyle (`GercekEmir = 0` varsayılan) açılıyor. Kapalıyken robot birebir sanal
      davranıyor.

**Paralel deneme (F7)**
- [ ] En az 2 hafta, günde 1-2 gerçek emir, küçük tutar (Ali'nin belirlediği), sanal robot paralel.
- [ ] Her akşam gerçek ve sanal karşılaştırması: dolum, fiyat, gecikme. `yetisir` eşiği ölçülen gecikmeyle
      güncellenmiş.
- [ ] Mutabakat farkı sıfır (ya da her fark açıklanmış).

**Onay**
- [ ] Ali'nin onayı. Başlangıç tutarı ve ilk günlerin üst sınırı yazılı.
