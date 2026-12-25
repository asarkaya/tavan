# Tavan robotu kural kitabı (v1, 6 Aralık 2026)

Bu dosya robotun kurallarının tek kaynağıdır. Yalnız örneklem dışı ya da çok dönemli testte işimize yaradığı görülen
bulgular girer; her kuralın yanında kanıtı var. Robot **emir göndermez**: şimdilik kayıt verisi üzerinde her akşam
kâğıt üstü çalışır (`robot.py`). Canlıya geçmeden önce bu kurallar birkaç hafta ileriye dönük izlenecek.

Parametreler `robot.py` içindeki `AYAR` sözlüğündedir; aşağıdaki değerler varsayılanlardır.

## 1. Aday seçimi (gün başında)

| Kural | Değer | Kanıt | Durum |
|---|---|---|---|
| Günlük tutma puanı, kuyruk girişi | `puan_degme` ≥ 0,75 | 2022-2026 walk-forward: işlem başı +%1,35 (filtresiz +%0,18), 20 çeyreğin 20'si kârlı (tahmin) | kanıtlı |
| Günlük tutma puanı, erken giriş | `puan_yak1` ≥ 0,60 | Tavana %1 kala girişte +%1,24, zararlı yıl yok (tahmin) | kanıtlı |
| Gün içi açılış | açılış / baz − 1 > %2 | 1 dk 2026: +%1,09, 6/6 ay (kayıt); günlük 2022-2026: 20 çeyreğin 18'i kârlı (tahmin) | kanıtlı |

Canlı robotta açılış, açılış seansı eşleşmesi ya da 10:15'e kadarki ilk sürekli işlemdir; daha geç ilk işlemini yapan hisse
aday olmaz ve D+1 kararı almaz (`GOLGE GecAcilis` diye kaydedilir; oturum 01 E1.15). `m_acilis_tavan`: 10:00'da
açılışı belli olup tavanda açanların hazırlıktaki hisse sayısına oranı. Python tanımı (`ozellikler.py`) günün bütün
açılışlarını sayar; açılış seansında eşleşmeden (işlemsiz) tavanda açan hisseleri robot 10:00'da göremez. Fark şu an
küçük (puan farkına etkisi ≈ 0,001; hakem notu, oturum 01).

Puan ve açılış birleşimi (puan ≥ 0,75 ve açılış > %2: +%1,96, 20/20 çeyrek) sonuçlara bakıldıktan sonra seçildi;
ileriye dönük teyit bekliyor. Puan, sabah açılış fiyatlarıyla hesaplanır (`tahmin/puanla.py`).

- **Tavanda açan hisse alınmaz.** Puan, açılış filtresi ve çıkış kurallarının hepsi tavanda açmayan olaylardan
  çıktı (`tahmin/kod/model.py` `olay_kumesi`); tavanda açanlarda kuyruk emri pratikte yalnız tavan bozulurken dolar.
  Kanıt dışı olduğu için hariç (`AYAR["tavanda_acani_al"]`).

## 2. Giriş

| Bacak | Tetik | Emir | Kanıt |
|---|---|---|---|
| Erken | Tavana ≤ %1 kala, son 30 sn'de ≥ %0,3 yükseliş, tavana kadar satış duvarı ≤ 5 milyon TL | Tavandan limit alış: satış kademelerini süpürür, kalanı kuyruğa girer | Simülatörde puanlı erken kural 3 günde en iyi (strateji); dolum riski düşük |
| Kuyruk | İlk kilit (satış tarafı boş, en iyi alış tavanda) | Tavandan limit alış, kuyruğun sonuna | Puan filtresiyle pozitif; dolum ters seçimli |

- **Ani sıçrama (kuyruk bacağı): filtre değil, yalnız kaydedilir.** Aynı dakika içinde tavanın %3 altından tavana
  gelenlerin hepsinde tutma %45, ortalama −%2,2 (Temmuz-Aralık 2026, 1 dk). Ama robotun adaylarında (açılış > %2)
  fark küçük: tutma %70 / %72, kuyruk getirisi +%0,81 / +%1,18 (204 / 623 olay). Elemek kârlı işlemleri de atar;
  defterin `not` sütununa yazılır, olay biriktikçe yeniden bakılır.
- Aynı hissede günde tek pozisyon (önce gelen bacak). Son giriş saati 17:30 (yarım günde sürekli seans bitişinden 30 dk
  önce; canlı robot yarım günleri `C:\TavanData\robot\yarim_gunler.txt` dosyasından okur, satır biçimi `2027-03-08;12:30`
  (sürekli seans bitişi). Liste repo'da `robot/yarim_gunler.txt`; BIST resmi takviminden elle doldurulur).
- **Erken bacakta açılış bölgesi yok (v1.19, Ali'nin kararı 2026-12-10, oturum 01 E1.3):** erken sinyalin hız
  karşılaştırmasındaki önceki fiyat sürekli seansın ilk 30 saniyesinden alınamaz (`ErkenAcilisSaniye = 30`); erken
  giriş en erken 10:01:00. Gerekçe: erken bacağın kanıtı simülatörden geliyor ve simülatör açılış seansı fiyatını
  göremiyor; UFUK (7 Ara, −8.231 TL) tam bu bölgeden girildi.
- **Uyum kuralı (erken bacak, yalnız canlı robotta):** tavana kadar satış duvarı emir tutarının en az 2 katı olmalı
  (`DuvarMinKat = 2`); değilse sinyal atlanır. Gerekçe §4 "tavan yaratmaya dönük emir yok": duvar emrimizden küçükse
  emrimiz tavanı tek başına kilitler. Kanıt değil uyum tercihi. **Kâğıt robotta (`robot.py`) ve simülatörde
  (`strateji.py`) yok;** canlı ile kâğıt arasındaki bilinen farktır (oturum 01 E1.11). Örnek: 7 Ara INTEK erken sinyali.
- Önceki günden elde pozisyon varken aynı hisseye yeni giriş **yasak değil** (iki kural bağımsız uygulanır; çakışma
  test edilmedi). Canlı robot bu durumu `GOLGE AyniHisse`, D+1 10:30 satışında hisse bugün de aday ya da kilitliyse
  `GOLGE 1030` diye kaydeder (oturum 01 E1.7). Yasaklamak (`AyniHisseAcikkenGiris = 0`) Ali'nin kararıdır.

## 3. Çıkış

| Durum | Kural | Kanıt (kapalı test) |
|---|---|---|
| Gün tavanda kapandı, D+1 tavanda açtı | Açılışta satma. D+1 tavanda kapanırsa D+2 açılışında, kapanmazsa D+1 kapanış seansında sat | +3,6 puan (2025-2026, 362 olay); 2021-2024'te her yıl +2,5 ile +3,9 |
| Gün tavanda kapandı, D+1 tavanda açmadı, likit hisse (20 günlük ort. hacim ≥ 30 milyon TL) | Açılış seansında değil, 10:00-10:30 arasında sat (simülasyonda 10:30 fiyatı) | +0,4 puan (2026, 3.451 olay); 1 dk teyit |
| Aynı, az likit hisse (< 30 milyon TL) | Açılış seansında sat | Az likitte fark +0,08, makas silebilir |
| Gün tavanda kapanmadı (bozuldu) | Gün kapanış seansında sat | Kapanış = ertesi açılış; ertesi gün açılış seansında satmak −0,3 puan daha kötü |

Birleşik etki (2024-12 → 2026-12, puan ≥ 0,75): işlem başı +%1,27 → +%2,22; tutanlarda başa baş dolum %50,5 → %36,9.

## 4. Risk sınırları (varsayılan, kanıt değil tercih)

- Pozisyon başı 50.000 TL.
- Günde en fazla 8 yeni pozisyon, aynı anda en fazla 12 açık pozisyon.
- Sayım tanımı (oturum 01 E1.11): günlük sınır **emir anında** sayılır (canlıda emrin dolup dolmayacağı o an bilinmez;
  dolmayan kuyruk emri de sınırdan düşer). Açık sınırına bekleyen (dolmamış) emirler de dahildir. `robot.py` şu an
  dolmayan emirleri sınırdan önce eliyor (geriye bakarak); bu, kâğıt robotun canlıdan ayrıştığı bilinen bir noktadır.
- Tüm emirler mevcut fiyat hareketini takip eder; tavan yaratmaya dönük emir yok.
- **Canlı robotta gölge risk sınırları (TavanRobot v1.7, oturum 01 E1.5; kanıt yok, test edilmedi):** felaket stopu
  (ortalama maliyetin %7 altı), günlük zarar sınırı (bugün kapanan + açık pozisyonların maliyete göre zararı 6.000 TL),
  toplam maruziyet (açık + bekleyen + yeni emir 300.000 TL), gece maruziyeti (300.000 TL, yalnız kayıt). Varsayılan
  `RiskModu = 0`: robot bunları **uygulamaz**, yalnız `GOLGE ...` satırı yazar. Uygulamaya almak ve eşikler Ali'nin
  kararıdır; önce `strateji.py` geniş stop ızgarasında (%5/%7/%10) denenmeli.
- **Maliyet varsayımı: taraf başına %0,075** (alış ve satışta ayrı ayrı; Ali'nin kararı 2026-12-10, oturum 01 E1.10).
  `robot.py` ve `canli/kumulatif.py` bunu kullanıyor; canlı robot maliyet hesaplamaz (yalnız fiyat ve lot yazar).
  `strateji.py` (PR #2 dalı) hâlâ %0,05: bu değere çekilmeli (robot dışı açık konu).
- **Acil durdurma:** `C:\TavanData\robot\DUR` dosyası varsa robot yeni sanal giriş yapmaz (açık pozisyonların takibi sürer).
- **Parametre aralığı ve tek örnek (TavanRobot v1.25, oturum 02 K2.6):** `PozisyonTL` 1.000-100.000, `GunlukMaks` 0-12,
  `AcikMaks` 0-20, `PuanKuyrukYuzde` 50-99, `PuanErkenYuzde` 40-99, `FelaketStopYuzde` 0-30, mod parametreleri 0-1 dışındaysa
  yeni giriş yapılmaz (DUR gibi). Aynı anda ikinci robot örneği çalışırsa (`robot\calisiyor.lock`) ikincisi pasif kalır,
  hiçbir dosyaya yazmaz.
- **Veri kaybında giriş yok (v1.26, K2.7):** dün kaydedilen bir pozisyon kimliği (`robot\son_durum.txt`) bugün
  `pozisyonlar.csv`'de yoksa yeni giriş durur; Ali dosyayı düzeltip yeniden başlatır ya da kaybı kabul edip
  `son_durum.txt`'yi siler.

## 5. Geçmiş performans (betimleyici, `gecmis.py`)

Dönem 2024-12-09 → 2026-12-04, günlük ve saatlik Yahoo verisi, örneklem dışı puanlarla. Erken bacağın hız ve duvar
koşulu günlük veride uygulanamaz; aynı hisse-günde iki bacak da uygunsa erken sayılır.

| | İşlem | Yılda | Tutma | Eski çıkış | Yeni çıkış (bölüm 3) | Fark (gün kümeli %95 aralık) |
|---|---|---|---|---|---|---|
| İki bacak | 1.502 | 758 (günde 8 sınırıyla 660) | %69,8 | +%1,57 | **+%2,26** | +0,69 (0,41 / 0,94) |
| Erken | 1.265 | 638 | %67,4 | +%1,51 | +%2,16 | +0,65 |
| Kuyruk | 237 | 120 | %82,7 | +%1,94 | +%2,80 | +0,86 |

- Yıllar: 2025 erken +%2,79 / kuyruk +%3,61; 2026 erken +%1,88 / kuyruk +%1,63. 9 çeyreğin hepsi pozitif
  (2024 son çeyrek 18 işlemle +%0,05).
- **İki önemli iyimserlik:** (1) Kuyrukta dolum varsayılıyor; tutan tavanların %24'ünden azında dolarsa kuyruk bacağı
  zarar eder (bozulanlarda emir hep dolar). Simülatörde kilitte kuyruğa girişte tutanların %43'ü doldu.
  (2) Erken bacakta geçmiş giriş fiyatı tavanın %1 altı; simülatörde gerçek süpürme ortalaması tavanın %0,5 altı
  (13 dolum). Bu, erken bacağın getirisini yaklaşık 0,5 puan düşürür (+%2,16 → ~+%1,66).

## 6. Bilerek eklenmeyenler

| Bulgu | Neden |
|---|---|
| KAP/haber (BISTECH, olağan dışı hareket bildirimi) | Etki gerçek ama puan zaten taşıyor, katkı yok |
| AKD para giriş-çıkışı | Puana katkı yok |
| Kilitli dakika satış akışıyla uyarı | AUC 0,59, uyarıda satmak kazandırmıyor |
| İlk bozulmada sat, erime, baskı çıkışları | Gerçekçi fiyatla başa baş ya da 3-4 günlük veri |
| Kırılmada al | Kenar yok |
| Süpürme süresi kuralı | Çapraz doğrulamada tutmadı |
| Değme saati | Etkisiz |
| Mikro hipotezler H1-H8 | Test için olay birikiyor; geçerse eklenir |
| Tavanda açanları kuyrukta almak | Kanıt dışı (bölüm 1) |
| Ani sıçramayı elemek | Robotun adaylarında fark küçük (bölüm 2) |

## 7. Kâğıt üstü çalıştırma

Her iş günü akşam görevi (18:44 İstanbul) `strateji.py` ızgarasından sonra `robot.py`'yi çalıştırır; defter ve günlük
rapor `/mnt/project-files/robot/kagit/` altındadır. 2-4 Aralık girişleri geriye dönük denemedir (kurallar bu günler
görüldükten sonra donduruldu); ileriye dönük sayım 7 Aralık girişleriyle başlar ve raporda ayrı gösterilir.
Kural değişikliği yalnız bu dosyada, gerekçesiyle yapılır.

## 8. Canlı robotta gölge kurallar (oturum 02, TavanRobot v1.21+)

Bu kurallar **uygulanmaz** (mod parametreleri varsayılan 0); robot yalnız `GOLGE ...` satırı ve `<gün>\golge.csv`
satırı yazar. Açma kararı Ali'nin, ölçüt `tartisma/oturum_02/kararlar.md` bölüm 4 (en az 10 iş günü,
`robot/golge_degerlendir.py` tablosu). Kanıt değil, ölçüm.

- **Erime/baskı çıkışı (`ErimeCikisModu`, v1.21, K2.2):** kilitli ve dolmuş pozisyonda son 30 sn satış / tavandaki
  kuyruk ≥ 0,30 (`ErimeBaskiYuzde`, pencere ≥ 10 sn) ya da kuyruk kilit içi zirvesinden %30 erimiş (`ErimeYuzde`,
  zirve ≥ 2 × dolan) ise "tavandan satılırdı" (min(dolan, kuyruk) lot). Tahmini kuyruk bitişi 1,5 sn'den kısaysa
  "yarış kaybedilebilir" diye ayrı gruplanır. §6'daki "erime, baskı çıkışları eklenmedi" kararı geçerli; gölge yalnız
  canlı veriyle yeniden ölçer.
- **Kalan kuyruk emri iptali (`IptalModu`, v1.22, K2.3):** bugünkü kuyruk emrinin kalanı, bütün tavan kuyruğunun tahmini
  bitişi (kuyruk / son 5 sn net azalma hızı) ≤ 10 sn (`IptalBitisSn`) ya da baskı ≥ 0,30 olunca "iptal edilirdi".
  Sonra kuyruktan ve bozulmada dolan lot sayılır; aynı gün çıkışta `fark_tl = (çıkış − tavan) × (iptal olsaydı
  alınmayacak lot)`, negatif = iptal zararı önlerdi. Bozulmada kalan emrin tavandan dolması borsa kuralına uygundur
  (kararlar.md §1); kural yalnız korumayı ölçer.
- **Satılabilirlik etiketi (v1.23, K2.4; kural değil):** D+1 satışı tabanda açılış, 10:30'da alış yok / yetersiz, kapanışta
  eşleşme yok ya da bayat son fiyatla yazılan sanal satışlar `GOLGE`/`SATILAMAZ` diye işaretlenir; sanal kâr raporunda
  bunlar "üst sınır" sayılır.
- **Veri akışı donukken giriş (v1.24, K2.5):** XU100/THYAO 60 sn değişmezse giriş yine yapılır, `GOLGE VeriDonuk` ile
  işaretlenir. Karar dondurma ancak donuk uyarılarında yanlış alarm görülmezse (sonraki oturum).
- **Hazırlık freni ve emir anı duvar kontrolü (v1.27, K2.8; yalnız gölge):** hazırlıkta eksik özellik, NaN oranı %50'yi
  aşan 2'den çok özellik ya da 35'ten çok aday varsa "bugün giriş olmazdı"; erken emir anında duvar uyum kuralının
  altına inmiş ya da fiyat tavana %1'den uzaklaşmışsa "gerçek emirde gönderilmezdi" (Faz 2 F8 kanıtı).
- **Yalnız yeni giriş freni (`GirisFreniModu`, v1.28, K2.9):** günlük zarar 6.000 TL'yi aştıysa, toplam maruziyet
  300.000 TL'yi aşacaksa ya da XU100 önceki kapanışa göre −%2,5'ten (`EndeksFrenBinde = 25`) kötüyse "girilmezdi".
  Çıkış yaptırmaz; felaket stopundan (`RiskModu`) bağımsız. Hakem önerisi: Faz 2'ye geçerken açık.
- **Yalnız erken adayda kuyruk girişi (`KuyrukErkenAltModu`, v1.31, Ali 13 Ara):** puan_degme 0,75'in altında ama
  ≥ 0,70 (`KuyrukErkenAltYuzde`) ve puan_yak1 ≥ 0,60 olan hisse erken sinyal oluşmadan kilitlenirse "kuyruğa girerdik"
  (`GOLGE KuyrukErkenAlt`, golge.csv `KUYRUK_ALT`; 18:00'de kilitli mi). Geçmiş (2022-2026, günlük, örnek dışı puan):
  393 olay, tutma %79, tavandan giriş +%1,86 (tam dolum), her yıl pozitif; tutanlarda %50 dolumda +%0,20
  (`robot/analiz/hafta1_RAPOR.md` Ek 3). Mod 1: kuyruk adayı sayılır.
- **Kuyruk girişinde en az kilit süresi / açılış bölgesi (`MinKilitSn`, `KuyrukAcilisSaniye`, v1.29, K2.10):** kilit 60 sn
  sürmeden ya da 10:00:30'dan önce kuyruk girişi "olmazdı". Kilit 60 sn dolmadan bozulursa "girilmezdi" grubu; dolarsa
  "daha arkadan girilirdi" (önde lot farkı = dolum kaybı ölçüsü). `OnayTur` kararıyla birlikte verilmeli. Ayrıca 10 sn'de
  kuyruğun yarısından fazlası iptal edilirse `UYARI toplu iptal` (yalnız kayıt).
