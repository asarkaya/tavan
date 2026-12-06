# Mikro veri hipotezleri (önceden kayıtlı, 3 Aralık 2026)

Bu dosya, kayıt robotunun derinlik ve işlem akışı verisiyle **"tavan kapanışa kadar tutacak mı"** sorusuna
cevap arayan hipotezleri, ölçüm tanımlarını ve test planını **veri birikmeden önce** sabitler.

Neden önceden: Elimizde 2 günlük kayıt var (2 Aralık 16:29'dan itibaren, 3 Aralık tam gün): yalnız
**28 kullanılabilir ilk-kilit olayı** (17 tutan, 11 bozulan). Bu kadar az olayda onlarca ölçüye bakınca bazıları
tesadüfen "anlamlı" çıkar. Bu yüzden 2-3 Aralık yalnız hipotez üretmek için kullanıldı. **Test, 4 Aralık 2026 ve
sonrasının yeni verisiyle yapılır; eşikler sonradan değiştirilmez.**

## Tanımlar

| Ad | Tanım |
|---|---|
| İlk kilit (t0) | Sürekli seansta (10:00-18:00 İstanbul) satış tarafı boş ve en iyi alış tavanda olan ilk derinlik görüntüsü |
| Açılışta kilit | t0 10:01'den önce. Ayrı grup, birincil testlere girmez (bu hisselerde ilk kilitte alış mümkün değil) |
| Sol sansür | Kayıt o hisse için t0'dan en fazla 2 dk önce başlamışsa ve bunun nedeni robotun o gün geç başlamasıysa (hissenin kaydı robotun ilk 2 dakikasında açılmış; 2 Aralık'ın 16:29 başlangıcı gibi). Robot bir hisseyi tavana %5 yaklaşınca kayda aldığı için gün içinde hızla gelip kilitlenen hisse sansürlü sayılmaz*. Testlere girmez |
| Sonuç | Kapanışta tavanda (günlük veriden) |
| q0 | t0'da tavandaki alış lotu; q0_TL = q0 x tavan |
| Günlük hacim | Son 20 işlem gününün ortalama TL hacmi (Yahoo günlük) |
| Satış akışı (5 dk) | [t0, t0+5 dk) içinde tavan fiyatından gerçekleşen satıcı yönlü işlem adedi / q0 |
| Satıcı yoğunlaşması (5 dk) | Aynı pencerede kuyruğa satan en büyük aracı kurumun lot payı |
| Dolum (50 bin TL) | t0'da tavandan verilen 50.000 TL'lik alış emrinin gün sonuna kadar dolan oranı (fiyat-zaman önceliği, öndeki iptaller orantılı) |
| Günlük puan | `tahmin/puanla.py` çıktısı `puan_degme`: P(kapanışta tavanda, gün içinde tavana değerse), günlük veriden |

\* 3 Aralık akşamı, test verisi gelmeden önce netleştirildi (robotun %5 kayıt eşiği ilk yazımda hesaba katılmamıştı).
2-3 Aralık sınıflaması değişmedi: 28 kullanılabilir olay.

Hepsi `tahmin/mikro.py` ile her gün aynı şekilde hesaplanır. Pencereler karar anına kadar bilinen veriyle
sınırlıdır (örneğin satıcı yoğunlaşması yalnız ilk 5 dakikadan), geleceği görme yok.

## Birincil hipotezler (4)

| No | Hipotez | Eşik (sabit) | 2-3 Aralık'ta görülen (test DEĞİL) |
|---|---|---|---|
| H1 | İlk 5 dakikada kuyruğa gelen satış ilk kuyruğu aşarsa tutma oranı belirgin düşer | satış akışı (5 dk) > 1 | >1: 10 olayda %20 tuttu; ≤1: 18 olayda %83 |
| H2 | Kuyruğa satışı tek bir kurum yoğun yapıyorsa tutma düşer | satıcı yoğunlaşması (5 dk) ≥ 0,35 | ≥0,35: 13 olayda %46; altı: 15 olayda %73 |
| H3 | İlk kuyruk, hissenin günlük hacmine göre büyükse tutma yükselir | q0_TL / günlük hacim ≥ 0,10 | ≥0,10: 14 olayda %79; altı: 14 olayda %43 |
| H4 | İlk kilitte verilen emir, tutan tavanlarda başa baş eşiğinden sık dolar | tutanlarda dolum ≥ %46 | tutanlarda %71, bozulanlarda %100 |

Bağımsız ön bilgi (test DEĞİL, 6 Aralık'ta eklendi): kayıt thread'inin Temmuz 2024 tüm piyasa tick + kurum verisinde
(15 gün, `kayit/tix2024/SONUC.md`) değmeden sonraki ilk 5 dakikada kurum yoğunluğu tutmayı ayırmadı (5. dakikada hâlâ
tavanda olan 104 olay). Tanım farklı (derinlik yok, ilk kilit yerine ilk tavan işlemi); H2'nin eşiği ve testi değişmez.

H4'ün eşiği günlük backtest'ten: günlük puanı 0,75 ve üstü olan tavana değmelerde, bozulanlarda emir hep dolarken
tutanların en az %46'sında dolması gerekiyor ki ortalama getiri sıfırın üstünde kalsın
(`sonuc/saglamlik/degdi_likidite.csv`, `basabas_dolum_tutanlarda_%`). Likit hisselerde (≥20M TL/gün) bu eşik %64.

## Kontrol hipotezleri

| No | Hipotez | Not |
|---|---|---|
| H5 | Günlük puanı ≥ 0,72 olan kilitler daha sık tutar | Günlük modelin canlı teyidi. 2 günde %73'e karşı %46 |
| H6 | Kilit saati tek başına tutmayı belirlemez (beklenen: etki YOK) | 2 günde geç kilitler daha çok bozuldu (p=0,006), ama 2 yıllık saatlik veride (9.710 olay) saat etkisi yok. Az veriyle yanlış sonuca varmanın örneği olarak izlenir |
| H7 | İlk kilit 5 dk içinde bozulursa gün sonunda tutma düşük | 2 günde tutanların %24'ü, bozulanların %82'si ilk 5 dk'da bozuldu. Yahoo 5 dk verisi (60 gün, 1.415 olay): 5 dk kesintisiz kilit sonrası %85 tutuyor |

## İkincil hipotez H8 (6 Aralık 2026'da, kayıt verisinde hesaplanmadan önce eklendi)

Kaynak: kayıt thread'inin Temmuz 2024 tick + kurum verisi (`kayit/tix2024/tix_pencere.csv`). 5. dakikada hâlâ tavanda
olan 96 olayda, tavandaki alımların en büyük kurum payı alt üçte birde (< 0,37) olanların ertesi açılışı ortalama
+%0,4 (32 olay), diğerlerinin +%3,3 (64 olay). H1-H7'den ayrıdır; onların eşiklerini ve test planını değiştirmez.

| No | Hipotez | Eşik (sabit) | Temmuz 2024'te görülen (test DEĞİL) |
|---|---|---|---|
| H8 | Tavandaki ilk 5 dakikanın alımları dağınıksa (tek kuruma toplanmamışsa) ertesi açılış daha zayıf | alıcı en büyük pay (5 dk) < 0,37 | < 0,37: +%0,4 (32); ≥ 0,37: +%3,3 (64) |

- **t_tv:** sürekli seansta (10:00-18:00) tavan fiyatından gerçekleşen ilk işlem (işlem akışı).
- **Alıcı en büyük pay (5 dk)** `alici_en_buyuk_pay_tavan5`: [t_tv, t_tv + 5 dk) içinde tavan fiyatından gerçekleşen
  bütün işlemlerde (yön ayrımı yok) en çok alan aracı kurumun lot payı.
- **5. dakikada tavanda** `tavanda_5dk_islem`: t_tv + 5 dk'dan önceki son işlem tavan fiyatından.
- **Sonuç:** ertesi açılış getirisi (`ertesi_acilis_getiri`: tavandan alış, ertesi açılışta satış, %0,15 maliyet).
  Kapanışta tavanda olup olmadığına bakılmaz; karar 5. dakikada verilecek bir karar.
- **Örneklem:** açılışta kilit, sol sansür ve açılışı tavanda olan günler (`acilis_tavanda`) hariç;
  `tavanda_5dk_islem` = 1 ve pencere 18:00'den önce bitiyor (`h8_pencere_seansta` = 1).
- **Test:** en az 100 olay. İki grubun ertesi açılış getirisi için Mann-Whitney (çift yönlü) p < 0,05; ortalama farkı
  Welch testiyle raporlanır. Kabul: yön Temmuz 2024'teki gibi, p < 0,05, yeni verinin ilk ve ikinci yarısında aynı yön.
  Ek: günlük puan (`puan_degme`) kontrol değişkeniyle doğrusal regresyon.
- **Test verisi:** sütunun hesaplandığı bütün kayıt günleri (2 Aralık'tan itibaren). Tanım ve eşik bu satırlar
  yazılırken, kayıt verisinde hiç hesaplanmadan sabitlendi.
- **Tanım farkı:** Temmuz 2024'te derinlik yoktu; kayıt tablosunda yalnız gün içinde en az bir kez kilitlenen hisseler var.
- **Keşif amaçlı ek sütunlar:** aynı ölçü 15 dakika (`alici_en_buyuk_pay_tavan15`, `tavanda_15dk_islem`) ve bütün
  sürekli seans için (`alici_en_buyuk_pay_tavan_gun`; gece tutma kararı için, yalnız izlenir).
- **Veri kalitesi (6 Aralık, H8 sonuçla birlikte hiç incelenmeden eklendi):** `tavan5_islem_sayisi` = 5 dakikalık
  penceredeki tavan işlemi sayısı (tanı amaçlı; az işlemde en büyük pay mekanik olarak yükselir). 4 Aralık'ta
  16:34-17:56 arasında derinlik kaydı ~40 kat seyrekleşti (kayıt thread'inin bulgusu). İşlem akışında belirgin kayıp
  görülmedi: gün başından kayıtta olan hisselerde kaydedilen lot / resmi günlük hacim medyanı 3 Aralık'ta (16 hisse)
  ve 4 Aralık'ta (10 hisse) aynı, 0,89. Birincil test yukarıdaki gibi bütün olaylarla yapılır; ek olarak kayıt
  sorunu bilinen pencerelere düşen olaylar çıkarılarak tekrarlanır (duyarlılık). Kayıt sorunu yalnız robot
  günlüğünden (v6 nabız satırları) ve kayıt yoğunluğundan belirlenir, sonuç değişkenine bakılmaz.

## Keşif amaçlı (yön belirsiz, test edilmez, yalnız izlenir)

Ortalama emir büyüklüğü (`q0_ort_emir_tl`), yaklaşma süresi (`yaklasma_dk`), tavana %1 kala satış duvarı / günlük
hacim (`duvar_yak_gunluk`), kilidi kuran alıcıların yoğunlaşması (`alici_en_buyuk_pay_once5`), kuyruğun 1/5/15 dk
sonraki büyüklüğü (`q1_q0`, `q5_q0`, `q15_q0`).

## Test planı

- **Örneklem:** birincil testler için en az **150 yeni ilk-kilit olayı** (günde ~12-15 olay ile 2-3 hafta).
  Hesap: %85'e karşı %55 tutma farkını, küçük grup %30 paydayken, %1 anlamlılık ve %80 güçle görmek için
  grup başına ~50 olay gerekir.
- **Yöntem:** her hipotez için iki grubun tutma oranı farkı + Fisher kesin testi; ayrıca günlük puanı kontrol
  değişkeni olarak içeren lojistik regresyon (sinyal günlük puanın üstüne bilgi katıyor mu).
- **Anlamlılık:** 4 birincil hipotez için p < 0,0125 (Bonferroni düzeltmesi).
- **Kabul:** (1) yön 2-3 Aralık'takiyle aynı, (2) p < 0,0125, (3) yeni verinin ilk ve ikinci yarısında ayrı ayrı aynı yön.
- **Sonra:** kabul edilen sinyal, kural çalışmasının simülatöründe (`kayit/strateji.py`) giriş veya çıkış kuralı
  olarak denenir (örneğin "ilk 5 dakikada satış akışı ilk kuyruğu geçerse çık" ya da "q0/günlük hacim < 0,10 ise girme").
- **Ölçüm:** her akşam `python tahmin/mikro.py <gün klasörü> --gunluk data/gunluk.parquet --puan <puanla.py çıktısı>
  --cikti /mnt/project-files/tahmin/mikro_olaylar.csv`; sansür ve açılış bayrakları (`sol_sansur`, `acilista_kilit`)
  ve günlük puan (`puan_degme`) tabloya kodla yazılır, elle ek adım yok.
