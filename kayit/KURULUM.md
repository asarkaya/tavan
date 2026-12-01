# TavanKayit: derinlik kayıt algosu

Matriks IQ içinde çalışan, **emir göndermeyen** bir kayıt algosu. Seans boyunca:

- Takip listesindeki tüm hisselerin piyasa verisini izler; son fiyatı tavanın
  `TavanaUzaklikYuzde` kadar altına gelen hisseyi "aktif" yapar.
- Aktif hisselerin **25 kademe derinliğini** 500 ms'de bir okur, değiştikçe `derinlik.csv`'ye
  yazar (fiyat, lot, emir sayısı).
- Aktif hisselerde toplam adet değiştikçe `islem.csv`'ye satır yazar (son fiyat, adet, alan/satan,
  tavan, alış/satış emir sayısı); tek tek işlemleri (tick) `islem_akisi.jsonl`'a yazar.
- Başlangıç, aktifleşme ve hataları `olaylar.txt`'ye yazar.

İkinci sürüm reflection kullanmaz; Matriks'in gerçek API adlarıyla (`GetMarketDepth`,
`BidRows/AskRows`, `GetMarketData().LimitUp`) çalışır.

Dosyalar: `C:\TavanData\<tarih>\derinlik.csv`, `islem.csv`, `islem_akisi.jsonl`, `olaylar.txt`.

## Kurulum (bir kez)

1. Matriks IQ'da **IQ Algo** menüsünden yeni bir strateji oluşturun, adını tam olarak
   `TavanKayit` verin.
2. Editörde her şeyi seçip (Ctrl+A) `TavanKayit.cs` dosyasının **tamamını** yapıştırın.
3. **Kodu Derle**. Hata çıkarsa ekran görüntüsünü gönderin.
4. Çalıştırırken **Symbol** alanında yalnızca tek hisse (ör. THYAO) seçin. Birden fazla sembol
   veya BIST100 seçilirse Matriks her sembol için ayrı strateji kopyası açar.
   "Çalıştırılacak strateji sayısı" 1 olmalı.
5. Hesap olarak **Matriks Deneme Ortamı** seçin (emir göndermediği için hesap önemli değil).

## Parametreler

| Parametre | Varsayılan | Açıklama |
|---|---|---|
| Semboller | boş | Boşsa koddaki ~629 BIST hissesi. Virgülle liste verilebilir. |
| TavanaUzaklikYuzde | 5 | Son fiyat tavanın bu yüzde altına gelince derinlik kaydı başlar. |
| KademeSayisi | 25 | Her taraf için kaydedilen kademe. |
| KlasorYolu | `C:\TavanData` | Kayıt klasörü. |
| Symbol | THYAO | Matriks'in zorunlu tuttuğu tek sembol; kayıt listesini etkilemez. |

## Gün sonu özeti

```
python kayit/ozet.py C:\TavanData\2026-12-02
```

Her hisse için ilk kilit saati, kilitli kalma süresi, kaç kez bozulduğu, kapanışta kilitli olup
olmadığı ve tavandaki lot/emir sayısı yazılır; sonuç `tavan_ozet.csv` olarak kaydedilir.

## Seans içinde teyit edilecekler

- Derinlik satırlarının seans içinde dolu gelmesi ve emir sayısının (OrderCount) doğruluğu.
- `OnTickDataReceived` ile gelen tick verisinin içeriği (alıcı/satıcı kurum var mı).
