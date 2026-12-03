# TavanKayit: derinlik kayıt algosu

Matriks IQ içinde çalışan, **emir göndermeyen** bir kayıt algosu. Seans boyunca:

- Takip listesindeki tüm hisselerin piyasa verisini izler; son fiyatı tavanın
  `TavanaUzaklikYuzde` kadar altına gelen hisseyi "aktif" yapar.
- Aktif hisselerin **25 kademe derinliğini** 500 ms'de bir okur, değiştikçe `derinlik.csv`'ye
  yazar (fiyat, lot, emir sayısı).
- Aktif hisselerde toplam adet değiştikçe `islem.csv`'ye satır yazar (son fiyat, adet, alan/satan,
  tavan, alış/satış emir sayısı); tek tek işlemleri (tick) `islem_akisi.jsonl`'a yazar.
- Başlangıç, aktifleşme ve hataları `olaylar.txt`'ye yazar.

Derinlik dosyası yarım saatlik dilimlere bölünür (`derinlik_HHMM.csv`). Reflection kullanılmaz; Matriks'in gerçek API adlarıyla (`GetMarketDepth`,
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
| Semboller | TUMU | TUMU ya da boşsa koddaki ~629 BIST hissesi. Virgülle liste verilebilir. |
| TavanaUzaklikYuzde | 5 | Son fiyat tavanın bu yüzde altına gelince derinlik kaydı başlar. |
| KademeSayisi | 25 | Her taraf için kaydedilen kademe. |
| KlasorYolu | `C:\TavanData` | Kayıt klasörü. |
| Symbol | THYAO | Matriks'in zorunlu tuttuğu tek sembol; kayıt listesini etkilemez. |

## Gün sonu raporu

```
python kayit/rapor.py C:\TavanData\2026-12-02
```

Sürekli seansta (10:00-18:00, İstanbul saati) satış tarafı boş ve alış tavandaysa hisse "kilitli"
sayılır. Çıktılar aynı klasöre yazılır: `tavan_ozet.csv` (hisse başına ilk kilit, kilit sayısı,
bozulma, kilitli dakika, kapanışta kilitli mi, tavandaki lot/emir), `kilit_donemleri.csv` (her kilit
dönemi, bozulmadan önceki 5 dakikada tavandaki lotun erimesi dahil) ve `rapor.md`.
Kayıt zamanları PC saatiyle yazılır; araçlar `--pc-tz` (varsayılan Europe/Berlin) ile İstanbul
saatine çevirir.

## Tavan kuyruğu simülatörü

```
python kayit/simulator.py C:\TavanData\2026-12-02 --ertesi C:\TavanData\2026-12-03 \
    --tutar 50000 --min-kilit-sn 60 --min-tavan-tl 5000000 --iptal-modeli orantili
```

Kilit anında tavandan alış emri girseydik: önümüzde kaç lot olurdu, emir dolar mıydı, ne zaman
dolardı, ertesi gün açılışta satınca getiri ne olurdu. Model fiyat-zaman önceliğine dayanır:
tavandan gerçekleşen işlemler önce önümüzdeki lotu tüketir; tavandaki lotun işlemden fazla düşmesi
iptal sayılır (`orantili` ya da kötümser `arkadan`). `--bozulunca-iptal` kilit bozulunca kalan
emri iptal eder. Sonuç `simulasyon.csv`'ye yazılır. Kendi denemeleri için
`python kayit/sahte_veri.py <klasör>` sahte iki günlük kayıt üretir.

## Seans içinde teyit edilecekler

- Derinlik satırlarının seans içinde dolu gelmesi ve emir sayısının (OrderCount) doğruluğu.
- `OnTickDataReceived` ile gelen tick verisinin içeriği (alıcı/satıcı kurum var mı).
