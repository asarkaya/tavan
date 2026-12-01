# TavanKayit: derinlik kayıt algosu

Matriks IQ içinde çalışan, **emir göndermeyen** bir kayıt algosu. Seans boyunca:

- Tavana yaklaşan hisselerin (varsayılan: günlük yükselişi %5 ve üzeri) **25 kademe derinliğini**
  saniyede bir okur, değiştikçe `derinlik.csv`'ye yazar (fiyat, lot, emir sayısı).
- Takip listesindeki tüm hisselerin **her işlemini** (`OnDataUpdate`) `islem.csv`'ye yazar.
- İlk çalışmada Matriks'in algo API'sini `diag.txt`'ye döker (metot adları, alanlar). Matriks
  dokümanlarındaki isimler tutarsız olduğu için derinlik ve piyasa verisi çağrıları reflection ile
  yapılıyor; `diag.txt` sayesinde gerçek isimleri görüp kodu kesinleştireceğiz.

Dosyalar: `C:\TavanData\<tarih>\derinlik.csv`, `islem.csv`, `diag.txt`.

## Kurulum (bir kez)

1. Matriks IQ'da **IQ Algo** menüsünden yeni bir strateji oluşturun, adını tam olarak
   `TavanKayit` verin (büyük/küçük harf önemli).
2. Editörde sihirbazın oluşturduğu kodun en üstündeki `using ...;` satırlarını **bırakın**,
   geri kalan her şeyi silin.
3. `TavanKayit.cs` dosyasındaki `using System...` satırlarından sonrasını (namespace ile
   başlayan kısmı) yapıştırın. Sihirbazın `using` satırları ile bu dosyadakiler çakışırsa
   tekrar edenleri silin.
4. **Derle**. Hata çıkarsa hata metnini kopyalayıp bana gönderin.
5. Stratejiyi **Matriks Deneme Ortamı** hesabıyla başlatın (emir göndermediği için hesap
   önemli değil).

## Parametreler

| Parametre | Varsayılan | Açıklama |
|---|---|---|
| Semboller | boş | Boşsa koddaki ~629 BIST hissesi. Virgülle liste verilebilir. |
| DerinlikEsikYuzde | 5 | Bu yüzde ve üstü yükselen hisse derinlik kaydına alınır. |
| KademeSayisi | 25 | Her taraf için kaydedilen kademe. |
| KlasorYolu | `C:\TavanData` | Kayıt klasörü. |

Günlük değişim alanı okunamazsa algo tüm listeye derinlik aboneliği açar (`diag.txt`'de yazar).

## Gün sonu özeti

```
python kayit/ozet.py C:\TavanData\2026-12-02
```

Her hisse için ilk kilit saati, kilitli kalma süresi, kaç kez bozulduğu, kapanışta kilitli olup
olmadığı ve tavandaki lot/emir sayısı yazılır; sonuç `tavan_ozet.csv` olarak kaydedilir.

## Bilinen belirsizlikler (diag.txt ile netleşecek)

- `GetMarketDepth` / `GetMaketDepth` adı, `BidRows` / `BidRow` özellik adı.
- `GetMarketData` alan adları (günlük değişim yüzdesi, tavan fiyatı).
- `OnDataUpdate` her işlemde mi yoksa bar güncellemesinde mi tetikleniyor.
- Saniyenin altında zamanlayıcı (`SetTimerIntervalMS`) var mı.
