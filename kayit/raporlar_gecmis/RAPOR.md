# Geçmiş 1 dakikalık veriden tavan analizi (Temmuz – 4 Aralık 2026)

Veri: Matriks'ten indirilen 629 hissenin 1 dk mumları. Tüm hisselerin verisi 1 Temmuz 2026'dan itibaren tam olduğu için analiz bu tarihten başlıyor (5 ay, 3.040 tavana değme olayı). Daha eski yıllar yalnızca az işlem gören hisselerde var, karışmasın diye dışarıda.
Tavan = önceki kapanış × 1,10, fiyat adımına aşağı yuvarlanır. Getirilerden gidiş-dönüş %0,1 komisyon düşüldü.

## 1. Ana tablo: kilit ne kadar sürerse tavan o kadar tutuyor

| Kilit en az (dk) | Olay | Kapanışta tavan | Ertesi açılış (tavana göre) | Ertesi kapanış |
|---|---|---|---|---|
| 0 (sadece değdi) | 2.964 | %65 | +%0,1 | −%0,8 |
| 5 | 1.231 | %82 | +%2,2 | +%0,9 |
| 15 | 1.006 | %88 | +%3,0 | +%1,5 |
| 30 | 902 | %90 | +%3,4 | +%1,9 |
| 60 | 776 | %91 | +%3,9 | +%2,5 |

Tavanda kapananlar ertesi gün ortalama +%3,4 açıyor, bozulanlar −%6,1. Değmelerin yarısından fazlası ilk 5 dakikada bozuluyor.
Ama kilit uzadıkça kuyruk da uzuyor: kâr, tam da emrin dolmasının zorlaştığı yerde.

## 2. Basit giriş kuralları (dolum varsayımıyla)

Giriş anları: tavana %3, %2 ya da %1 kala alım (dolar), ya da tavanda kuyruğa girme (dolum varsayımı gerekir).

| Giriş | Filtre | İşlem | Tutma | Getiri (tut) | Getiri (bozulma+zaman çıkışı) | Kârlı ay |
|---|---|---|---|---|---|---|
| Tavanda kuyruk | hepsi | 2.706 | %63 | −%0,22 | −%0,13 | 1/6 |
| Tavanda kuyruk | açılış > %2 | 782 | %70 | +%0,83 | +%0,86 | 5/6 |
| Tavanda kuyruk | açılış > %2 ve dün tavan | 433 | %74 | +%1,06 | +%0,97 | 5/6 |
| Tavanda kuyruk | açılış ≤ 0 ve dün tavan değil | 1.009 | %57 | −%0,96 | −%0,81 | 0/6 |
| %1 kala | hepsi | 3.581 | %45 | −%0,62 | −%0,53 | 1/6 |
| %1 kala | açılış > %2 ve dün tavan | 513 | %62 | +%0,33 | +%0,53 | 2/6 |
| %2 kala | açılış > %2 ve dün tavan | 616 | %52 | −%0,15 | +%0,21 | 2/6 |

"Tut": tavanda kapanırsa ertesi açılışta, kapanmazsa gün kapanışında sat. "Bozulma+zaman": 10 dk içinde tavana değmezse sat, değdikten sonra tavanın %2 altına inerse sat.

Kural başına bulgular:
- **Seçim işe yarıyor.** Gün içi yukarı açılış (> %2) ve bir önceki gün tavanda kapanmış olmak tutma oranını yükseltiyor. Aşağı açılıp öğleden sonra tavana koşanlar en kötü grup.
- **Ani sıçrama kötü.** Aynı dakika içinde tavanın %3 altından tavana fırlayanların yalnızca %43'ü tutuyor (ortalama −%2,3). 2 dakikadan uzun sürede yaklaşanlar daha iyi.
- **Gün içi hacim tek başına zayıf.** Gün sonu hacmine bakınca güçlü bir ilişki çıkıyor, ama o veri girişte bilinmediği için yanıltıcı. Girişe kadarki hacimle ilişki zayıf.
- **Bozulma stopu** tutan hisseleri de satıyor (tavan kısa süre açılıp yeniden kilitleniyor). %0,5'lik stop tutanlarda kazancı %2,9'dan %0,9'a düşürüyor. %2'lik stop daha iyi.

## 3. Asıl engel: dolum

Hepsi "tavandaki emrim doldu" varsayımına dayanıyor. Tutan tavanların yalnızca yarısında emir dolarsa (bozulanlar hep dolar):

| Dolum (tutanlarda) | Hepsi | Filtreli (açılış > %2 veya dün tavan) |
|---|---|---|
| %100 | −%0,22 | +%0,57 |
| %50 | −%1,66 | −%1,13 |
| %25 | −%3,03 | −%2,90 |

Fiyat geçmişi kuyruğu göstermiyor. 2 Aralık'ta tutan hiçbir hissede dolmadık, 4 Aralık'ta tutanlarda da doldu (kuyruk eridi).
Gerçek dolum oranını yalnızca canlı derinlik kaydı ve küçük gerçek emirler ölçebilir.

## 4. Robot için sonuç

1. **Aday filtresi:** gün içi açılış > %2 veya dün tavan. Aşağı açılıp geç saatte koşan ve tek dakikada sıçrayanları ele.
2. **Giriş:** kilit oluştuğunda kuyruğa gir (en iyi beklenen getiri burada). Tavana %1–2 kala alım dolar ama kazancı sıfıra yakın.
3. **Çıkış:** kuyruk/satış baskısı kuralı (strateji katmanındaki "baskı") + %2'lik bozulma stopu. %0,5'lik stop çok sık tetikleniyor.
4. **Ölçülmesi gereken tek şey dolum.** Canlı kayıttaki derinlikten "kuyrukta kaçıncı sıradaydık, ne kadarı eridi" hesaplanacak. Bu ay biriken günlerle tavan başına dolum olasılığı tahmin edilecek.

## Dosyalar
- `gecmis_olaylar.csv`: 2017'den bugüne her tavana değme olayı (6.705 satır; analiz Temmuz+).
- `girisler_ozellik.csv`: Temmuz+ her giriş senaryosu ve kural getirileri.
- Kod: `kayit/gecmis_olaylar.py`, `kayit/gecmis_kural.py`, `kayit/gecmis_kosul.py` (PR #1).
