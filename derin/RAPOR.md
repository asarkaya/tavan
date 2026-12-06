# Derin araştırma: sonuçlar (6 Aralık 2026)

Plan ve eşikler önceden yazıldı (`DENEYLER.md`), her test `GUNLUK.md`'de. Kapalı test dönemlerine birer kez bakıldı.

## Özet

| Deney | Soru | Sonuç |
|---|---|---|
| K | KAP/haber tavanın tutmasını öngörür mü? (24.844 değme, 2021-2026) | Borsa gözetimi işaretleri (BISTECH duyurusu, "olağan dışı fiyat ve miktar hareketleri") tutmayı +6,5 ile +12 puan artırıyor, kapalı testi geçti. **Ama günlük puana katkı yok** (AUC 0,602 → 0,603): puan aynı bilgiyi son tavan serisinden alıyor. Devre kesici ve sermaye artırımı ipuçları eski yıllarda tutmadı. |
| E1 | Kilitli dakikalardaki satış akışı bozulmayı önceden haber verir mi? (1 dk, 1.419 kilit) | **Hayır, yeterince değil.** Doğrulama AUC 0,59 (eşik 0,65). Uyarıda satmak tutmaya göre kazandırmıyor. "İlk bozulmada sat" gerçekçi fiyatla başa baş. Kuyruk büyüklüğü görülmeden bu soru çözülmüyor; derinlikli test H1/H3'te. Kasım-Aralık kapalı dönemi saklandı. |
| D2 | Geceye taşınan pozisyon ertesi gün ne zaman satılmalı? | **İki kural kapalı testi geçti** (aşağıda). |

## D2: ertesi gün çıkış kuralları (robot için uygulanabilir)

1. **D+1 tavanda açarsa açılışta satma.** Gün sonuna kadar tut; tavanda kapanırsa D+2 açılışında, kapanmazsa D+1
   kapanışında sat. Geceye kalan pozisyonların %5,7'sinde olur. Açılışta satmaya göre ortalama **+3,6 puan**
   (kapalı test 2025-2026, 362 olay, GA 2,7 / 4,5); 2021-2024'te de her yıl +2,5 ile +3,9. D+1'i tavanda açanların
   %77-81'i tavanda kapanıyor.
2. **D+1 tavanda açmazsa açılış seansında değil, sürekli seansın ilk dakikalarında sat.** Açılış seansı fiyatı
   ortalamada düşük kalıyor, 10:00-10:30 arasında toparlanıyor: 10:30'da satmak **+0,4 puan** (kapalı test 2026,
   3.451 olay, GA 0,17 / 0,66; geliştirme +0,43, doğrulama +0,69). Matriks 1 dk ile teyit: açılış +2,42, 10:04 +2,89,
   10:29 +2,81, 10:59 +2,45, kapanış +1,77. Etki likit hisselerde daha büyük. Muhtemel neden: dünkü tavan alıcılarının
   hepsi açılış seansında satıyor, geçici satış baskısı.

Birlikte, tutan işlem başına yaklaşık +0,6 puan; mevcut puan ≥ 0,75 stratejisinin işlem başı +%1,35'ine göre büyük bir
artış. Uyarılar: satış piyasa emriyle varsayıldı (maliyet %0,15), büyük emirlerde az likit hisselerde kayma olur;
herkes aynı şeyi yaparsa etki azalabilir.

## Dosyalar

`kap_*.py` (K), `kilit_*.py` (E1), `cikis_d2*.py` (D2), `istat.py`. Sonuç tabloları `/mnt/project-files/derin/{kap,kilit,cikis}/`.
