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
| Sol sansür | Kayıt o hisse için t0'dan en fazla 2 dk önce başlamışsa (2 Aralık'ın 16:29 başlangıcı gibi). Testlere girmez |
| Sonuç | Kapanışta tavanda (günlük veriden) |
| q0 | t0'da tavandaki alış lotu; q0_TL = q0 x tavan |
| Günlük hacim | Son 20 işlem gününün ortalama TL hacmi (Yahoo günlük) |
| Satış akışı (5 dk) | [t0, t0+5 dk) içinde tavan fiyatından gerçekleşen satıcı yönlü işlem adedi / q0 |
| Satıcı yoğunlaşması (5 dk) | Aynı pencerede kuyruğa satan en büyük aracı kurumun lot payı |
| Dolum (50 bin TL) | t0'da tavandan verilen 50.000 TL'lik alış emrinin gün sonuna kadar dolan oranı (fiyat-zaman önceliği, öndeki iptaller orantılı) |
| Günlük puan | `tahmin/puanla.py` çıktısı `puan_degme`: P(kapanışta tavanda, gün içinde tavana değerse), günlük veriden |

Hepsi `tahmin/mikro.py` ile her gün aynı şekilde hesaplanır. Pencereler karar anına kadar bilinen veriyle
sınırlıdır (örneğin satıcı yoğunlaşması yalnız ilk 5 dakikadan), geleceği görme yok.

## Birincil hipotezler (4)

| No | Hipotez | Eşik (sabit) | 2-3 Aralık'ta görülen (test DEĞİL) |
|---|---|---|---|
| H1 | İlk 5 dakikada kuyruğa gelen satış ilk kuyruğu aşarsa tutma oranı belirgin düşer | satış akışı (5 dk) > 1 | >1: 10 olayda %20 tuttu; ≤1: 18 olayda %83 |
| H2 | Kuyruğa satışı tek bir kurum yoğun yapıyorsa tutma düşer | satıcı yoğunlaşması (5 dk) ≥ 0,35 | ≥0,35: 13 olayda %46; altı: 15 olayda %73 |
| H3 | İlk kuyruk, hissenin günlük hacmine göre büyükse tutma yükselir | q0_TL / günlük hacim ≥ 0,10 | ≥0,10: 14 olayda %79; altı: 14 olayda %43 |
| H4 | İlk kilitte verilen emir, tutan tavanlarda başa baş eşiğinden sık dolar | tutanlarda dolum ≥ %46 | tutanlarda %71, bozulanlarda %100 |

H4'ün eşiği günlük backtest'ten: günlük puanı 0,75 ve üstü olan tavana değmelerde, bozulanlarda emir hep dolarken
tutanların en az %46'sında dolması gerekiyor ki ortalama getiri sıfırın üstünde kalsın
(`sonuc/saglamlik/degdi_likidite.csv`, `basabas_dolum_tutanlarda_%`). Likit hisselerde (≥20M TL/gün) bu eşik %64.

## Kontrol hipotezleri

| No | Hipotez | Not |
|---|---|---|
| H5 | Günlük puanı ≥ 0,72 olan kilitler daha sık tutar | Günlük modelin canlı teyidi. 2 günde %73'e karşı %46 |
| H6 | Kilit saati tek başına tutmayı belirlemez (beklenen: etki YOK) | 2 günde geç kilitler daha çok bozuldu (p=0,006), ama 2 yıllık saatlik veride (9.710 olay) saat etkisi yok. Az veriyle yanlış sonuca varmanın örneği olarak izlenir |
| H7 | İlk kilit 5 dk içinde bozulursa gün sonunda tutma düşük | 2 günde tutanların %24'ü, bozulanların %82'si ilk 5 dk'da bozuldu. Yahoo 5 dk verisi (60 gün, 1.415 olay): 5 dk kesintisiz kilit sonrası %85 tutuyor |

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
- **Ölçüm:** her akşam `python tahmin/mikro.py C:\TavanData\<tarih> --gunluk ... --puan ... --cikti mikro_olaylar.csv`;
  biriken tablo `/mnt/project-files/tahmin/mikro_olaylar.csv`.
