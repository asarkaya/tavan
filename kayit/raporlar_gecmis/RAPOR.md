# Geçmiş 1 dakikalık veriden tavan analizi (Temmuz – 4 Aralık 2026)

Veri: Matriks'ten indirilen 629 hissenin 1 dk mumları. 1 Temmuz 2026'dan itibaren bütün hisselerin verisi tam olduğu için analiz bu tarihten başlıyor: 5 ay, 3.165 tavana değme olayı.
Tavan = önceki kapanış × 1,10, fiyat adımına aşağı yuvarlanır. Getirilerden gidiş-dönüş %0,1 komisyon düşüldü.

> **Düzeltme (5 Ara):** İlk sürüm, kapanış seansında hiç işlem görmeyen hisse günlerini atıyordu. Bunlar çoğunlukla kapanışa kadar kilitli kalan, yani tutan tavanlar. Tahmin thread'i fark etti.
> Artık bir gün, piyasada herhangi bir hissede 18:00 sonrası mum varsa tam sayılıyor. Tablolar düzeltilmiş veriyle yeniden hesaplandı.

## 1. Ana tablo: kilit ne kadar sürerse tavan o kadar tutuyor

| Kilit en az (dk) | Olay | Kapanışta tavan | Ertesi açılış (tavana göre) | Ertesi kapanış |
|---|---|---|---|---|
| 0 (sadece değdi) | 3.089 | %67 | +%0,3 | −%0,6 |
| 5 | 1.309 | %83 | +%2,4 | +%1,1 |
| 15 | 1.078 | %89 | +%3,2 | +%1,7 |
| 30 | 970 | %91 | +%3,6 | +%2,1 |
| 60 | 836 | %92 | +%4,1 | +%2,6 |

Tavanda kapananlar ertesi gün ortalama +%3,6 açıyor, bozulanlar −%6,1. Değmelerin yarısından fazlası ilk 5 dakikada bozuluyor.
Ama kilit uzadıkça kuyruk da uzuyor. Kâr, emrin dolmasının en zor olduğu yerde.

## 2. Basit giriş kuralları (dolum varsayımıyla)

Giriş anları: tavana %2 ya da %1 kala alım (bu emirler dolar), ya da tavanda kuyruğa girme (dolum varsayımı gerekir).

| Giriş | Filtre | İşlem | Tutma | Getiri (tut) | Getiri (bozulma+zaman çıkışı) | Kârlı ay |
|---|---|---|---|---|---|---|
| Tavanda kuyruk | hepsi | 2.790 | %64 | −%0,08 | −%0,05 | 1/6 |
| Tavanda kuyruk | **gün içi açılış > %2** | 827 | %72 | **+%1,09** | +%0,98 | **6/6** |
| Tavanda kuyruk | açılış > %2 ve dün tavan | 497 | %76 | +%1,33 | +%1,10 | 6/6 |
| Tavanda kuyruk | açılış ≤ 0 ve dün tavan değil | 1.025 | %58 | −%0,90 | −%0,77 | 0/6 |
| %1 kala | hepsi | 3.664 | %47 | −%0,48 | −%0,47 | 1/6 |
| %1 kala | açılış > %2 ve dün tavan | 581 | %64 | +%0,72 | +%0,59 | 2/6 |
| %2 kala | açılış > %2 ve dün tavan | 689 | %54 | +%0,25 | +%0,30 | 2/6 |

Çıkış kuralları:
- **Tut:** tavanda kapanırsa ertesi açılışta, kapanmazsa gün kapanışında sat.
- **Bozulma+zaman:** 10 dakika içinde tavana değmezse sat; değdikten sonra fiyat tavanın %2 altına inerse sat.

Bulgular:
- **"Gün içi açılış > %2" filtresi en sağlam olanı.** Tahmin thread'i aynı filtreyi 2022–2026 günlük verisinde ayrıca test etti: işlem başı +%0,80, 20 çeyreğin 18'i kârlı. Temmuz öncesi bu çalışma için örnek dışı.
- **"Dün tavan" filtresi karışık.** Burada açılış filtresinin üstüne biraz katkı yapıyor, ama 5 yıllık veride "veya dün tavan" eklemek getiriyi düşürüyor.
- **Günlük tutma puanı ile birleşim daha iyi (tahmin thread'i, 5 yıl).** Puan ≥ 0,75 ve açılış > %2 koşuluyla yılda ~490 işlem çıkıyor, işlem başı +%1,96, 20 çeyreğin 20'si kârlı. Başa baş dolum oranı %39. Puanlar her akşam `/mnt/project-files/tahmin/puanlar/<tarih>.csv` dosyasına yazılıyor.
- **Ani sıçrama kötü.** Aynı dakika içinde tavanın %3 altından tavana fırlayanların yalnızca %45'i tutuyor (ortalama −%2,2).
- **Girişe kadarki hacim zayıf bir işaret.** Gün sonu hacmi girişte bilinmediği için kullanılmadı.
- **Sıkı bozulma stopu kazancı eritiyor.** Tavan kısa süre açılıp yeniden kilitlendiğinde stop tutan hisseleri de sattırıyor. %0,5'lik stop tutanlarda kazancı %3,0'dan %1,0'a düşürüyor; %2'lik stop daha iyi.

## 3. Asıl engel: dolum

Bütün kârlı senaryolar "tavandaki emrim doldu" varsayımına dayanıyor. Aşağıdaki tablo tutan tavanlardaki dolum oranına göre getiriyi gösteriyor (bozulanlarda emir hep dolar):

| Dolum (tutanlarda) | Hepsi | Açılış > %2 |
|---|---|---|
| %100 | −%0,08 | +%1,09 |
| %50 | −%1,53 | −%0,61 |
| %25 | −%2,92 | −%2,46 |

Açılış filtresiyle başa baş için emrin tutan tavanların en az %64'ünde dolması gerekiyor. Günlük puan da eklenince bu eşik %39'a iniyor.
Gerçek dolum oranını yalnızca canlı derinlik kaydı ve küçük gerçek emirler ölçebilir.

## 4. Robot için sonuç

1. **Aday filtresi:** gün içi açılış > %2 ve günlük tutma puanı ≥ 0,75. Tek dakikada sıçrayanları ele.
2. **Giriş:** kilit oluştuğunda kuyruğa gir.
3. **Çıkış:** satış baskısı kuralı ve %2'lik bozulma stopu.
4. **Ölçülecek tek şey dolum.** Canlı derinlikten kuyruk sırası ve erime hesaplanacak, tavan başına dolum olasılığı tahmin edilecek.

## Dosyalar
- `gecmis_olaylar.csv`: 2017'den bugüne her tavana değme olayı (7.645 satır; analiz Temmuz ve sonrası).
- `girisler_ozellik.csv`: Temmuz ve sonrası için her giriş senaryosu ve kural getirileri.
- Kod: `kayit/gecmis_olaylar.py`, `kayit/gecmis_kural.py`, `kayit/gecmis_kosul.py` (PR #1).
