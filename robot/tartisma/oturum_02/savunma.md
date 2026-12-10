# Oturum 02: Savunma (robot kötü senaryolarda ne yapar)

Taban sürüm: **TavanRobot v1.19** (`robot/TavanRobot.cs`, 1588 satır). Satır numaraları bu dosyaya göredir. Kod
değiştirilmedi. Her senaryoda davranış kodun izi sürülerek yazıldı. Canlı örnekler `/mnt/project-files/robot/canli/2026-12-07..10/`
dosyalarından alındı. Bu çıktıları eski sürüm (v1.2 civarı) üretti. Davranış farkı olan yerlerde not düşüldü. Simülatör
kanıtı `/mnt/project-files/strateji/<gün>/strateji_islemler.csv` dosyasından geliyor (2-10 Ara, derinlikli
`kayit/strateji.py`). Bu dosyayı `tahmin/puanlar/<gün>.csv` ile birleştirip robotun kuyruk filtresiyle (puan_degme ≥ 0,75
ve açılış > %2) yeniden hesapladım. Hesap bu dosyanın yazımı sırasında yapıldı, ayrı dosya olarak kaydedilmedi.

---

## Ali için kısa özet

Robotun bugünkü hali tek cümleyle şöyle: **kilitli bir pozisyona girdikten sonra 18:00'e kadar hiçbir şey yapmıyor.**
Kuyruğun eridiğini görüyor (her 0,5 sn'de alış kuyruğunun lotunu okuyor), ama bu bilgiyi ne log'a yazıyor ne de bir
karar için kullanıyor. En tehlikeli beş senaryo ve bugünkü durum:

1. **S2.1 tavan erimesi:** Robot erimeye tepki vermiyor. Kuyruk bitip fiyat düşse bile pozisyonu akşam kapanış
   seansında satıyor. Felaket stopu yalnız gölgede ve ancak kuyruk bittikten sonra tetiklenir.
2. **S2.2 kısmi dolumdan sonra tavanın çözülmesi:** Robot kalan emri iptal edemiyor. Tavan çözüldüğü anda 1000 lotun
   tamamını tavandan almış sayıyor. Bu, borsanın fiyat-zaman önceliğiyle uyumlu. Yani sanal sonuç doğru, ama koruma yok.
3. **S2.5 VBTS (brüt takas / tek fiyat):** Robot hissenin tedbirli olup olmadığını bilmiyor. Brüt takastaki bir
   pozisyonu, gerçekte satılamayacağı halde kapanışta "satılmış" sayıyor. Faz 2'den önce mutlaka çözülmeli.
4. **S2.6 robot ile kurum arasında durum ayrışması:** Robotta kurumla mutabakat hiç yok, çünkü emir katmanı yok. Faz 2'nin
   ilk şartı bu.
5. **S2.3 / S2.4 gece şoku ve sistemik çöküş:** Gece maruziyeti ve günlük zarar sınırı yalnız log yazıyor. Robot
   çöküş sırasında yeni girişe devam eder. Taban kilidinde "satıldı" sayıyor.

Robotun bugün **doğru yaptığı** şeyler: bozulmada kalan kuyruk emrini en kötü anda dolmuş saymak (gerçekçi), dosyanın
yok olmasına karşı kurtarma (v1.16), okuma hatasında karar vermemek (v1.3), 18:00'de 60 sn'lik son geçerli görüntü (v1.8).

Eleştirmenin **abarttığı** yerler: UFUK bir kilit erimesi değil, kilit hiç oluşmadan yapılmış bir erken giriş ve v1.19 bu
işleme girmezdi. "Collection was modified" hataları bayat veri değil, v1.3'te kapandı. Sanal süpürme sinyal turunun değil
bir sonraki turun defteriyle hesaplanıyor. Kendi emrimizle eşleşme ancak emrimiz kuyruğun önündeyse mümkün.

**Önerimin özü:** (1) kârı kesmeyen sağlamlık düzeltmeleri hemen yapılsın: ikinci örnek kilidi, satır düzeyinde dosya
kurtarma, veri donması algısı, "satılamazdı" etiketi. (2) Erime/baskı çıkışı ve kalan emrin iptali şimdilik **gölge
satır** olarak eklensin. Simülatörde, robotun filtresiyle 7 günde baskı çıkışı tut'a göre +1,6 ile +10 bin TL arası,
%30 erime çıkışı ise −1 ile −12 bin TL. Bu veriyle karar verilemez. (3) Faz 2'den önce şunlar şart: emir katmanı,
kurumla mutabakat, tedbir listesi, iptal altyapısı ve yeni giriş freni.

---

## Genel tespitler (birden çok senaryoya dokunanlar)

**G1. Gün içi turun sırası.** `OnTimer` (s. 301) her 500 ms'de çalışır. Önceki tur bitmediyse yeni tur atlanır ve
`_atlananTur` sayacı artar (s. 304). Seans içinde (10:00 ile `_surekliBitis` arası, s. 328) `SeansIci` (s. 779) aday ve açık
pozisyonu olan her hissede sırayla şunları yapar:
- `DefterOku` (s. 791): derinlik kopyası, doğrulama, `Kilit` / `AlisLot` / `Son` güncellemesi.
- Defter okunamadıysa o hissede başka hiçbir şey yapılmaz (s. 793).
- `GolgeOnayBak`.
- `KuyrukIlerlet` (s. 795): yalnız `EmirKalan > 0` olan bugünkü emirler.
- `FelaketStopBak` (s. 796): gölge.
- `BekleyeniUygula` ya da `SinyalBak`.

Her 20 turda (≈10 sn) `GunlukZararBak` çalışır (s. 815). 10:30'da `Satis1030` (s. 331), 18:00'de `SeansSonu` (s. 332),
18:08:30'da `KapanisOku` (s. 333).

**G2. Dolmuş pozisyon için gün içi çıkış dalı yok.** Kodda pozisyonu gün içinde kapatan tek yol `FelaketStopBak`'ın
`RiskModu == 1` dalı (s. 870-876). Varsayılan `RiskModu = 0` (s. 117), dolayısıyla bu yol yalnız bir kez "GOLGE FelaketStop"
satırı yazar (s. 877-881). `KuyrukIlerlet` dolmuş pozisyonları döngüye bile almaz (s. 1089 filtresi `EmirKalan > 0 || EmirKalanK > 0`).

**G3. Sanal satışlar "satılabilir mi" diye bakmıyor.** `Kapat` (s. 1311) her çağrıldığında verilen fiyattan tam lotla
SATIS yazar. Çağıranlar şunlar:
- `AcilisSonrasi` az likit dalı, açılış fiyatıyla (s. 642).
- `Satis1030`, `Last` ile (s. 1175).
- `KapanisOku`, `CikisFiyati` ile (s. 1262-1264).
- `SeansSonu` kaçırılan D+1/D+2 dalları (s. 1233, 1240).

Hiçbiri o anda alış tarafında alıcı olup olmadığına, ya da kapanış seansında eşleşme olup olmadığına bakmıyor.

**G4. Robot seans durumunu bilmiyor.** Sürekli işlem, emir toplama (açılış/kapanış/tek fiyat/durdurma sonrası) ve
durdurmayı ayıran hiçbir alan kullanılmıyor. Boş defter turu atlatır (s. 917). Bütün izlenen hisselerde 5 dk boş defter
olursa yalnız uyarı yazılır (s. 804-813). Matriks'te `GetSessionTimes` var (teknik doküman s. 30), ama doğrulanmadı
(oturum 01 açık konu 8).

**G5. Faz 2 için kodda hiçbir emir altyapısı yok.** Ne emir gönderme, ne `OnOrderUpdate`, ne `GetRealPositions`, ne
`SendCancelOrder` var. Bu bilinçli bir tercih (s. 1-3: "EMIR GONDERMEZ"). Bu yüzden aşağıdaki her "Faz 2'de" bölümü bir
tasarım önerisidir. Dokümanda bu işlerin API'leri mevcut: `OnOrderUpdate(IOrder)` ve `OrdStatus.PartiallyFilled / Canceled /
Rejected`, `FilledQty`, `LeavesQty` (s. 24-25); `GetRealPositions()` / `OnRealPositionUpdate` (s. 26); `SendCancelOrder`,
`SendLimitOrder(..., TimeInForce)`, `SendReplaceOrder` (s. 33-34); `GetPriceStepForBistViop` (s. 30). Emir tipleri
dokümanı §3.6: "emir miktarı emir sırasını kaybetmeden azaltılabilir".

---

## Kritik

### S2.1: Kilitli pozisyonda tavan erimesi (Ali'nin 1. örneği)

**Ali'ye sade cevap.**
Bugün robot şunu yapar: 11:05'te 4.132 lot dolduktan sonra robot bu pozisyonu yalnız "açık" diye tutar. 14:20'de kuyruk
30 milyondan 6 milyona inerken robot her yarım saniyede kuyruğun lotunu okur, ama hiçbir şey yazmaz ve hiçbir şey
yapmaz. 14:22'de kuyruk bitip fiyat 11,60'a inince de bir şey yapmaz. Fiyat 11,25'in altına inince bir kez "felaket
stopu olsaydı şu fiyattan satardık" diye gölge satırı yazar. 18:00'de "kilitli değil" der, 18:08:30'da 10,10'dan "satar".
Sonuç: ≈ −8.260 TL (maliyetle ≈ −8.330 TL).

Önerdiğim plan şu: (1) Hemen bir **gölge erime/baskı satırı** eklensin. Kilitli pozisyonda son 30 sn'de tavandan satılan
lot, kalan kuyruğun %30'unu geçerse "şimdi tavandan satsaydık 12,10'dan satardık" yazsın. Gün sonunda bunun kârını ya da
zararını da yazsın. (2) Bu çıkışı gerçekten açmak senin kararın. Simülatörde aynı kural robotun hisselerinde 7 günde
küçük bir kazanç gösteriyor, ama tutan tavanları da sattırıyor (KTLEV 8 Ara bu kuralla 1 saniyede satılırdı). 2-3 hafta
gölge veri gerekli.

**Robotun bugünkü davranışı (v1.19, sanal), adım adım.**
1. 11:05, giriş turu: `SinyalBak` ilk kilitte `Bekleyen = 2` yapar (s. 964-970). Bir sonraki tur `BekleyeniUygula` kuyruk
   emrini açar (s. 1065-1069; `Onumuzde = AlisLot` = 30 M). Senaryoda emir doldu. Bu, `KuyrukIlerlet`'te öndeki lot işlemle
   eriyip "kuyruktan N lot doldu" yazılmasıyla olur (s. 1113-1128). `EmirKalan = 0` olunca durum "acik" (s. 1123).
2. Bundan sonra her tur `DefterOku` `h.AlisLot`'u (tavandaki alış lotu = kalan kuyruk) ve `h.Kilit`'i günceller (s. 924-926).
   **Ama** `KuyrukIlerlet` bu pozisyonu döngüye almaz (s. 1089: `EmirKalan > 0 || EmirKalanK > 0` şartı). Kötümser model
   (v1.10) kendi kalanını henüz doldurmadıysa, döngüye yalnız `EmirKalanK` için girer ve "GOLGE KotumserDolum" satırı yazar.
   Erime için hiçbir satır yazılmaz.
3. 14:20-14:21:30 (kuyruk 30 M → 6 M): **log yok, karar yok.** `AlisLot` yalnız giriş anında `giris_defter.csv`'ye yazılır
   (s. 1341-1363). Eleştirmenin 1. sorusunun cevabı açıkça şu: **hiçbiri.**
4. 14:22, kuyruk bitti: en iyi alış tavanın altına iner. `DefterOku`'da `Kilit = false` olur, `BozukSayac` artar (s. 926-929).
   Dolmuş pozisyon için bunun bir sonucu yok. Bozulmada yapılan dolum yalnız `EmirKalan > 0` için çalışır (s. 1098-1110).
5. `FelaketStopBak` (s. 860) her tur `h.Son` (Last) ile ortalama maliyetin %7 altını karşılaştırır. 12,10 × 0,93 =
   **11,253**. 14:22'de 11,60 olduğu için tetiklenmez. Fiyat 11,25'e indiği ilk turda **bir kez**
   "GOLGE FelaketStop: ... RiskModu=1 olsaydi <en iyi alis>'den satilirdi" yazılır (s. 877-881). Satış olmaz.
6. 18:00 `SeansSonu`: `biliniyor = true`, `kilitli = false` (s. 1196-1197), dolayısıyla durum "kapanista satilacak" (s. 1217).
7. 18:08:30 `KapanisOku`: `CikisFiyati` = `Last` = 10,10. `Kapat` "tavanda kapanmadi -> kapanis seansi" (s. 1257-1264).

**Faz 2'de ne olur.** Bugünkü kodla aynı akış olur, ama 7. adımda gerçek bir kapanış seansı satış emri gönderilmesi gerekir.
Bu emir kodu yok (G5). Felaket stopu açılsa bile (`RiskModu = 1`) en iyi alıştan **tam lotu tek fiyattan** satmış sayar
(s. 867, 874). Kuyruk bittikten sonra alış tarafı ince olabilir, gerçek satış daha aşağıdan olur.

**Eleştirmene itiraz.**
- **UFUK (7 Ara) bir kilit erimesi örneği değil.** Canlı kayıtta "erken: 423 lot supuruldu, ort 116" var, tavan 118,1. Emir
  satış kademelerinden doldu, pozisyon hiç kuyrukta olmadı. Simülatörde de UFUK 7 Ara'da kilit oluşmadı: erken kural "stop"
  ile 10:12:07'de 112,55'ten çıkıyor (`strateji/2026-12-07/strateji_islemler.csv`). Ayrıca v1.19 bu girişi yapmazdı:
  10:00:31 girişini `ErkenAcilisSaniye = 30` engeller (s. 978; `v119_test/RAPOR.md`). UFUK bir erken bacak riski
  örneği. Kilitli pozisyonda erime örneği değil.
- **DSTKF (4 Ara) doğru bir örnek.** Simülatörde "kilitte gir, tut" −10.686 TL, "bozulmada sat" −1.845 TL.
- **"Kuyruk bitmeden tavandan çıkılsaydı zarar ≈ −75 TL" sonradan bakınca doğru, önceden bilinemez.** Eleştirmenin kendi
  karşı kanıtı KTLEV 8 Ara bunu gösteriyor. Simülatörde aynı işlemde erime çıkışı emri 15:18:35'te, baskı çıkışı 15:18:34'te
  iptal ettiriyor. Canlıda bu işlem +3.129 TL getirdi.

**Önerilen savunma (tasarım).**
1. **(b) Gölge erime/baskı satırı.**
   - Yer: `SeansIci` içinde `FelaketStopBak` yanına yeni `ErimeBak(h, tr)`.
   - Kapsam: `Dolan > 0`, `Durum != kapandi` ve `h.Kilit` olan her pozisyon, bugünkü girişler ve "D+1 tavanda acti" dahil.
   - Veri: robotta zaten var. Kilitliyken bütün işlemler tavandan ve satıcı yönlü olur, çünkü satış tarafı boş. Dolayısıyla
     `TotalSize` artışı (`KuyrukIlerlet`'in `dv`'si, s. 1086) "tavana satılan lot"tur.
   - Hisse başına son 30 sn'lik (`ErkenSaniye` ile aynı pencere) satış toplamı için bir halka liste tutulur.
     `h.ZirveLot` = kilit içi en büyük `AlisLot`.
   - Ölçüler: `baski = satis30 / AlisLot`, `erime = 1 − AlisLot / ZirveLot`, `bitis_sn = AlisLot / (satis30 / 30)`.
   - Tetik (strateji.py varsayılanlarıyla aynı, karşılaştırılabilir olsun diye): `baski ≥ 0,3` ya da `erime ≥ %30`.
   - Eylem: pozisyon başına günde bir "GOLGE Baski/Erime: X (id) kuyruk A→B, 30 sn satis C (oran), bitis ~N sn; tavandan
     satsaydik F" satırı. `KapanisOku`'da (ya da D+1 çıkışında) "GOLGE Erime sonuc: tavan F, gercek cikis G, fark ±TL"
     satırı.
   - Yeni parametre `ErimeCikisModu = 0` (yalnız gölge). Dosya biçimleri değişmez.
2. **(a) Erime izi.** Aynı fonksiyon, kilitli pozisyonu olan hissede kuyruk ilk kez %50 azaldığında ve kuyruk bittiğinde
   (kilit → bozuk geçişinde) birer "Kuyruk: X ... HH:mm:ss" satırı yazsın. Bunun amacı H1/H3 hipotezlerini robotun kendi
   kaydıyla da test edebilmek. Davranış değişmez.
3. **(c) Faz 2:** çıkış emri altyapısı. "Tavandan sat" emri limit fiyat = tavan, süre GÜN olmalı. Kilit sürerken kuyruğun
   önündeki alıcılarla hemen eşleşir (fiyat-zaman önceliği). Kuyruk biterse kalan kısım tavanda satışa yazılır ve
   beklemeye başlar. Bu yüzden emir gönderildikten 1-2 tur sonra dolmamış kısım iptal edilip en iyi alışlara satılmalı.
   Felaket stopu açılırsa satış derinliği yürüyerek (alış kademelerini sırayla tüketerek) modellenmeli. Bugünkü
   tek fiyattan tam lot iyimser.

**Maliyet ve kanıt.**
- KURALLAR §6: "İlk bozulmada sat, erime, baskı çıkışları: gerçekçi fiyatla başa baş ya da 3-4 günlük veri". `derin/RAPOR.md`
  E1: kilitli dakika satış akışı AUC 0,59, uyarıda satmak kazandırmıyor (1 dk veri). `gecmis_analiz/RAPOR.md`: %0,5'lik
  stop tutanlarda kazancı %3,0'dan %1,0'a düşürüyor. `derin/DENEYLER.md`: 5 dk kilitten sonra bozulanların %57-63'ü yine
  tavanda kapanıyor.
- **Derinlikli simülatör, robotun kuyruk filtresiyle (puan ≥ 0,75, açılış > %2), 2-10 Ara, 26 hisse-gün:**

  | Çıkış (kilitte gir) | Tut'a göre fark, 7 gün | 10 Ara hariç (21) |
  |---|---|---|
  | bozulma | +7,1 bin TL | +0,3 bin TL |
  | bozulma + baskı (0,3) | +10,1 bin TL | +1,6 bin TL |
  | bozulma + erime (%30) | −1,2 bin TL | −11,6 bin TL |
  | 60 sn kilit bekle, tut | +2,7 bin TL | +2,7 bin TL |

  10 Ara kapanışla değerlendi, yani geceye kalan kilitliler ≈ 0 sayıldı. Bu tut aleyhine bir yanlılık.
- Baskı çıkışının kazandırdıkları: DSTKF 4 Ara +8,8 bin, BIGEN 10 Ara +9,0 bin, POLHO 4 Ara +7,4 bin, PKART 7 Ara +2,7 bin.
  Kaybettirdikleri: BIGEN 9 Ara −4,9 bin, HEDEF 9 Ara −3,4 bin, KTLEV 7/8/9 Ara −2,3 / −1,4 / −2,3 bin, UFUK 4 Ara −1,9 bin.
- Filtresiz evrende (145 olay) baskı çıkışı tut'a göre +35,8 bin TL. Robotun filtresi bu kazancın çoğunu zaten alıyor.
- **Sonuç:** erime (%30) zararlı, baskı başa baş ile hafif olumlu arasında, örneklem çok küçük. Gölge doğru adım.

**Kategori:** (b) gölge çıkış · (a) erime izi logu · (c) Faz 2 çıkış emri altyapısı.
**Öncelik:** 1 (gölge ve log hemen; açma kararı H1 testi ve 2-3 hafta gölgeden sonra).

---

### S2.2: Kısmi dolumdan sonra tavanın çözülmesi (Ali'nin 2. örneği)

**Ali'ye sade cevap.**
Bugün robot şunu yapar: 15:40'ta 1.000 lotluk kuyruk emrini açar (önde 2 M). 15:52'deki satış dalgasında öndeki lot
bitince "kuyruktan 300 lot doldu" yazar. Kalan 700 lot kuyrukta bekler. Tavan çözüldüğü turda (en iyi alış tavanın altına
iner) "kilit bozulurken kalan 700 lot doldu" yazar ve 700'ü de **tavandan** almış sayar. 18:00'de "kilitli değil" der,
18:08:30'da 1.000 lotun hepsini kapanış fiyatından satar. Bu borsa kuralıyla uyumlu: iptal etmediysek tavanın altında
işlem olabilmesi için 700 lotumuzun da dolması gerekir. **Robotun 700'ü iptal etme kararı yok.**

Önerdiğim plan şu: (1) Hemen bir **gölge "iptal olsaydı" satırı** eklensin. Kuyruktaki her emirde öndekinin bitmesine
5 sn'den az kaldığında, ya da son 30 sn'deki satış kalan kuyruğun %30'unu geçtiğinde, "şimdi iptal etseydik kalan 700 lot
dolmazdı" yazsın. Gün sonunda tavan tuttuysa "kaçırılan kâr", bozulduysa "kaçınılan zarar" yazsın. (2) Faz 2'den önce
iptal altyapısı kurulsun. Sıra şöyle olmalı: önce iptal onayı (`OnOrderUpdate` Canceled), sonra elde kalan 300 lot için
karar. (3) İptali gerçekten açmak senin kararın. Simülatörde robotun hisselerinde baskı tetikli iptaller 7 günde 7,4 bin TL
zarardan kurtarıp 9,4 bin TL kârı kaçırdı. Yani tek başına iptal şu an kazandırmıyor.

**Robotun bugünkü davranışı (v1.19, sanal), adım adım.**
1. 15:40: `BekleyeniUygula` kuyruk dalı: `EmirKalan = 1000`, `Onumuzde = AlisLot` (2 M), SANAL ALIS (s. 1065-1068).
   `EmirKalanK` / `OnumuzdeK` kötümser model için kopyalanır (s. 1070).
2. 15:52, her tur `KuyrukIlerlet` (s. 1083):
   - `satici = dv` yalnız önceki tur kilitliyse sayılır (s. 1112).
   - Önce `Onumuzde` erir (s. 1116-1117), artan işlem bizim emri doldurur (s. 1119-1127): "kuyruktan 300 lot doldu
     (onde_once …, islem …, onde_sonra 0, iptalle dusulen toplam …, kotumser modelde kalan …)".
   - Kalan `EmirKalan = 700`, durum "kuyrukta" kalır.
   - Tavandaki lot işlemden fazla azalırsa fark iptal sayılır ve önümüzdekinden orantılı düşülür (s. 1144-1151).
3. Bozulma turu: `tavanda = false` (s. 1088). `OnayTur = 1` olduğu için `BozukSayac ≥ 1` yeterli (s. 1100).
   `p.Dolan += 700; p.Tutar += 700 × tavan` (s. 1105). "kilit bozulurken kalan 700 lot doldu (onde kalan 0, en iyi alis …)"
   (s. 1107). Durum "acik".
4. Bir sonraki tutarlı görüntüde `GolgeOnayBak` en iyi alış yeniden tavandaysa "OnayTur=2 olsaydi o turda dolmus
   sayilmazdi" yazar (s. 894-899).
5. 18:00 `SeansSonu`: iptal edilecek kalan yok. "Kuyruk modeli: iyimser dolan 1000/1000, GOLGE kotumser dolan 1000/1000"
   (s. 1205-1207). `kilitli = false`, durum "kapanista satilacak" (s. 1217).
6. 18:08:30: 1.000 lot `Last`'tan SATIS (s. 1262-1264).

**Faz 2'de ne olur.** Kodla aynı: iptal kararı yok, 700 lot gerçekten dolar. Kurumdan gelen kısmi dolum (`OnOrderUpdate`
`PartiallyFilled`, `FilledQty = 300`) robotun kendi modelinden farklı olabilir. Bu bilgi bugün hiçbir yere bağlı değil (S2.6).

**Eleştirmene itiraz.** Yok, senaryo ve borsa mantığı doğru. Yalnız iki ek bilgi:
- **İptal yarışı.** Tepki süresi kabaca şunların toplamı: tur (≤ 0,5 sn) + veri gecikmesi + Matriks → kurum → borsa.
  Bunu 1-1,5 sn sayarsak, iptalin yetişmesi için önümüzde en az `hız × 1,5 sn` lot kalmış olmalı. EGEPO'da (≈ 80.000 lot/sn)
  bu ≈ 120.000 lot, KTLEV 8 Ara'da (≈ 500.000 lot/sn) ≈ 750.000 lot eder. Tur süresinin gerçek değeri v1.15 nabız
  satırlarıyla (ort / en uzun ms) ölçülecek. Canlı çıktılar eski sürümden olduğu için bu değer henüz yok.
- **Simülatörde EGEPO'yu hiçbir çıkış kuralı kurtaramadı.** Bozulma, erime ve baskı kurallarının hepsi aynı sonucu veriyor:
  "10:00:23 kilit bozulurken kalan 12853 lot doldu", −3.390 TL (`strateji/2026-12-09`). Erime görüntü aralığından hızlı oldu.
  Bu hızda savunma girişten önce yapılmalı (S2.7), iptalle değil.

**Önerilen savunma (tasarım).**
1. **(b) Gölge kalan emir iptali.**
   - Yer: `KuyrukIlerlet` kilitli dalı (s. 1111-1156 arası).
   - Her emir için tur başı erime hızı: `hiz = (OncekiAlisLot − AlisLot) / dt`. Bu hem işlemi hem iptali kapsar.
     `dt`, `SonGecerliZaman` farkından hesaplanır. Son 5 sn'nin ortalaması kullanılır.
   - `bitis_sn = Onumuzde / hiz`.
   - Tetik (biri yeterli): `bitis_sn < IptalBitisSn` (yeni parametre, varsayılan 5), ya da S2.1'deki `baski ≥ 0,3`.
   - Eylem: emir başına bir kez "GOLGE KuyrukIptal: X (id) kalan EmirKalan lot, onde Onumuzde, hiz H lot/sn, bitis ~N sn;
     iptal olsaydi kalan dolmazdi". `p.GolgeIptalKalan = EmirKalan` bellekte tutulur, dosyaya yazılmaz.
   - Sonra şu satırlardan biri yazılır:
     - Bozulma dolumunda: "GOLGE KuyrukIptal sonuc: N lot dolmazdi".
     - Tetikten sonra kilit sürüp emir kuyruktan dolarsa: "... N lot iptal edilmis olurdu (tutan tavan)".
     - `KapanisOku`'da TL karşılığı: `N × (tavan − kapanış)` ya da D+1 değeriyle.
   - Varsayılan davranış değişmez.
2. **(a) Log eksiği.** Bozulma DOLUM açıklaması (s. 1107) girişteki önde lotu, `IptalToplam`'ı ve girişten bu yana geçen
   saniyeyi yazmıyor. v1.10 bunları yalnız kuyruktan dolumda yazıyor (s. 1125-1126). Eleştirmenin S2.7 1. sorusu bu yüzden
   bugünkü loglarla cevaplanamıyor. Üç alan eklensin.
3. **(c) Faz 2: iptal altyapısı ve sıra.**
   - (i) `SendCancelOrder(clOrdId)`.
   - (ii) `OnOrderUpdate`'te `PendingCancel` → `Canceled` gelene kadar pozisyon "iptal bekliyor".
   - (iii) `Canceled` gelirse `FilledQty` esas alınır (300). `Filled` gelirse yarış kaybedilmiştir (1000).
   - (iv) Elde kalan için çıkış kararı S2.1 kuralına bağlı. Satış ancak iptal onayından sonra gönderilir, kendi emrimizle
     eşleşme ihtimali kalmasın diye (S2.15).
   - İptal yerine `SendReplaceOrder` ile miktar azaltmak sıra kaybettirmez (emir tipleri §3.6), ama yarışı hızlandırmaz.

**Maliyet ve kanıt.**
- `tahmin/RAPOR.md`: ilk kilitte emir tutanların %71'inde, bozulanların %100'ünde doldu. Ters seçim doğrulanıyor.
- Simülatör (robotun filtresi, 7 gün): baskı tetikli **iptaller** 5 olayda 7.442 TL zarardan kurtardı (POLHO 4 Ara),
  9.372 TL kârı kaçırdı (BIGEN 9 Ara 4.916, UFUK 4 Ara 1.949, KTLEV 8 Ara 1.388, SARAE 9 Ara 1.120).
- Filtresiz evrende (70 iptal) iptaller net +23,6 bin TL kurtarıyor. Robotun filtresiyle net −1,9 bin TL.
- Yani iptal tek başına robotun kümesinde kanıtlı değil. Önce gölge.

**Kategori:** (b) gölge iptal · (a) bozulma DOLUM logu · (c) Faz 2 iptal altyapısı ve emir sırası.
**Öncelik:** 1.

---

### S2.3: Gece kötü haber, D+1 tabanda açılış ve taban kilidi yüzünden satamama

**Robotun bugünkü davranışı (v1.19, sanal).**
- **D+1 açılış seansında tabanda eşleşirse** (10:00, `AcilislariBelirle` → `AcilisSonrasi`, s. 600 ve 621): `TavandaActi`
  false.
  - Az likitse `Kapat(p, tr, h.Acilis, "D+1 acilis seansi (az likit)")`: taban fiyatından tam lot "satıldı" (s. 642).
  - Likitse durum "10:30 satilacak" (s. 641). 10:30'da `Satis1030`, `Last` (taban) ile `Kapat` (s. 1169-1175). **Derinlikte
    alıcı olup olmadığına hiçbir dalda bakılmıyor** (G3). Eleştirmenin 1. sorusunun cevabı: evet, iki durumda da taban
    fiyatından tam satış sayılıyor.
- **D+1 açılış seansında hiç eşleşme yoksa** (taban kilidi, alıcı yok):
  - 10:00-10:15 arasında robot ilk sürekli işlemi bekler (`AcilislariBelirle` s. 604-617; s. 320 penceresi). Tabandan
    ilk işlem gelince `Acilis = son` (taban) olur ve yukarıdaki iki daldan biri çalışır.
  - 10:15'e kadar hiç işlem olmazsa `AcilisSonrasi` hiç çağrılmaz. `GecAcilisGolge` yalnız "acik pozisyonu var, D+1
    karari verilmedi" yazar (s. 676-680).
  - Pozisyon "D+1 bekliyor" kalır ve 18:00'de "D+1 karari verilemedi" diye `CikisFiyati` ile kapanır (s. 1235-1240). Bu
    oturum 01'in H6 bulgusu.
  - **Ek risk:** hisse gün boyu hiç işlem görmezse `Last` dünün kapanışında kalabilir (kodun kendi notu s. 539-540:
    "Matriks bu alanlarda dunun degerini tutuyor olabilir"). O zaman sanal satış dünkü tavandan yazılır, −%10 yerine
    ≈ %0 görünür. Satır açıklamasında "aksam Yahoo ile degerlenecek" notu var, ama `kumulatif.py` bu notu kullanıyor mu,
    doğrulanmadı.
- **Gece riski:** 18:00'de `SeansSonu` yalnız toplamı yazar ("Gece maruziyeti …", 300.000 TL aşılırsa "GOLGE
  GeceMaruziyet … uygulanmiyor", s. 1247-1250). Karar etkilenmez. 9 Ara akşamı 7 pozisyon (≈ 350 bin TL) geceye kaldı.
  v1.19 bu akşam GOLGE satırını yazardı. Canlıdaki eski sürümde bu satır yoktu.
- **Durum makinesinde "satılamadı" diye bir durum yok.** Durumlar şunlar: kuyrukta, acik, D+1 bekliyor, D+1 tavanda acti,
  10:30 satilacak, kapanista satilacak, D+2 acilista sat, kapandi.
- **KAP:** robot gece haberini bilmiyor. Hazırlıkta bu bilgiyi taşıyan bir sütun yok.

**Faz 2'de ne olur.** Açılış seansında piyasa emri yasak (emir tipleri dokümanı). Satış limit emirle (taban) girilmeli.
Taban kilidinde emir tabandaki satış kuyruğuna yazılır ve dolmayabilir. Robot ne kalan emri izler, ne ertesi gün yeniden
girer. Bugün bunu yapacak bir dal yok.

**Eleştirmene itiraz.** Yok. Yalnız sıklığa dair: 7-10 Ara'da D+1'lerin hiçbiri tabanda açmadı. Kural kitabındaki
"bozulanlar ertesi açılış −%6,1" ortalama bir değer, ama gece şoku büyüklüğü için kuyruk riskini temsil etmiyor. Bu senaryo
dağılımın kuyruğu: sık değil ama büyük.

**Önerilen savunma (tasarım).**
1. **(a) Satılabilirlik etiketi (sanal dürüstlük).**
   - Yer: `Kapat`'ın üç çağıranı (`AcilisSonrasi` s. 642, `Satis1030` s. 1175, `KapanisOku` s. 1264).
   - Satıştan önce o turun defterine bakılır. `h.DefterOk` ve alış tarafı boşsa (`AlisFiyat == 0`), ya da `AlisLot × AlisFiyat
     < Dolan × fiyat` ise, neden metnine şu eklenir: "| GOLGE satilamazdi: alis yok (taban kilidi?)" ya da "kismen: alista
     N lot".
   - Taban fiyatı için `LimitDown` alanı `Enum.TryParse` ile denenir (s. 290-291'deki `BazFiyat` deseni; derleme riski yok).
     Bulunamazsa `baz × 0,9` adıma aşağı yuvarlanır.
   - `KapanisOku` için 18:00'deki `TotalSize` saklanır. 18:08:30'da değişmemişse "| GOLGE kapanista eslesme yok" eklenir.
   - Sütunlar değişmez, yalnız açıklama alanı.
2. **(a) Last bayatlığı.** `CikisFiyati` (s. 1292) `Last > 0` ise "last" der. Hissede bugün hiç işlem yoksa (`TotalSize`,
   09:50 tabanı `TabanToplam`'a eşit) kaynak "last_bugun_islem_yok" olarak yazılsın.
3. **(c) Faz 2: "satış bekliyor" durumu.** Pozisyonlar dosyasında yeni durum değeri kullanılır, sütun değişmez. Akşam
   görevi bu değeri tanımalı. Emir GÜN süreli, D+1/D+2 açılışında taban limitle yeniden girilir. Bu çözülmeden Faz 2'ye
   geçilmemeli.
4. **(b) Gece maruziyet sınırının uygulanması.** Yeni parametre `GeceSinirModu = 0`. 1 olursa 18:00'de gece maruziyeti
   sınırı aşan kısım, en düşük `puan_degme`'den başlanarak kapanışta satılır. Strateji kararı Ali'nin.
5. **(d) Akşam ve sabah KAP taraması.** 21:00 ve 09:00'da açık pozisyonlu hisseler için KAP'ta olumsuz özel durum
   (soruşturma, işlem yasağı, SPK kararı, bedelli iptali) aranır. Bulunursa `gece_uyari_<tarih>.txt` dosyasına yazılır.
   Robot bu dosyayı okur ve 10:00'da "UYARI gece haberi: X" satırı yazar. Bayrak yalnız log (b). Faz 2'de açılış seansında
   satma kararı Ali'nin.

**Maliyet ve kanıt.**
- (1) ve (2) davranışı değiştirmez, kâr kesmez.
- (4) için kanıt yok. D+1 kuralları geceye kalan pozisyonların kârının asıl kaynağı: tavanda kapananlar ertesi açılış +%3,6
  (`gecmis_analiz/RAPOR.md`), D+1 tavanda açanlarda +3,6 puan (`derin/RAPOR.md` D2). Sınır uygulanırsa bu kârın bir kısmı
  kesilir. Geceye kalan bir pozisyonun beklenen değeri pozitif, bu yüzden sınır bir tercih, kanıta dayanan bir kural değil.
- `derin/RAPOR.md` K: KAP'ın tutmaya katkısı yok. Bu test gece şokunu ölçmüyordu, Eleştirmen haklı.

**Kategori:** (a) satılabilirlik etiketi ve Last bayatlığı · (c) "satış bekliyor" durumu · (b) gece sınırı · (d) KAP taraması.
**Öncelik:** 1 (a ve c), 3 (b ve d).

---

### S2.4: Sistemik şok: endeks çöküşü, devre kesici, bütün pozisyonların birlikte bozulması

**Robotun bugünkü davranışı (v1.19, sanal).**
- **Endeks gün içinde hiç kontrol edilmiyor.** XU100 aboneliği var (s. 286-289), ama yalnız 09:50/09:59 değerleri açılış
  özelliği için okunuyor (`TabanAl`, `AcilisSeansiTopla`, `PuanGenel` s. 704). Eleştirmenin 1. sorusunun cevabı: XU100 %3-4
  düşerken robot yeni kuyruk girişine devam eder. Durdurmalar yalnız şunlar: günlük 8, açık 12, `DUR` dosyası, `_zararDur`
  (s. 1013-1022). `_zararDur` yalnız `RiskModu = 1` iken kurulur (s. 856).
- **14:10'dan sonraki turlar, 8 açık pozisyonla:**
  - Kuyruktaki emirler bozulma turunda tam dolar (s. 1098-1108).
  - `FelaketStopBak` %7'yi geçen her pozisyon için birer GOLGE satırı yazar.
  - `GunlukZararBak` her ≈10 sn'de bir çalışır. Bugün kapanan ve açık pozisyonların toplamı −6.000 TL'yi geçince bir kez
    "GOLGE GunlukZarar … RiskModu=1 olsaydi bugun bundan sonra yeni giris olmazdi" yazar (s. 850-857). 8 pozisyonda
    ortalama −%1,5 bu eşiğe yeter, yani çöküşün ilk dakikalarında.
  - `ToplamMaruziyetMaksTL = 300.000`: 7. girişte (≈ 350 bin) "GOLGE Maruziyet … girilmezdi" satırı çöküşten **önce** yazılırdı
    (s. 1030-1034).
- **Devre kesici:** derinlik boş gelirse her hisse turu atlanır (s. 917). İzlenen hisselerin hepsi 5 dk boşsa "seans erken
  bitmis olabilir … ya da veri kesintisi" uyarısı yazılır (s. 804-813). Başka bir şey olmaz.
- **Emir toplamayla yeniden açılış (2. soru):** robot toplama defterini sürekli işlem defteri gibi okur (G4). Tavanda alış
  olup satış görünmeyen bir toplama görüntüsü `Kilit = true` üretir. Sahte kilit mümkündür. `KademeDogrula` yalnız aynı
  taraf içindeki sıraya bakıyor (s. 943-960). Alış ile satışın çakışmasını (en iyi alış ≥ en iyi satış, toplamaya özgü)
  kontrol etmiyor.
- **Ertesi sabah taban açılışlar:** S2.3'teki gibi taban fiyatından tam satış sayılır.

**Faz 2'de ne olur.** Yukarıdakilerin hepsi gerçek parayla olur. Ek olarak, devre kesici sırasında bekleyen alış emirleri
borsada durur ve yeniden açılışta dolar. Bunları iptal edecek bir dal yok.

**Eleştirmene itiraz.** Yalnız bir düzeltme: emir toplamayla açılışta tavandan alış emrimiz eşleşme fiyatından
(tek fiyat) dolar, tavandan değil. Sanal model bu durumda tavandan dolum yazar, yani fiyatta kötümser. Bunun dışında
senaryo doğru ve büyüklük tahmini makul.

**Önerilen savunma (tasarım).**
1. **(b, Faz 2 öncesi c) Yalnız yeni giriş freni.**
   - Yeni parametre `GirisFreniModu = 0`. `RiskModu`'ndan ayrı, çünkü felaket stopu gibi çıkış yaptırmaz.
   - 1 olunca üç sınır **yalnız yeni girişi** durdurur: (i) `GunlukZararLimitTL` (bugünkü `_zararDur` mantığı), (ii)
     `ToplamMaruziyetMaksTL`, (iii) yeni endeks freni.
   - Endeks freni: `SeansIci` sonunda her 20 turda `Veri("XU100", Last) / _xu100Onceki − 1 ≤ −EndeksFrenBinde / 1000`
     (varsayılan 25 = −%2,5) ise "RISK/GOLGE EndeksFreni" satırı yazılır ve günün geri kalanında yeni giriş yapılmaz.
   - Yer: `BekleyeniUygula`'nın sınır kontrolleri (s. 1013-1035).
   - Ben bunun Faz 2'den önce 1 yapılmasını öneririm. Çıkış yaptırmadığı için kârlı pozisyonu kesmez. Kaçırdığı şey, kötü
     günlerdeki yeni girişler. Karar yine Ali'nin.
2. **(a) Toplama defteri algısı.** `DefterOku`'da `aF.Count > 0 && sF.Count > 0 && aF[0] >= sF[0]` ise (çakışan defter):
   `DefterOk = false`, yeni `_toplamaDefter` sayacı artar ve nabıza yazılır. Sürekli işlemde böyle bir görüntü olamaz.
   Bu durum ya toplama ya yırtık okuma demektir. Tek taraflı toplama görüntüsü (yalnız tavanda alış) bununla
   yakalanamaz. Kısmi bir çözüm.
3. **(b) Korelasyon:** aynı gün içinde aynı sektörden/temadan en fazla N giriş. Hazırlıkta sektör sütunu yok. Sütun kuralı
   gereği yeni bir dosyaya (`sektor.csv`) ihtiyaç var. (d) + (b), düşük öncelik.
4. **(d)** Devre kesici günleri için Ali'nin elle `DUR` dosyası koyması zaten mümkün (s. 1016). Telefondan erişim
   (uzak masaüstü) ile işletim talimatına yazılmalı.

**Maliyet ve kanıt.** Giriş freninin kârlı işlemleri kesme payı bilinmiyor. Günlük 8 giriş sınırı zaten var. Fren
yalnız sert düşüş günlerinde devreye girer. Bu günlerde "ilk kilit" görünen hisselerin ters seçimli olduğu
(Eleştirmen) mantıklı, ama test edilmedi. Önerim: `strateji.py`/`v119_test.py` ile XU100 gün içi −%2,5 günlerindeki
girişlerin ortalaması ölçülsün (robot dışı, d).

**Kategori:** (b → c) giriş freni · (a) toplama defteri algısı · (b, d) korelasyon · (d) işletim talimatı.
**Öncelik:** 1 (giriş freni Faz 2 ön koşulu), 2 (toplama defteri algısı).

---

### S2.5: VBTS tedbirleri: brüt takas, tek fiyat, emir paketi, açığa satış/kredi yasağı

**Robotun bugünkü davranışı (v1.19, sanal).**
- **Tedbir bilgisi yok.** `HazirlikYukle` (s. 418-472) şu sütunları okur: sembol, onceki_kapanis, baz, tavan, adv_tl ve
  özellikler. `PuanHisse` (s. 732-763) aday filtresinde tedbirle ilgili hiçbir şey yok. Matriks alanları arasında tedbir
  alanı kullanılmıyor, varlığı da doğrulanmadı.
- **(a) Brüt takas:** bozulan pozisyon 18:08:30'da `Last`'tan "satılır" (s. 1257-1264). Gerçekte satılamayacaksa sanal sonuç
  bunu bilmez.
- **(b) Tek fiyat:** sürekli işlem yok. Robot toplama sırasındaki defteri kilit olarak okuyabilir: satış görünmüyor ve alış
  tavanda olursa `Kilit = true` (s. 926). Bu durumda kuyruk emri açılır. Erken bacakta `Last` yalnız eşleşme anlarında
  değişir, yani hız koşulu (s. 979-980) seansların arasında anlamsızlaşır. Robot sürekli işlem ile toplamayı ayırt
  **edemez** (G4). Çakışan defter algısı (S2.4 öneri 2) bunu ancak kısmen yakalar.
- **(c) Emir paketi:** sanalda etkisi yok.

**Faz 2'de ne olur.**
- Brüt takasta aynı gün alınan pay, takas tamamlanmadan satılamaz (genel uygulama bu yönde, kurumla doğrulanmalı). Bu
  durumda hem "bozulursa kapanışta sat" (KURALLAR §3), hem "D+1 10:30 / açılışta sat" kuralları uygulanamaz.
- Emir paketinde piyasa emri yasaktır. Varsa iptal yasağı kuyruktaki emrin 18:00'de iptalini engeller.
- Robotun bütün çıkış planı bu hisselerde geçersiz olur.

**Eleştirmene itiraz.** Yok. Bu, sanal sonuçların neyi ölçtüğünü en çok etkileyen senaryo. 2. soruya (7-10 Ara
işlemlerinden kaçının tedbirli olduğu) elimdeki dosyalarla cevap veremiyorum. Tedbir listesi hiçbir yerde yok. BIGEN'in
Haziran-Temmuz 2026 tedbiri Aralık için bilgi vermez. Bu yüzden bu soru açık kalıyor ve aşağıdaki (d) adımını gerektiriyor.

**Önerilen savunma (tasarım).**
1. **(d) Tedbir listesi.** Akşam görevi Borsa İstanbul / KAP VBTS duyurularından `robot/tedbir_<tarih>.csv` dosyasını üretir
   (`sembol;tedbir;baslangic;bitis`; tedbir ∈ brut_takas, tek_fiyat, emir_paketi, aciga_satis_kredi). Hazırlık dosyası
   biçimi değişmez.
2. **(a) Robot okur ve loglar.** `HazirlikYukle` yanında `TedbirYukle`. 10:00'da aday listesinde tedbirli olanlara "(T:…)"
   etiketi eklenir. Tedbirli hisseye giriş ve açık pozisyon için "GOLGE Tedbir: X brut_takas; KURALLAR 3 cikislari
   uygulanamaz" satırı yazılır.
3. **(b) Yeni parametre `TedbirliAday = 1`** (bugünkü davranış). 0 olursa brüt takas ve tek fiyat altındaki hisseler aday
   olmaz.
4. **(c) Faz 2 ön koşulu:** tedbirli hisse Faz 2'de aday olmaz (`TedbirliAday = 0` zorunlu), ta ki brüt takas altında
   çıkışın nasıl yapılacağı kurumla netleşip KURALLAR'a madde yazılana kadar. KURALLAR §1'e karar maddesi gerekir.
5. **(d) Sanal sonuçların ayrıştırılması.** `kumulatif.py` tedbirli işlemleri ayrı göstersin. Geriye dönük 7 Ara'dan bugüne
   kadar listeyle yeniden okunsun.

**Maliyet ve kanıt.** Tedbirli hisseleri elemek, art arda tavan serilerinin bir kısmını keser. `v119_test/RAPOR.md`
Kasım kârının "aynı hisselerin art arda tavan serilerinden" geldiğini söylüyor. Bunlar tam VBTS'nin hedeflediği hisseler.
Yani etki büyük olabilir ve iki yönlü: sanal kâr düşer, ama gerçekte yapılamayacak işlemler zaten sayılmamalı.

**Kategori:** (d) tedbir listesi · (a) okuma ve log · (b) `TedbirliAday` · (c) Faz 2'de tedbirli hisse yasağı.
**Öncelik:** 1.

---

### S2.6: Robot ile aracı kurum arasında durum ayrışması (Faz 2)

**Robotun bugünkü davranışı (v1.19, sanal).** Robotun tek gerçeği kendi dosyaları: `pozisyonlar.csv`,
`kuyruk_durumu.csv`. Yeniden başlatmada şunlar olur:
- `GunKontrol` → `PozisyonlariOku` (s. 385, 1439) → `KuyrukDurumuOku` (s. 1473).
- `kuyruk_durumu.csv` satırı varsa kalan lot **ve önde lot dosyadan geri yüklenir**, kapalı kalınan sürede dolum
  sayılmaz: "kapali kalinan surede dolum sayilmadi" (s. 1492-1501).
- Satır yoksa kalan = lot − dolan olur ve sıra bilinmez (`Onumuzde = NaN`, s. 1503-1507). İlk kilitli turda kuyruğun sonuna
  konur (s. 1091-1096).
- Kapalıyken tavan çözüldüyse ve robot döndüğünde hâlâ tavanın altındaysa, ilk tutarlı turda kalanın hepsi tavandan dolmuş
  sayılır (s. 1098-1108). Senaryodaki "12:02'de bozulmayla doldu" durumunu sanal model bu yoldan doğru yakalar.
- Kilit yeniden oluştuysa kapalıyken olan dolumlar kaçar ve önde lot bayat kalır. Bu, sanalda dolumu eksik gösterir.

**Faz 2'de ne olur.** Eleştirmenin anlattığı gibi yetim ya da hayalet pozisyon oluşabilir. Kodda kurumla karşılaştırma
yok (G5).

**Eleştirmene itiraz.** Küçük bir düzeltme: dosya varken robot kendini kuyruğun sonuna koymuyor, dosyadaki önde lotu
kullanıyor (s. 1494). Kuyruğun sonuna yalnız dosya yoksa ya da satır eksikse konuyor. Asıl nokta doğru: Faz 2'de bu model
tek kaynak olamaz.

**Önerilen savunma (tasarım), (c) Faz 2 ön koşulu.**
1. **Tek doğru kaynak kurum.** `OnOrderUpdate` gelen her emir durumunu `emirler_gercek.csv` (yeni dosya) ve pozisyona işler:
   - `pozisyonlar.csv`'nin `dolan` alanını gerçek `FilledQty` yazar.
   - Sanal dolum modeli (iyimser ve kötümser) yalnız gölge olarak loglanır. Böylece model kalibre edilir: "model 0 dedi, kurum
     300 dedi".
2. **Açılışta ve yeniden başlatmada mutabakat.** `PositionReceiveComplated` beklenir. `GetRealPositions()` ile robot
   pozisyonları sembol ve lot bazında karşılaştırılır. Açık emirler için kurumun emir listesine bakılır.
   - Fark çıkarsa: "MUTABAKAT FARKI" satırı yazılır, **yeni giriş durur** (`DUR` gibi) ve kurum kaydı esas alınır.
   - Yetim gerçek pozisyon "kurumdan" etiketiyle izlemeye alınır ve kapanış kuralına bağlanır.
   - Hayalet pozisyon "kurumda yok" diye kapatılır, SATIS yazılmaz.
3. **Bağlantı kopunca emirlerin iptal edilip edilmediği** (cancel-on-disconnect) kurumla yazılı olarak öğrenilir. İşletim
   talimatına konur (d).
4. **Paralel deneme dönemi.** Günde en fazla 1-2 gerçek emir, küçük tutar (ör. 5.000 TL), sanal robot paralel çalışır.
   Her akşam gerçek ve sanal karşılaştırılır. En az 2 hafta sürer. Eleştirmenin 4. önerisine katılıyorum.

**Maliyet ve kanıt.** Davranış maliyeti yok. Yazılım maliyeti büyük: robotun en büyük yeni modülü bu olur.
**Kategori:** (c) mutabakat ve emir katmanı · (d) kurum bilgisi ve paralel deneme. **Öncelik:** 1 (Faz 2 kapısı).

---

### S2.7: Sahte kilit (spoofing) ve toplu iptal dalgası

**Robotun bugünkü davranışı (v1.19, sanal).**
1. 10:00:03, ilk kilit görüntüsü: `DefterOku` `Kilit = true`, `KilitSayac = 1` (s. 926-928). `SinyalBak` kuyruk dalı
   `KilitSayac < OnayTur` değil (1 < 1 yanlış), dolayısıyla `GolgeKilit = true` ve `Bekleyen = 2` (s. 964-969).
2. Bir sonraki tur (≈0,5 sn): `BekleyeniUygula` **kilidi yeniden kontrol etmiyor**. Emir açılır. Kilit o turda yoksa
   `Onumuzde = 0` (s. 1067; `tavanda` yanlış).
3. Sonraki turda `GolgeOnayBak` "sonraki goruntude kilit YOK (OnayTur=2 olsaydi o turda girilmezdi)" yazar (s. 888-892).
4. 10:00:15'te alışlar iptal edilince: `KuyrukIlerlet` iptal muhasebesi önümüzdeki lotu orantılı düşer (s. 1144-1151).
   İptal edenler önümüzdeyse iyimser model bunu "önümüzdeki lot azaldı" diye görür, gerçekçi. Satışlar gelip alış tavanın
   altına inince kalan emrin hepsi dolar (s. 1098-1108).
5. Kuyruk bacağında açılış yasağı yok. `ErkenAcilisSaniye` yalnız erken bacağa uygulanıyor (s. 978).

**Faz 2'de ne olur.** Aynısı gerçek parayla olur. İptalle kurtarma bu hızda yetişmez (S2.2: EGEPO'yu simülatörde hiçbir
çıkış kurtarmadı).

**Eleştirmene itiraz.**
- 1. soru (EGEPO'da önümüzdeki 1,32 M lotun ne kadarı işlemle, ne kadarı iptalle eridi) bugünkü canlı loglarla
  cevaplanamıyor. Canlı çıktı eski sürümden ve bozulma DOLUM satırı iptal toplamını hiçbir sürümde yazmıyor (s. 1107).
  S2.2'deki (a) önerisi bunu kapatır. TavanKayit'in 9 Ara derinlik kaydından bu soru robot dışında cevaplanabilir (d).
- 2. soru: `GOLGE OnayTur` satırları yalnız v1.3 ve sonrasında var. Canlı 7-10 Ara çıktıları bu satırı içermiyor. Kaç kez
  "kilit YOK" dediği, v1.19'un ilk canlı günlerinde sayılacak.
- "İptal edilen alışlar emri hızla öne getirir" doğru, ama bu tek başına zarar değil: tavan tutarsa öne gelmek dolum
  demek. Zarar tavanın bozulmasından geliyor.

**Önerilen savunma (tasarım).**
1. **(b) Kuyruk bacağında açılış bölgesi.** Yeni parametre `KuyrukAcilisSaniye = 0` (bugünkü davranış). >0 olursa
   10:00:00 + N sn'den önce kuyruk sinyali verilmez. Yer: `SinyalBak` s. 964 öncesi. 0 iken bu bölgedeki kuyruk girişleri
   için "GOLGE KuyrukAcilis: N olsaydi girilmezdi" satırı yazılır. v119_test'in eleştirisini tekrarlamamak için atlanan
   sinyal de loglanır.
2. **(b) En az kilit süresi.** Yeni parametre `MinKilitSn = 0`. >0 olursa kilit bu kadar saniye kesintisiz sürmeden giriş
   olmaz. strateji.py'deki `min_kilit_sn` ile aynı tanım. 0 iken "GOLGE MinKilit: kilit 60 sn surmeden bozuldu, girilmezdi"
   ya da "60 sn surdu, giris onde X lot fazlayla olurdu" satırları yazılır.
3. **(a) Toplu iptal ölçüsü.** `KuyrukIlerlet` iptal hesabında (s. 1146) son 10 sn'de iptal edilen alış lotu, tavandaki
   toplamın %50'sini geçerse emir başına bir "UYARI toplu iptal: X" satırı yazılır. Faz 2'de iptal tetiği adayı olarak
   gölgeye eklenir.
4. **(b)** `OnayTur = 2` zaten gölgede (Ali'nin kararı). Gölge satırları birikince karar verilecek.

**Maliyet ve kanıt.**
- Simülatörde (robotun filtresi, 7 gün) "60 sn kilit bekle, tut", "kilitte gir, tut"a göre +2,7 bin TL. Bu sonuç 6 iptal
  edilmiş girişten geliyor (kurtarılan 15,0 bin, kaçırılan 12,3 bin).
- Filtresiz evrende `kilit60s|yok` −30,6 bin, `kilit0s|yok` −42,7 bin (7 gün, `cok_gun.csv`). Fark +12 bin, ama dolum
  sayısı 105'ten 73'e iniyor.
- `tahmin/RAPOR.md` kilit dayanma eğrisi: 5 dk kesintisiz kilit %85, 15 dk %90 tutuyor. Bekleyen kişi kuyruğun daha
  arkasına girer, yani tutanlarda dolum düşer (`gecmis_analiz` §1: "kâr, emrin dolmasının en zor olduğu yerde").
- Sonuç: yön olumlu, kanıt az. Gölge.

**Kategori:** (b) açılış bölgesi ve en az kilit süresi · (a) toplu iptal uyarısı · (d) EGEPO tick incelemesi.
**Öncelik:** 2.

---

## Yüksek

### S2.8: Bayat ya da gecikmiş veri: derinlik donuyor, robot kilit sanıyor

**Robotun bugünkü davranışı (v1.19, sanal).**
- `DefterOku` derinlik nesnesini kopyalar ve doğrular. Görüntü tutarlıysa `DefterOk = true` ve `SonGecerliZaman = TrSimdi()`
  olur (s. 922-923). Bu **okuma** zamanıdır, verinin zamanı değil. Donmuş bir kilit görüntüsü her tur "taze" sayılır.
- `FelaketStopBak` donmuş `Last` ile çalışır ve tetiklenmez. `KuyrukIlerlet`'te `dv = 0` olur, dolum olmaz. Bozulma
  algılanmaz.
- 17:59'da donarsa 18:00'de `biliniyor = true` ve `kilitli = true` (s. 1196-1197) → "D+1 bekliyor".
- Bütün hisseler donarsa boş defter uyarısı da çalışmaz, çünkü defter boş değil, donuk.
- Robotun verinin canlı olduğunu anlamak için bugün **hiçbir yolu yok.**

**Faz 2'de ne olur.** Bozulmuş pozisyon yanlışlıkla geceye kalır. Kuyruktaki emir gerçekte dolmuş olabilir (S2.6
mutabakatı bunu yakalar).

**Eleştirmene itiraz.** 10 Ara 14:57 ve 15:16'daki (ayrıca 8 Ara 12:36 ve 9 Ara 14:16'daki) "Collection was modified"
hataları **bayat verinin kanıtı değil.** Bunlar veri akışının listeyi okuma sırasında değiştirmesi, yani bir eşzamanlılık
hatası. Canlıdaki eski sürümde `foreach` doğrudan listeyi geziyordu. v1.3'te `Kopya` (s. 1553-1564) ve `KademeDogrula`
(s. 943-960) ile kapandı. v1.11'den beri her hisse kendi try bloğunda (s. 787-801). Donma senaryosunun kendisi ise doğru
ve açık.

**Önerilen savunma (tasarım).**
1. **(a) Global nabız sembolü.**
   - Her turda `Veri("XU100", Last)` ve `Veri("THYAO", TotalSize)` okunur. İkisi de 10:00-18:00 arasında saniyeler içinde
     değişir.
   - Son değişim zamanı `_akisSonDegisim` olarak tutulur. Sürekli seansta 60 sn hiç değişmezse `_veriDonuk = true` olur ve
     "UYARI veri akisi donuk (XU100/THYAO 60 sn degismedi)" yazılır.
   - Donukken yeni giriş yapılmaz (`BekleyeniUygula`'ya bir kontrol), bozulma dolumu ve kilit kararları değiştirilmez
     (`DefterOk = false` muamelesi), `SonGecerliZaman` güncellenmez.
   - Matriks'te `barDataCurrentValues.GetLastUpdateForSymbol(Symbol, SymbolPeriod).LastTickTime` belgelenmiş (teknik
     doküman s. 22-23). Yalnız `AddSymbol` ile eklenen THYAO için çalışır, ayrıca doğrulanmalı. İlk tasarım yalnız
     `GetMarketData` ile yapılabilir, derleme riski yok.
2. **(a) Hisse düzeyi tazelik.** Hisse başına `TotalSize` ve `AlisLot`'un son değiştiği zaman (`h.SonDegisim`) tutulur. 18:00
   kararında `kilitli` pozisyon için bu değer 15 dk'dan eskiyse not düşülür: "| 18:00 kilit goruntusu 15 dk degismedi". Az
   işlem gören hissede kilit doğal olarak durgun olabileceği için bu tek başına karar değiştirmez. Karar değiştiren yalnız
   global donma.
3. **(b) 18:00'de donma varsa ne yapılmalı?** Bkz. S2.11 önerisi (son bilinen kilit durumunu kullanma kuralı). Global donma
   18:00'den önce başladıysa pozisyonlar "bilinmiyor" sayılır.

**Maliyet ve kanıt.** (1) yalnız veri donukken davranışı değiştirir. Normal günde hiçbir şey değişmez. Yanlış alarm riski
şu: XU100 Matriks'te 1 sn'de bir güncelleniyor mu, ilk gün nabızla doğrulanmalı. Eşik 60 sn bu riske karşı geniş tutuldu.
**Kategori:** (a). **Öncelik:** 1.

---

### S2.9: Pay bazında işlem durdurma (KAP haberi) ve 18:00'e kadar açılmama

**Robotun bugünkü davranışı (v1.19, sanal).** İki ihtimal var. Matriks'in durdurmada derinliği nasıl gösterdiği doğrulanmadı.
- **Derinlik boş gelirse:** her tur s. 917'de atlanır. Bu hisse için `DefterOk = false`. 18:00'de `SonGecerliZaman` 60 sn'den
  eski olduğu için `biliniyor = false` olur ve durum "kapanista satilacak" (s. 1196, 1217). Not alanına "| 18:00 derinligi
  okunamadi" eklenir (s. 1218).
  - 18:08:30'da `CikisFiyati`: `Last > 0` (durdurma öncesi son fiyat) olduğu için **kaynak "last"** (s. 1294-1295). Neden
    metnine `fiyat_kaynak` eklenmez (s. 1264 yalnız `kyn != "last"` iken ekliyor).
  - Eleştirmenin 3. sorusunun cevabı: hayır, bu satış akşam görevinde gerçek satış gibi görünür. Tek iz Not alanındaki
    "18:00 derinligi okunamadi".
- **Derinlik durdurma öncesi haliyle kalırsa:** S2.8'deki donma durumu olur. Kilitli görünüyorsa geceye kalır. Ertesi gün
  durdurma sürüyorsa açılış olmaz (H6) ve 18:00'de "D+1 karari verilemedi" (s. 1235-1240).
- Robot "işlem durduruldu", "veri yok" ve "defter yırtık" durumlarını ayıramaz. İlk ikisini hiç ayıramaz, yırtık defteri
  ayrı sayar (`_defterHata`).

**Faz 2'de ne olur.** Durdurulmuş hissede kapanış seansı emri girilemez ya da durdurma kalkınca beklenmedik bir fiyattan
dolar.

**Eleştirmene itiraz.** Yok.

**Önerilen savunma (tasarım).**
1. **(a) Bayat çıkış fiyatı etiketi.** `CikisFiyati` hisse başına son `TotalSize` değişim zamanını kullanır (S2.8-2). Son
   işlem 10 dk'dan eskiyse kaynak "last_bayat HH:mm" olur ve `KapanisOku` bunu neden metnine yazar. Akşam görevi bu
   satışları "yeniden değerlenecek" diye ayırır.
2. **(a) Durdurma algısı.** Tek hissede boş defter sürerken diğer hisselerin defteri okunuyorsa ve XU100 akıyorsa, 2 dk sonra
   "UYARI X derinligi 2 dk bos: islem durdurulmus olabilir" yazılır. Bugünkü uyarı yalnız hepsi boşken çalışıyor (s. 804).
3. **(b → c) "Durduruldu" durumu.** 18:00'de hisse durdurulmuş sayılıyorsa (2. madde) pozisyon kapanışta satılmaz,
   "durduruldu" durumuna geçer. D+1'de hisse açılınca KURALLAR §3'e göre davranılır: tavanda açarsa tut, açmazsa sat.
   Strateji kararı, Faz 2'den önce netleşmeli.
4. **(d)** Matriks'in pay bazında durdurmada `GetMarketDepth` ve `Last` alanlarını nasıl gösterdiği, ilk durdurma olayında
   TavanKayit kaydından kontrol edilir. Oturum 01 açık konu 8'deki test betiğine eklenir.

**Kategori:** (a) etiket ve algı · (b → c) "durduruldu" durumu · (d) doğrulama. **Öncelik:** 2.

---

### S2.10: Erken bacakta süpürürken fiyatın kaçması ve emrimizin tavanı kendisinin kilitlemesi (ağırlık Faz 2'de)

**Robotun bugünkü davranışı (v1.19, sanal).**
1. 13:36 sinyal turu: `SinyalBak` uzaklık, hız, duvar ≤ 5 M ve duvar ≥ 2 × emir koşullarını o turun defteriyle kontrol eder
   (s. 979-989). Uygunsa `Bekleyen = 1` olur.
2. Bir sonraki tur (≈0,5 sn sonra): önce `DefterOku` yeni defteri okur ve `h.SatisF` / `h.SatisL` güncellenir (s. 925). Sonra
   `BekleyeniUygula` erken dalı **bu yeni turun** satış kademelerini süpürür (s. 1047-1056).
   - Tur arasında başkaları kademeleri aldıysa sanal emir de daha kötü fiyattan dolar ya da kalanı kuyruğa düşer.
   - Ama emir anında `DuvarMinKat` ve uzaklık **yeniden kontrol edilmez.** Eleştirmenin 2. sorusunun cevabı: hayır.
3. Kalan lot varsa `Kilitledik = kalan > 0 && Dolan > 0` olur (s. 1057), not alanına "emrimiz duvarin tamamini aldi
   (gercekte girilmezdi)" yazılır ve pozisyon yine açılır (s. 1060).
   - 3. soru: `kuyruk_durumu.csv` `kilitledik` sütununda tutuluyor (s. 1416), ayrı raporlanmıyor.
   - 7-10 Ara'daki 13 erken girişin **hiçbirinde** kalan yok. Hepsi "N lot supuruldu" diye tam doldu, `Kilitledik = 0`.
4. Canlı süpürme ortalamalarının tavana uzaklığı:
   - %0,3: BIGEN 7 Ara, MANAS 10 Ara.
   - %0,5: BIGEN 8 Ara.
   - %0,8-1,1: diğerleri. Fiyatı 1-2 TL olan hisselerde tek fiyat adımı tek başına %0,8 eder (HDFGS 1,24 / 1,25).
   - %1,8: UFUK.

**Faz 2'de ne olur.** Emir türü belirsiz. KURALLAR §2 "kalanı kuyruğa girer" diyor, yani Tavan + GÜN. Bu tipte, duvar tur
arasında eridiyse emrimiz tavanda tek başına kalabilir. Bu, tavanı kendi emrimizle kilitlemek demek ve §4'teki "tavan
yaratmaya dönük emir yok" ilkesiyle çelişir. Tavan + KİE ise "piyasa gibi" çalışır, kalan iptal edilir (emir tipleri
§3.5). Bu durumda emrimiz tavanda beklemez.

**Eleştirmene itiraz.** "Sanal süpürme sinyal turunun defteriyle hesaplanıyor, yarış hiç modellenmiyor" ifadesi yarı
doğru. Süpürme sinyalden bir tur sonraki defterle yapılıyor (s. 1005 yorumu, s. 1046-1048), yani ≈0,5 sn'lik bir gecikme ve
o arada görünür olan rekabet modelleniyor. Modellenmeyen şey, emrin borsaya ulaştığı ana kadarki ek gecikme. "Emrimiz tavanı
kilitledi" durumu 7-10 Ara'da hiç olmadı. Büyüklük tahmini (yılda 160-320 bin TL) tüm erken işlemlere 0,5-1 puan kayma
uyguluyor. Canlı ortalama kayma (tavana uzaklık %0,3-1,1, sinyal anındaki uzaklık ≤ %1) bunun alt ucuna yakın.

**Önerilen savunma (tasarım).**
1. **(a) Emir anında yeniden kontrol, gölge.** `BekleyeniUygula` erken dalında süpürmeden önce o turun duvarı yeniden
   hesaplanır. `h.Duvar < DuvarMinKat × emirTL` ya da `h.Duvar == 0` ise "GOLGE UyumEmirAni: duvar tur arasinda eridi (X <
   2 x emir); gercek emirde gonderilmezdi" yazılır. Bugün davranış değişmez. Faz 2'de bu kontrol emirden hemen önce
   yapılmalı (c).
2. **(c) Faz 2 emir tipi kararı (Ali).** Önerim **Tavan + KİE**: süpürür, kalanı iptal eder, tavanda beklemez. Böylece
   emrimiz tavanı tek başına kilitleyemez. KURALLAR §2'de "kalanı kuyruğa girer" ifadesi değişmeli. Simülatör ve kâğıt
   robot da aynı varsayıma çekilmeli, yoksa canlı ile kâğıt ayrışır. Bunun bedeli: tutan tavanlarda kalan lot kuyruğa
   girmediği için pozisyon küçük kalır.
3. **(b) Kayma ölçümü.** Akşam karşılaştırmasına "sinyal anı son fiyat → süpürme ortalaması" farkı eklensin.
   `giris_defter.csv` SINYAL ve UYGULA satırlarında bu bilgi zaten var (s. 1002, 1071). Robot dışı (d).
4. **(d) Faz 2 gecikme ölçümü.** Paralel deneme döneminde (S2.6) emir `BarDateTime` → `TransactTime` farkı ölçülür.

**Maliyet ve kanıt.** `v119_test/RAPOR.md`: erken kayma 0 → 1 olunca işlem başı +%1,92'den +%1,16'ya iniyor. KİE kalanı
kuyruğa sokmadığı için kuyruk dolumunun ters seçimine (bozulanlarda dolar) de girmez. Bu bir kazanç olabilir, ölçülmedi.
**Kategori:** (a) emir anı gölgesi · (c) emir tipi · (d) ölçüm. **Öncelik:** 2.

---

### S2.11: Kapanış penceresinde (17:59-18:10) bağlantı kopması ve kapanış seansında eşleşmeme

**Robotun bugünkü davranışı (v1.19, sanal).**
- 17:58'de kopma olursa son geçerli görüntü 17:58'de kalır. 18:00:00 turunda `tr − SonGecerliZaman ≈ 60-120 sn`.
  60 sn'yi aşan her pozisyonda `biliniyor = false` olur (s. 1196). Bugünkü bütün pozisyonlar "kapanista satilacak" olur
  (s. 1217). "D+1 tavanda acti" olanlar da aynı yoldan satılır (s. 1221-1224, `kilitli` false).
- Eleştirmenin 1. sorusunun cevabı: robot bunu **tek tek** satış kararına çeviriyor. Sistem düzeyinde arıza ayrımı yok.
  Not alanına "18:00 derinligi okunamadi" yazılır.
- 18:08:30'da `CikisFiyati`: bağlantı geri geldiyse `Last`, gelmediyse son bilinen ya da boş (s. 1292-1303).
- Kapanışta eşleşme olup olmadığına bakılmaz (G3).
- 18:00:00 turunun kendisi kaçarsa (robot o an çalışmıyorsa) `SeansSonu` bağlantı gelince ilk turda çalışır (s. 332, `t ≥
  _surekliBitis && !_seansSonuIslendi`). O andaki defter kapanış toplama defteridir. Bu da S2.18'deki sorunu doğurur.

**Faz 2'de ne olur.** Satış emri 18:00-18:08 arasında gönderilemezse bozulan pozisyon istemeden geceye kalır. Bunun yedeği yok.

**Eleştirmene itiraz.** Yok. Bir ek: "bilinmiyor → sat" kuralı ortalamada yanlış yönde olabilir. Son görülen kilit 17:58'deyse
ve kilit uzun sürdüyse, tutma olasılığı yüksek: kilit dayanma eğrisinde 60 dk kilit %95,5, 120 dk %97 (`tahmin/RAPOR.md`).
Tutarsa beklenen ertesi açılış +%3,6, bozulursa −%6,1. Kabaca 0,95 × 3,6 − 0,05 × 6,1 ≈ +%3,1. Yani kilitli görülen bir
pozisyonu kör satmak, beklenen değeri ≈ 3 puan düşürür. Bir kopma durumunda kilitli olanları satmak, bozulmuş olanları
taşımaktan daha pahalı olabilir.

**Önerilen savunma (tasarım).**
1. **(b) Son bilinen kilit kuralı.**
   - Yeni parametre `SonKilitDakika = 0` (bugünkü davranış).
   - >0 olursa: 18:00'de `biliniyor = false` olan bir pozisyonda, son tutarlı görüntü ≤ N dk önceyse ve o görüntüde kilit
     varsa, ayrıca hisse son tutarlı görüntüye kadar en az 30 dk kesintisiz kilitliyse, pozisyon "D+1 bekliyor" olur. Not:
     "| 18:00 bilinmiyor, HH:mm kilit goruntusuyle geceye kaldi".
   - 0 iken aynı durum için "GOLGE SonKilit: N olsaydi geceye kalirdi" satırı yazılır.
   - Gereken veri: hisse başına kilidin başladığı zaman (`h.KilitBas`, yeni alan, `KilitSayac` sıfırlandığında güncellenir).
2. **(a) Sistem düzeyinde arıza satırı.** 18:00'de açık pozisyonların hepsi `biliniyor = false` ise ve XU100 akışı da donuksa
   (S2.8), "UYARI 18:00 karari veri olmadan verildi (sistem arizasi)" satırı yazılır. Akşam görevi bu günü işaretler.
3. **(c) Faz 2 kapanış emri.** Kapanış seansında satış limit fiyatı **taban** olmalı. Toplama sırasında taban limiti piyasa
   gibi davranır ve eşleşme fiyatından dolar. Kurumla doğrulanmalı. Yedek plan: 18:08'e kadar gönderilemezse "satış
   bekliyor" durumu (S2.3) ile D+1 açılış seansında taban limitle satılır.
4. **(d) İşletim.** UPS, mobil hat yedeği, kurumun platformunda acil satış prosedürü. Robottan bağımsız, önceden girilmiş
   koşullu emir de düşünülebilir.

**Maliyet ve kanıt.** (1) kilitli olanları sattırmamak D+1 getirisini korur. Riski şu: 17:58-18:00 arasında bozulan pozisyon
taşınır (her 20 pozisyonda kabaca biri). Hesap yukarıda. Kanıt kilit dayanma eğrisi, gölge satırlarıyla ölçülecek.
**Kategori:** (b) son kilit kuralı · (a) arıza satırı · (c) kapanış emri tipi · (d) işletim. **Öncelik:** 2.

---

### S2.12: Gece bilgisayarın yeniden başlaması, uykuya geçmesi, Windows güncellemesi

**Robotun bugünkü davranışı (v1.19, sanal), Ali 10:40'ta başlatırsa.**
1. `OnInit` aboneliği kurar. İlk `OnTimer` `GunKontrol`'ü çağırır (s. 368), `PozisyonlariOku` 7 pozisyonu yükler (s. 385).
   09:54 sonrasında başlatıldığı için "UYARI: robot 09:54'ten sonra basladi … D+1 bekleyenler 18:00'de 'karar verilemedi'
   diye kapanir" (s. 389-391).
2. Hazırlık yüklenir (s. 316). `AcilislariBelirle` `!_tabanAlindi` gördüğü için `_gecBaslatma = true` olur, D+1 kararı
   verilmez (s. 569-577). `_piyasaAcik = true` (s. 321-325).
3. Gün boyu: 7 pozisyon `SeansIci`'de izlenir (s. 783), `FelaketStopBak` gölgede çalışır. `Satis1030` 10:40'ta "10:30
   satilacak" durumunda pozisyon olmadığı için hiçbir şey satmaz. D+1 pozisyonlarının durumu hâlâ "D+1 bekliyor".
4. 18:00: her biri "D+1 karari verilemedi (robot acilista calismiyordu) … fiyat_kaynak=18:00 last" ile kapanır (s. 1235-1240).
   Tavanda açıp tavanda kapanan bir pozisyon da (D+2'ye kalması gerekirken) bugün satılır.
5. H5 (oturum 01, açık): dünden kalan "10:30 satilacak" ya da "kapanista satilacak" pozisyonlar varsa, geç başlatmada
   `AcilisSonrasi` çağrılmadığı için bayat kontrolü çalışmaz. Bu pozisyonlar 18:00 / 18:08:30'da bugünün fiyatıyla "dünkü
   nedenle" satılır.

Robotun çalışıp çalışmadığını dışarıya bildiren bir mekanizma yok. `Nabiz` yalnız dosyaya yazıyor (s. 1512-1527). Canlı
kopyalar akşam (≈ 18:50-19:00) senkronize ediliyor, yani bulut görevi sabah robotun durumunu göremez.

**Faz 2'de ne olur.** 7 pozisyon gün boyu D+1 kuralı olmadan, korumasız kalır.

**Eleştirmene itiraz.** Yok.

**Önerilen savunma (tasarım).**
1. **(d) Yerel bekçi.** Windows Görev Zamanlayıcı'da 09:45, 10:05 ve 17:55'te çalışan küçük bir betik
   `C:\TavanData\robot\<gün>\olaylar.txt` dosyasının son yazma zamanına bakar. 10 dk'dan eskiyse ya da dosya yoksa
   telefona bildirim gönderir (e-posta ya da Telegram). Bulut görevi senkron gecikmesi yüzünden bu iş için uygun değil.
2. **(d) Kurulum kontrol listesi.** Windows Update aktif saatleri (08:00-20:00) ve otomatik yeniden başlatma kapalı, uyku ve
   ekran koruyucu kilidi kapalı, Matriks otomatik başlatma ve otomatik giriş, saat eşitlemesi (S2.18), UPS. KURALLAR'a ya da
   ayrı bir işletim belgesine yazılmalı.
3. **(b → c) Geç başlatmada D+1 kararı (H6 ve E1.2'nin yeni hali).**
   - Yeni parametre `GecBaslatmaD1 = 0` (bugünkü davranış).
   - 1 olursa geç başlatmada her "D+1 bekliyor" pozisyonu için ilk tutarlı derinlik görüntüsüne bakılır:
     - Tavanda kilitliyse durum "D+1 tavanda acti" olur ve KURALLAR §3'ün D+1 tavan dalı uygulanır.
     - Değilse ve saat ≤ 10:30 ise "10:30 satilacak" olur.
     - 10:30'dan sonraysa hemen satılır (Last). Not: "| gec baslatma, derinlikle karar".
   - 0 iken "GOLGE GecD1: 1 olsaydi …" satırı yazılır.
   - Açılış fiyatı yerine derinlik kullanıldığı için bu bir kural yaklaşımıdır. Faz 2'den önce açılması önerilir.
4. **(a) H5 düzeltmesi.** Geç başlatmada da (`_gecBaslatma` dalı) `AcilisSonrasi`'ndaki bayat kontrolü (s. 628-631) açık
   pozisyonlar için çalıştırılsın. "Dünkü nedenle bugünün fiyatından" satış yerine "robot onceki gun seans sonunda
   calismiyordu" nedeni yazılsın. Fiyat ilk tutarlı turun `Last`'ı olur.

**Maliyet ve kanıt.** (3) için: D+1 tavanda açanları tutmak +3,6 puan, likitte 10:30 satışı +0,4 puan (`derin/RAPOR.md` D2).
Geç başlatmada bunları kör satmak kaybettirir. (1), (2) ve (4) kâr kesmez.
**Kategori:** (d) bekçi ve kontrol listesi · (b → c) geç D+1 · (a) H5. **Öncelik:** 1 (bekçi ve liste), 2 (diğerleri).

---

### S2.13: Robotun iki kez çalışması ve yanlış parametre

**Robotun bugünkü davranışı (v1.19, sanal).**
- **(a) Çift örnek:** her örneğin kendi `_poz` listesi ve `_gunlukGiris` sayacı var. Kilit dosyası yok.
  - İkisi de aynı sinyalde giriş açar. Kimlik `_gun + "-" + (_gunlukGiris+1)` olduğu için iki örnek **aynı kimliği** üretir
    (s. 1038).
  - `pozisyonlar.csv`'yi son yazan kazanır (s. 1409-1436). `sanal_emirler.csv` ve `olaylar.txt` dosyalarına ikisi de ekleme
    yapar (s. 1333, 1583). Çift satırlar oradan fark edilir, ama robot fark etmez.
  - Günde 16 giriş ve 24 açık pozisyon mümkün olur.
  - `OnStopped` (s. 346-360) bir örnek durunca kendi listesini yazar ve diğerinin yazdıklarını siler.
- **(b) Parametreler:** başlangıç satırı (s. 292-294) yalnız sürüm, abonelik sayıları ve alan varlığını yazar.
  **Parametre değerleri hiçbir yere yazılmıyor.** Aralık kontrolü yok. `PozisyonTL = 500000` olursa lot 10 katına çıkar.
- **(c) Yanlış `KlasorYolu`:** `Directory.CreateDirectory` yeni klasörü yaratır (s. 278). Loglar oraya yazılır, hazırlık
  bulunamaz ("Hazirlik dosyalari yok", s. 429). Matriks debug ekranında yalnız başlangıçta klasör yolu görünür (s. 298).
  Sessiz.

**Faz 2'de ne olur.** (a) iki gerçek emir gider. (b) tek bir UFUK −82 bin TL eder.

**Eleştirmene itiraz.** Yok.

**Önerilen savunma (tasarım), hepsi (a), davranış değişikliği yalnız hata durumunda.**
1. **Örnek kilidi** `robot\calisiyor.lock`:
   - İçerik: `Guid.NewGuid()`, `System.Diagnostics.Process.GetCurrentProcess().Id`, başlangıç zamanı, son nabız zamanı.
     Tam adlar kullanılır, yeni `using` yok.
   - İlk `OnTimer` turunda kontrol edilir. Kilit başka bir kimliğe aitse ve son nabız 2 dk'dan yeniyse bu örnek
     **pasif moda** geçer: hiçbir dosyaya yazmaz, giriş yapmaz, her dakika "IKINCI ORNEK: pasif" satırını `robot\olaylar.txt`'ye
     yazar ve `Debug()` ile ekrana uyarı basar.
   - Kilit eskiyse (> 2 dk) devralınır ve "kilit devralindi" yazılır. Nabız her 30 sn'de kilide yazılır. `OnStopped` kilidi
     yalnız kendisine aitse siler.
2. **Parametre satırı.** Başlangıçta bütün `[Parameter]` değerleri tek satırda yazılır. Varsayılandan farklı olanlar
   "UYARI parametre varsayilandan farkli: X=…" olarak hem olaylara hem `Debug`'a gider.
3. **Makul aralık kontrolü.** `PozisyonTL` 1.000-100.000, `AcikMaks` ≤ 20, `GunlukMaks` ≤ 12. Aralık dışındaysa robot yeni
   giriş yapmaz (`DUR` gibi) ve neden yazılır. Faz 2'de üst sınırlar kodda sabit tutulmalı, parametreyle aşılamamalı (c).
4. **Klasör uyarısı.** 09:30'da hazırlık yoksa `Debug()` ile Matriks ekranına "HAZIRLIK YOK: klasor X" yazılır. Bugün
   yalnız dosyaya yazılıyor.

**Maliyet ve kanıt.** Kâr kesmez. Tek risk, kilit dosyası mantığında bir hata yüzünden robotun kendini pasif sanması. Bu
yüzden pasif mod gün klasörüne değil `robot\olaylar.txt`'ye ve `Debug`'a yazılmalı, böylece hemen görülür.
**Kategori:** (a) kilit, parametre satırı, aralık, uyarı · (c) Faz 2 sabit sınırlar. **Öncelik:** 1.

---

## Orta

### S2.14: Kurum risk limiti, emir reddi, nakit ve takas (Faz 2)

**Robotun bugünkü davranışı (v1.19, sanal).**
- Sanal model reddi tanımıyor: `BekleyeniUygula` emri doğrudan açılmış sayar (s. 1036-1076). Nakit ve T+2 takas hesabı yok.
- Tavan fiyatı Matriks `LimitUp`'tan gelir. Okunamazsa hazırlıktaki değer kullanılır (s. 651, 659). **İkisi farklıysa
  loglanmaz.**
- Fiyat adımı sabit bir tablodan gelir (`Adim`, s. 1546-1550).

**Faz 2'de ne olur.** Eleştirmenin dediği gibi: ret gelirse sanal ile gerçek ayrışır ve ret yoğun günlerde gelir.

**Eleştirmene itiraz.** Yok.

**Önerilen savunma (tasarım).**
1. **(c) Ret işleme.** `OnOrderUpdate` → `OrdStatus.Rejected` gelirse pozisyon `Dolan = 0` ile "kapandi" olur, neden
   "reddedildi: OrdRejReason". Yeniden deneme olmaz. Kilit oluşmuşsa yeniden girmek kuyruğun en arkası demek, bu yüzden
   deneme yapılmaz. Reddedilen emrin günlük sayımdan düşüp düşmeyeceği Ali'nin kararı. Önerim düşmesi, çünkü KURALLAR §4'teki
   "emir anında sayım" dolum belirsizliği içindi, ret belirsiz değil.
2. **(c) Sermaye planı.** En kötü durumda gereken nakit: 12 açık × 50 bin + aynı gün 8 yeni × 50 bin, D+1 satışlarının
   parası T+2'de geldiği için. Kabaca 600-1.000 bin TL. Ya sınırlar sermayeye göre küçültülür, ya da `BekleyeniUygula`'da
   "kullanılabilir nakit" (`GetRealPositions` / hesap bilgisi) kontrolü yapılır.
3. **(a) Tavan farkı logu.** `TavanBazBelirle`'de `LimitUp > 0 && hz.Tavan > 0 && |LimitUp − hz.Tavan| > Adim / 2` ise bir
   kez "UYARI tavan farki X: Matriks …, hazirlik …" satırı yazılır.
4. **(c)** Faz 2'de fiyat adımı `GetPriceStepForBistViop` ile alınmalı. Tablo değişirse sabit tablo yanlış fiyat üretir.

**Kategori:** (c) ret, nakit, fiyat adımı · (a) tavan farkı logu. **Öncelik:** 2 (Faz 2 öncesi).

---

### S2.15: Kendi emrimizle eşleşme ve aynı hissede art arda girişler (ağırlık Faz 2'de)

**Robotun bugünkü davranışı (v1.19, sanal).** ANELE 10 Ara aynen anlatıldığı gibi oldu:
- 10:13:25'te 3.099 lot erken giriş, **tamamı süpürüldü** (16,00), yani kuyrukta bekleyen alış emri yok.
- 10:30'da dünkü 3.408 lot 16,09'dan satıldı.
- Kapanışta yeni pozisyon 15,74'ten satıldı.
- v1.19 burada iki satır yazardı: "GOLGE AyniHisse" (s. 1023-1029) ve 10:30'da "GOLGE 1030: … bugun de aday" (s. 1171-1173).
  Davranış değişmezdi (`AyniHisseAcikkenGiris = 1`).

**Faz 2'de ne olur.** Kendi emrimizle eşleşme yalnız şu durumda olur: hissede **bekleyen** bir alış emrimiz var, bu emir
kuyruğun **önünde**, ve aynı anda bu fiyattan ya da daha aşağıdan satış gönderiyoruz. Fiyat-zaman önceliğinde satışımız
önce tavandaki en eski alışla eşleşir. Emrimiz kuyruğun arkasındaysa başkasıyla eşleşir.

**Eleştirmene itiraz.** Senaryodaki ANELE örneğinde 10:30'da bekleyen alış emri yoktu, erken emir tamamen dolmuştu.
Dolayısıyla bu örnekte eşleşme riski yoktu. Risk, kuyrukta yeni bir emir bekleyip öne geldiği nadir bir anda vardır.
Abartılı, ama Faz 2'de basit bir ön kontrol ucuz olduğu için yapılmalı.

**Önerilen savunma (tasarım).**
1. **(c) Satış öncesi kontrol.** Bir hissede satış emri göndermeden önce aynı hissedeki bekleyen alış emirlerimiz iptal
   edilir ve `Canceled` onayı beklenir (S2.2 sırası). Ya da en azından satış fiyatı ≤ bekleyen alış fiyatıysa satış
   ertelenir. Kurumun kendi emriyle eşleşme önleme (self-trade prevention) özelliği olup olmadığı sorulmalı (d).
2. **(b) Aynı hisse kararı.** `AyniHisseAcikkenGiris` 2 hafta gölgede izleniyor (hakem kararı). Faz 2'den önce karar verilmesi
   gerekmez, çünkü (1) eşleşme riskini kendi başına çözüyor. Tek hisse yoğunlaşması bir risk sınırı konusu: "bir hissede en
   fazla 1 × `PozisyonTL`" (b).
3. **(d) Seri uzunluğu.** Hazırlıkta seri bilgisi var mı, kontrol edilmeli. `tahmin/puanlar/*.csv`'de `seri` sütunu var,
   robotun hazırlığında olup olmadığını doğrulamadım. 3. ve 4. tavan günlerindeki getiri akşam analiziyle ölçülmeli. Kural
   değişikliği veriye bağlı.

**Maliyet ve kanıt.** KTLEV 7-8-9 Ara üç girişin hepsi kârlı (+3.493 / +3.129 / +3.512 TL). Aynı hisse yasağı veya
büyüklük sınırı bu seriyi keserdi. Seri sonu riski (DSTKF Şubat 2025) gerçek, ama tek örnek.
**Kategori:** (c) satış öncesi kontrol · (b) aynı hisse ve yoğunlaşma · (d) seri analizi. **Öncelik:** 3.

---

### S2.16: Hazırlık dosyasının gelmemesi ya da bozuk model

**Robotun bugünkü davranışı (v1.19, sanal).**
- **(a) Hazırlık yoksa:** 09:00'dan sonra "Hazirlik dosyalari yok …" satırı yazılır (s. 426-430) ve robot dakikada bir yeniden
  dener (s. 316). 10:00'da `PuanGenel` "Puan yok … Bugun yeni giris yok" der (s. 695).
  - `_piyasaAcik` açılış eşleşmesiyle (≥ 30 hisse) true olur (s. 593-599), dolayısıyla D+1 kararları **verilir**
    (`AcilisSonrasi`, s. 600).
  - `_egitimSonu` boş olduğu için `OncekiGunMu` her zaman true döner (s. 687-690). Eleştirmen haklı: robot D+1 günü
    çalışmadıysa ve ertesi gün hazırlık da gelmediyse, D+2 pozisyonu D+1 gibi işlenir.
- **(b) Bozuk hazırlık:** eksik sütun sessizce NaN olur (`ozIdx = -1`, s. 452, 464). Satır uzunluğu kısa olan satır
  sessizce atlanır (s. 456). NaN oranı, aday sayısı, puan dağılımı kontrol edilmez. Canlıda aday sayısı 13 / 10 / 19 / 10
  oldu. 40 aday için bir uyarı yok.
- **(c) Model boyutu:** loglanır ("agac 119/108 … 189/132"), karşılaştırılmaz.

**Faz 2'de ne olur.** Bozuk puanla 8 yanlış gerçek giriş.

**Eleştirmene itiraz.** Yok.

**Önerilen savunma (tasarım).**
1. **(a) Hazırlık doğrulama logu.** `HazirlikYukle` sonunda şunlar yazılır: özellik başına NaN oranı (%20'yi aşan özellikler
   "UYARI"), hazırlıkta bulunmayan özellik sayısı (`ozIdx < 0`), atlanan satır sayısı. 10:00'da aday sayısı ve
   `puan_degme` ortalaması yazılır.
2. **(b) Bozuk gün freni.** Yeni parametre `HazirlikFreni = 0`. 1 olursa şu durumlarda o gün yeni giriş yapılmaz: hazırlıkta
   bulunmayan özellik > 0, ya da NaN oranı %50'yi aşan özellik > 2, ya da aday sayısı > 35. 0 iken "GOLGE HazirlikFreni"
   satırı yazılır. Eşikler canlı 4 günün dağılımına göre geniş tutuldu.
3. **(a) `egitim_sonu` boşken yedek.** Robot her gün `KapanisOku` sonunda `robot\son_islem_gunu.txt` dosyasına bugünün
   tarihini yazar. `_egitimSonu` boşsa `OncekiGunMu` şöyle karar verir: durum tarihi, bilinen son işlem gününe eşit ve
   aradaki hafta içi günleri tatil listesinde ise "evet". Tatil listesi `yarim_gunler.txt` gibi elle tutulan bir dosya.
   Basit sürüm: durum tarihi ile bugün arasında tatil olmayan bir hafta içi günü varsa "hayır". Tatil listesi eksikse
   yanlış "kaçırıldı" kararı verir ve açılışta satar. Bu yüzden önce gölge olarak loglanması önerilir.
4. **(d) Akşam görevi** hazırlıkla birlikte `hazirlik_<tarih>_ozet.txt` yazar: satır sayısı, NaN oranları, örnek puanlar,
   önceki günle fark. Robot bu dosyayı loglar.

**Kategori:** (a) doğrulama logu ve `egitim_sonu` yedeği · (b) bozuk gün freni · (d) akşam özeti. **Öncelik:** 2.

---

### S2.17: Pozisyon dosyasının bozulması

**Robotun bugünkü davranışı (v1.19, sanal).**
- `PozisyonlariOku` (s. 1439-1469): bütün satırlar **tek bir try** içinde okunur (s. 1444-1466).
- **Yarım kalan satır** genellikle 17'den az alan içerir ve `c.Length < 17` ile **sessizce atlanır** (s. 1450). İstisna
  olmaz, sonraki satırlar okunur, ama atlanan satır için log yok.
- 17 alanı olup bozuk bir sayı içeren satır (`int.Parse`, s. 1454) istisna atar. Döngü biter, **kalan bütün satırlar
  kaybolur**. Yalnız "pozisyonlar.csv okuma hata: …" satırı yazılır (s. 1466).
- Bir sonraki `PozisyonlariYaz` eksik listeyi yazar. `File.Replace` eski (bozuk ya da kısmen doğru) dosyayı `.bak` yapar
  (s. 1381), iki yazımdan sonra da iyi kopya kalmaz.
- `KurtarmaYolu` yalnız asıl dosya **yoksa** çalışır (s. 1393). Başlığı bozuk ya da içi sıfırlarla dolu bir dosya "var"
  sayılır.
- `File.WriteAllText` diske boşaltmayı (flush) zorlamaz. Elektrik kesintisinde `File.Replace` ile yerine konmuş dosyanın
  içeriği eksik olabilir (NTFS yalnız meta veriyi günlüğe yazar).

**Faz 2'de ne olur.** Kaybolan satır yetim gerçek pozisyon demek (S2.6 mutabakatı yakalar).

**Eleştirmene itiraz.** Kısmen: "5. satır yarım kalınca kalan 3 pozisyon yok olur" ancak yarım satır 17 alana sahipse
doğru. Tipik yarım satır sessizce atlanır ve diğerleri okunur. Ama bu da kötü, çünkü log yok. Asıl risk Eleştirmenin
söylediğinden geniş: başlığı bozuk ya da sıfır dolu dosya kurtarmayı hiç tetiklemiyor.

**Önerilen savunma (tasarım), hepsi (a).**
1. **Satır başına try.** Her satır kendi try bloğunda okunur. Atlanan ve hatalı satırlar sayılır.
2. **Başlık kontrolü.** İlk satır `PozBaslik` değilse dosya bozuk sayılır ve `.bak`/`.tmp` başlık kontrolüyle denenir.
3. **Bozuk dosyanın saklanması.** Bir satır bile atlandıysa ya da başlık bozuksa, yeniden yazmadan önce dosya
   `pozisyonlar_bozuk_<yyyyMMdd_HHmmss>.csv` olarak kopyalanır. "UYARI: pozisyonlar.csv'de N satir okunamadi; kopya …"
   satırı yazılır.
4. **Günlük kopya.** `KapanisOku` sonunda `robot\yedek\pozisyonlar_<gün>.csv` yazılır (aynı sütunlar, yeni dosya).
5. **Sayı karşılaştırması.** `KapanisOku` sonunda `robot\son_durum.txt` dosyasına açık pozisyon kimlikleri yazılır. Ertesi
   gün `GunKontrol` bu dosyayı okuduğu listeyle karşılaştırır. Eksik kimlik varsa "UYARI: dun aksam acik olan X bugun okunamadi"
   yazılır ve yeni giriş durur (`DUR` gibi).
6. **Diske boşaltma.** `DosyaYaz`'da `File.WriteAllText` yerine `System.IO.FileStream` + `Flush(true)` (.NET 4 API'si,
   tam adla) kullanılır.

**Maliyet ve kanıt.** Kâr kesmez. 5. madde yalnız veri kaybında girişi durdurur.
**Kategori:** (a). **Öncelik:** 1 (Faz 2 öncesi şart, ama sanalda da ucuz).

---

### S2.18: PC saatinin kayması

**Robotun bugünkü davranışı (v1.19, sanal).** Bütün zamanlar `TrSimdi() = DateTime.UtcNow.AddHours(3)` (s. 364) ile PC
saatinden gelir. PC 45 sn geri kalırsa:
- `TabanAl` (09:50-09:54) ve `AcilisSeansiTopla` (09:55:30-10:00, s. 318) gerçek 09:56:15-10:00:45'e kayar.
  - `AuctionSon`/`AuctionToplam` sürekli işlemin ilk 45 sn'sindeki değerleri alır. `Degisti` kontrolü (s. 583) açılış seansında
    eşleşmemiş hisseleri de "açılış seansında eşleşti" sayar. Açılış fiyatı ilk 45 sn'nin son fiyatı olur.
  - Puan (`acilis`, `acilis_mesafe`, `m_acilis_tavan`) bozulur. Eleştirmen haklı.
- **18:00 kararı gerçek 18:00:45'te verilir.** O an kapanış emir toplaması başlamıştır. Defter toplama defteridir ve satış
  emirleri tavanın altında görünüp `Kilit = false` üretebilir.
  - Kilitli pozisyon yanlışlıkla satılabilir. Tersi de olabilir: yalnız alışlar görünür ve sahte kilit oluşur.
- 10:30 satışı ve `ErkenAcilisSaniye` aynı ölçüde kayar. Bunların etkisi küçük.

**Faz 2'de ne olur.** Aynısı. Ek olarak, 18:00:45'te gönderilen kapanış seansı emri hâlâ toplama penceresine düşer. Bu
kısım zararsız.

**Eleştirmene itiraz.** Yok. Hakem "operasyon notu" diye kapatmıştı. 18:00 kararının toplama defterine düşmesi bu kararın
gözden kaçan bir sonucu.

**Önerilen savunma (tasarım).**
1. **(a) Kayma ölçümü.** THYAO `AddSymbol` ile ekli (s. 279).
   `barDataCurrentValues.GetLastUpdateForSymbol(Symbol, SymbolPeriod).LastTickTime` (teknik doküman s. 22-23, doğrulanmalı)
   ile `TrSimdi()` farkı, sürekli seansta her nabızda yazılır. Medyan fark 5 sn'yi aşarsa "UYARI PC saati veri saatinden
   X sn farkli" yazılır. Alan çalışmazsa yedek yöntem: XU100 `Last` değişimlerinin 18:00:00 civarında durduğu an, robot
   saatine göre loglanır (kaba ölçüm).
2. **(a) 18:00 kararını toplama defterinden koru.** Çakışan defter algısı (S2.4-2) toplamanın çoğunu yakalar. Ek olarak
   `SeansSonu` kilit durumunu o anki turdan değil, `_surekliBitis − 5 sn` öncesinin son tutarlı görüntüsünden almalı.
   Bunun için hisse başına "17:59:55'e kadarki son kilit durumu" bellekte tutulur. Saat doğruysa sonuç aynı, saat ileri
   ya da geri kaymışsa karar sürekli seans görüntüsüyle verilir. Saat 45 sn geriyse bu yetmez. (1) ile birlikte
   uygulanmalı.
3. **(d)** Kurulum listesine w32time eşitlemesi (günde birkaç kez) ve elle kontrol eklenmeli (S2.12-2).

**Kategori:** (a) ölçüm ve koruma · (d) işletim. **Öncelik:** 2.

---

## Düşük

### S2.19: Borsa genelinde teknik arıza, beklenmedik seans değişikliği, yarım gün listesindeki hata

**Robotun bugünkü davranışı (v1.19, sanal).**
- Seans sonu yalnız `yarim_gunler.txt`'den ya da sabit 18:00'den gelir (s. 396-416).
- 14:00-15:30 arızasında defter boşsa tur atlanır. 5 dk sonra "seans erken bitmis olabilir … ya da veri kesintisi" uyarısı
  yazılır (s. 804-813). Defter donuksa S2.8 durumu olur.
- Seans 18:30'a uzatılırsa robot 18:00'de karar verir. Kapanışı 18:08:30'da (seans bitmeden) okur ve o andaki `Last`'ı
  kapanış sayar.
- Listede 12:40 yazıyorsa: `b ≤ 18:00` ve `b > 10:30` olduğu için kabul edilir, karar 10 dk geç verilir. O an toplama
  defteri vardır (S2.18 sorunu).
- Liste eksikse robot 12:30'dan 18:00'e kadar boş defter okur. 18:00'de 60 sn kuralı yüzünden **bütün pozisyonlar "bilinmiyor
  → kapanışta sat"** olur. 1. sorunun cevabı: o anki görüntüyle (yoksa bilinmiyor) karar verir, son geçerli görüntü 60 sn ile
  sınırlı.

**Faz 2'de ne olur.** Gün boyunca verilen bütün kapanış kararları yanlış saatte verilmiş olur.

**Eleştirmene itiraz.** Yok. Olasılık düşük.

**Önerilen savunma (tasarım).**
1. **(a) Elle seans bitişi dosyası.** `C:\TavanData\robot\SEANS_BITIS` (içerik `HH:mm`) her dakika okunur. Varsa o günün
   `_surekliBitis`'ini değiştirir ve "Seans bitisi elle X yapildi" satırı yazılır. 2. soruya cevap: bugün böyle bir yol yok.
   Ali telefondan uzak masaüstüyle dosya koyabilir.
2. **(b)** Bütün izlenen hisselerde 5 dk'dan uzun boş defter varken gelinen 18:00 kararında S2.11'deki son bilinen kilit
   kuralı kullanılır (aynı parametre).
3. **(d)** `GetSessionTimes` test betiği (oturum 01 açık konu 8). Çalışıyorsa yarım gün ve uzatma otomatik okunur.

**Kategori:** (a) elle seans bitişi · (b) son kilit kuralı · (d) test betiği. **Öncelik:** 3.

---

## Önerilen değişikliklerin kategoriye göre listesi

### (a) Hata/sağlamlık düzeltmesi: doğrudan yapılabilir, normal günde davranış aynı
| No | Değişiklik | Senaryo | Yer |
|---|---|---|---|
| a1 | Örnek kilidi (`calisiyor.lock`, ikinci örnek pasif) | S2.13 | ilk `OnTimer`, `Nabiz`, `OnStopped` |
| a2 | Parametre değerleri başlangıç satırına, varsayılandan farklılar UYARI ve `Debug`; makul aralık dışında giriş yok | S2.13 | `OnInit` |
| a3 | `PozisyonlariOku` satır başına try, başlık kontrolü, bozuk dosya kopyası, günlük yedek, "dün açık / bugün okunan" karşılaştırması, `Flush(true)` | S2.17 | s. 1376-1469 |
| a4 | Veri donması algısı (XU100/THYAO 60 sn değişmezse giriş ve karar dondurma), hisse düzeyi tazelik notu | S2.8 | `SeansIci`, `DefterOku` |
| a5 | Çakışan defter (en iyi alış ≥ en iyi satış) = toplama/yırtık → `DefterOk = false`, sayaç | S2.4, S2.5, S2.18 | `DefterOku` |
| a6 | Satılabilirlik etiketi ("GOLGE satilamazdi / kismen", "kapanista eslesme yok"), `LimitDown` `TryParse` ile | S2.3 | `AcilisSonrasi`, `Satis1030`, `KapanisOku` |
| a7 | `CikisFiyati` bayatlık: "last_bayat HH:mm", "bugun islem yok" | S2.3, S2.9 | s. 1292 |
| a8 | Bozulma DOLUM açıklamasına ilk önde lot, `IptalToplam`, girişten bu yana süre | S2.2, S2.7 | s. 1107 |
| a9 | Erime izi satırları (kuyruk %50 azaldı / kuyruk bitti) | S2.1 | yeni `ErimeBak` |
| a10 | Toplu iptal uyarısı | S2.7 | `KuyrukIlerlet` s. 1146 |
| a11 | Tek hissede durdurma uyarısı (2 dk boş defter, diğerleri akıyorken) | S2.9 | `SeansIci` |
| a12 | 18:00 sistem arızası satırı | S2.11 | `SeansSonu` |
| a13 | H5 düzeltmesi: geç başlatmada bayat pozisyon kontrolü | S2.12 | `AcilislariBelirle` geç dalı |
| a14 | Hazırlık doğrulama logu (NaN oranı, eksik özellik, atlanan satır, aday sayısı), `egitim_sonu` boşken yedek (önce gölge) | S2.16 | `HazirlikYukle`, `OncekiGunMu` |
| a15 | Tavan farkı logu (`LimitUp` / hazırlık) | S2.14 | `TavanBazBelirle` |
| a16 | PC saati / veri saati kayma ölçümü; `SeansSonu` kilit durumunu `_surekliBitis − 5 sn` öncesinden alma | S2.18 | `Nabiz`, `SeansSonu` |
| a17 | `SEANS_BITIS` elle seans bitişi dosyası | S2.19 | `SeansSaatiOku` |
| a18 | `TedbirYukle` (dosya varsa) ve "(T:…)" / "GOLGE Tedbir" logu | S2.5 | `HazirlikYukle` yanında |
| a19 | Emir anında duvar yeniden kontrolü, yalnız log ("GOLGE UyumEmirAni") | S2.10 | `BekleyeniUygula` erken dalı |

### (b) Gölge parametre ya da izleme: strateji kararı Ali'nin, varsayılan kapalı (bugünkü davranış)
| No | Parametre (varsayılan) | Ne yapar | Senaryo |
|---|---|---|---|
| b1 | `ErimeCikisModu = 0` | baskı ≥ 0,3 / erime ≥ %30'da "tavandan satsaydık" gölgesi ve gün sonu sonucu | S2.1 |
| b2 | `IptalBitisSn = 5` (yalnız gölge) | kalan kuyruk emri için "iptal olsaydı N lot dolmazdı / kaçardı" | S2.2 |
| b3 | `GirisFreniModu = 0`, `EndeksFrenBinde = 25` | günlük zarar, toplam maruziyet ve XU100 −%2,5 yalnız yeni girişi durdurur (çıkış yaptırmaz). **Faz 2 öncesi 1 önerilir** | S2.4 |
| b4 | `GeceSinirModu = 0` | gece maruziyeti sınırını aşan kısmı en düşük puandan başlayarak kapanışta satar | S2.3 |
| b5 | `KuyrukAcilisSaniye = 0`, `MinKilitSn = 0` | kuyruk bacağında açılış bölgesi ve en az kilit süresi (atlanan sinyal de loglanır) | S2.7 |
| b6 | `SonKilitDakika = 0` | 18:00'de veri yoksa son bilinen (≤ N dk, ≥ 30 dk süren) kilitle geceye kal | S2.11, S2.19 |
| b7 | `GecBaslatmaD1 = 0` | geç başlatmada D+1 kararını derinlikten ver (H6) | S2.12 |
| b8 | `TedbirliAday = 1` | 0 olursa brüt takas / tek fiyat hisseleri aday olmaz | S2.5 |
| b9 | `HazirlikFreni = 0` | eksik özellik, aşırı NaN ya da > 35 aday olursa o gün giriş yok | S2.16 |
| b10 | (mevcut) `OnayTur`, `AyniHisseAcikkenGiris`, `RiskModu` | zaten gölgede; karar gölge verisiyle | S2.7, S2.15 |
| b11 | tek hisse yoğunlaşma sınırı; sektör/tema korelasyon sınırı | sektör dosyası gerekir | S2.4, S2.15 |

### (c) Faz 2 ön koşulu: gerçek emirden önce şart
| No | Konu | Senaryo |
|---|---|---|
| c1 | Emir katmanı: gönderme, `OnOrderUpdate` durum makinesi, gerçek dolumun `dolan`'a yazılması, sanal modelin yalnız gölge kalması | S2.6, S2.2, S2.14 |
| c2 | Açılışta ve yeniden başlatmada `GetRealPositions` + açık emir mutabakatı; fark varsa yeni giriş durur, kurum esas alınır | S2.6 |
| c3 | Paralel deneme dönemi (günde 1-2 küçük gerçek emir, en az 2 hafta) | S2.6, S2.10 |
| c4 | İptal altyapısı ve sıra: iptal → `Canceled` onayı → sonra satış; satış öncesi aynı hissedeki alış emirleri iptal | S2.2, S2.15 |
| c5 | Çıkış emirleri: tavandan sat (limit tavan, kalanı iptal edip alışlara), kapanış seansında taban limit, eşleşmezse D+1 açılışta taban limit | S2.1, S2.11 |
| c6 | "Satış bekliyor" durumu (taban kilidi / brüt takas / durdurma), akşam görevinin bu durumu tanıması | S2.3, S2.9 |
| c7 | Tedbirli hisse Faz 2'de aday değil (`TedbirliAday = 0`), KURALLAR §1 maddesi | S2.5 |
| c8 | Yeni giriş freni açık (`GirisFreniModu = 1`) | S2.4 |
| c9 | Erken bacak emir tipi kararı (önerim Tavan + KİE), emirden hemen önce duvar kontrolü, KURALLAR §2 ve simülatör uyumu | S2.10 |
| c10 | Sabit üst sınırlar kodda (pozisyon TL, açık, günlük), fiyat adımı `GetPriceStepForBistViop` ile | S2.13, S2.14 |
| c11 | Ret işleme ve sermaye/nakit planı (T+2) | S2.14 |
| c12 | Felaket stopu açılacaksa satışın derinlik yürüyerek modellenmesi | S2.1 |

### (d) Robot dışı: işletim, kurum, akşam görevi
| No | Konu | Senaryo |
|---|---|---|
| d1 | Yerel bekçi betiği (Görev Zamanlayıcı, `olaylar.txt` tazeliği → telefona bildirim) | S2.12 |
| d2 | Kurulum kontrol listesi: Windows Update aktif saatleri, otomatik yeniden başlatma kapalı, uyku kapalı, Matriks otomatik başlatma/giriş, w32time, UPS, mobil hat | S2.11, S2.12, S2.18 |
| d3 | Akşam görevi `tedbir_<tarih>.csv` (VBTS) ve `kumulatif.py`'de tedbirli işlemlerin ayrı gösterimi, 7 Ara'dan geriye dönük | S2.5 |
| d4 | Kurumdan yazılı bilgi: brüt takasta satış kısıtı, emir paketinde iptal yasağı, bağlantı kopunca emir iptali, self-trade önleme, kapanış seansı emir tipleri | S2.5, S2.6, S2.11, S2.15 |
| d5 | Akşam/sabah KAP taraması → `gece_uyari_<tarih>.txt` | S2.3 |
| d6 | Hazırlık özeti dosyası (satır, NaN, puan dağılımı) | S2.16 |
| d7 | TavanKayit kaydıyla incelemeler: EGEPO 9 Ara erimesinin işlem/iptal payı; Matriks'in durdurma ve toplama sırasında derinliği nasıl gösterdiği | S2.7, S2.9, S2.18 |
| d8 | `GetSessionTimes` / `Open` / `LastTickTime` test betiği (oturum 01 açık konu 8) | S2.18, S2.19 |
| d9 | Analizler: XU100 gün içi −%2,5 günlerinde girişlerin getirisi; seri uzunluğuna göre getiri; erken bacak kayması; H1 testi ve erime/baskı ızgarasının daha çok günle ve robotun filtresiyle yeniden koşulması (`strateji.py`) | S2.1, S2.4, S2.10, S2.15 |
| d10 | Devre kesici / kriz günü için `DUR` ve uzak erişim talimatı | S2.4 |

### Öncelik sırası önerisi (hakeme)
1. **Hemen (a):** a1, a3, a4, a6-a8, a13. Bunlar kâr kesmez ve sanal sonuçların doğruluğunu artırır.
2. **Hemen (b), gölge:** b1, b2, b5. Erime/iptal kararının verisi bunlarla birikir. Simülatördeki 7 günlük kanıt karar için
   yetersiz.
3. **Faz 2 kapısı (c):** c1, c2, c4, c6, c7, c8, c3. Bunlar olmadan gerçek emre geçilmemeli.
4. **Robot dışı (d), paralel:** d1-d4. Bunlar Ali ve kurumla yapılacak işler.
