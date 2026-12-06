# Deney günlüğü

Her test çalıştırması bir satır: tarih (UTC), deney, dönem, ne yapıldı, sonuç. Kapalı test bakışları **KAPALI** etiketlidir.

| Tarih | Deney | Dönem | İşlem | Sonuç |
|---|---|---|---|---|
| 2026-12-06 | — | — | DENEYLER.md önceden kayıt yazıldı | — |
| 2026-12-06 | K keşif | — | Sonuçlara bakmadan önce aday konu listesine "Olağan Dışı Fiyat ve Miktar Hareketleri" eklendi (ilk 40'a girmiyordu, tavan serileriyle doğrudan ilgili). Değişiklik keşif aşamasında, doğrulama/kapalı test kuralları aynı. | — |
| 2026-12-06 | K1 | 2021-02 → 2026-06 (24.844 olay) | Önceden kayıtlı test: 7 günde BISTECH duyurusu → tutma | **Doğrulandı.** %73,9'a karşı %66,4, fark +7,6 puan (GA 5,7 / 9,5), n=2.267, Holm p=0,0015; 6 yılın 6'sında aynı yön (+4,9 ile +8,6). İşlem getirisi +0,75'e karşı +0,20 (fark +0,54 puan, GA 0,29 / 0,79). Puan kontrollü lojistikte etki küçülüyor: katsayı 0,11 (p=0,049, çift yönlü) → etkinin çoğunu günlük puan zaten taşıyor. |
| 2026-12-06 | K2 | 2024-12-09 → 2026-06-30 (6.838 olay, 74 belirsiz çıkarıldı) | Önceden kayıtlı test: değmeden önce aynı gün devre kesici → tutma düşük | **Doğrulanmadı.** %70,5'e karşı %66,6 (ters yön, +3,9 puan, GA −2,3 / +9,9), n=220, Holm p=0,89. İşlem getirisi −0,25'e karşı +0,25 (beklenen yönde ama GA sıfırı içeriyor). |
| 2026-12-06 | K3 | 2021-02 → 2026-06 | Önceden kayıtlı test: 7 günde sermaye artırımı bildirimi → tutma düşük | **Doğrulanmadı.** %66,6'ya karşı %67,1 (−0,5 puan, GA −3,4 / +2,2), n=1.149, Holm p=0,70. İkincil: işlem getirisi −0,02'ye karşı +0,26 (−0,29 puan, GA −0,59 / −0,01; ikincil, düzeltmesiz). |
| 2026-12-06 | K keşif | Geliştirme 2021-02 → 2023-12 (12.500 olay) | 88 özellik tarandı, BH q<0,10: 11, ilk 10 aday | Adaylar: geri alım bildirimi (30g, 7g) ↓, herhangi KAP (30g ≥1, ≥3) ↓, BISTECH 30g ↑, Olağan Dışı Fiyat ve Miktar Hareketleri (30g, 7g) ↑, devre kesici 30g ↓, borçlanma aracı ödemesi 30g ↓ |
| 2026-12-06 | K keşif | Doğrulama 2024 (4.897 olay) | 10 aday, tek yönlü p<0,05 | 8 geçti; geri alım 7g (p=0,12) ve Yeni İş İlişkisi 7g (fark yok) elendi |
| 2026-12-06 | K keşif | **KAPALI** 2025-01 → 2026-06 (7.447 olay), tek bakış | 8 aday, Holm | **3 geçti:** BISTECH 30g +6,5 puan (GA 4,1 / 9,0); Olağan Dışı Fiyat ve Miktar Hareketleri 30g +10,0 (GA 6,6 / 13,4) ve 7g +12,1 (GA 6,5 / 17,7); hepsi Holm p=0,004. **Elendi:** geri alım, herhangi KAP (≥1, ≥3), devre kesici 30g, borçlanma aracı (kapalı testte fark yok). |
| 2026-12-06 | K puan katkısı | Walk-forward 2022-2026; temiz dönem 2025-01 → 2026-06 (7.447 olay) | Temel puan + 4 haber bayrağı (BISTECH 7g/30g, Olağan Dışı 7g/30g) | **Katkı yok.** AUC 0,6022 → 0,6025 (fark +0,0003, GA −0,0031 / +0,0036); seçim döneminde −0,0012, görülmüş dönemde −0,0006. Özelliklerin önem payı < %1. Haber etkisi gerçek ama günlük puanın mevcut özellikleri (son tavan serisi vb.) aynı bilgiyi taşıyor. |
