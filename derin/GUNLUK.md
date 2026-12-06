# Deney günlüğü

Her test çalıştırması bir satır: tarih (UTC), deney, dönem, ne yapıldı, sonuç. Kapalı test bakışları **KAPALI** etiketlidir.

| Tarih | Deney | Dönem | İşlem | Sonuç |
|---|---|---|---|---|
| 2026-12-06 | — | — | DENEYLER.md önceden kayıt yazıldı | — |
| 2026-12-06 | K keşif | — | Sonuçlara bakmadan önce aday konu listesine "Olağan Dışı Fiyat ve Miktar Hareketleri" eklendi (ilk 40'a girmiyordu, tavan serileriyle doğrudan ilgili). Değişiklik keşif aşamasında, doğrulama/kapalı test kuralları aynı. | — |
| 2026-12-06 | K1 | 2021-02 → 2026-06 (24.844 olay) | Önceden kayıtlı test: 7 günde BISTECH duyurusu → tutma | **Doğrulandı.** %73,9'a karşı %66,4, fark +7,6 puan (GA 5,7 / 9,5), n=2.267, Holm p=0,0015; 6 yılın 6'sında aynı yön (+4,9 ile +8,6). İşlem getirisi +0,75'e karşı +0,20 (fark +0,54 puan, GA 0,29 / 0,79). Puan kontrollü lojistikte etki küçülüyor: katsayı 0,11 (p=0,049, çift yönlü) → etkinin çoğunu günlük puan zaten taşıyor. |
| 2026-12-06 | K2 | 2024-12-09 → 2026-06-30 (6.838 olay, 74 belirsiz çıkarıldı) | Önceden kayıtlı test: değmeden önce aynı gün devre kesici → tutma düşük | **Doğrulanmadı.** %70,5'e karşı %66,6 (ters yön, +3,9 puan, GA −2,3 / +9,9), n=220, Holm p=0,89. İşlem getirisi −0,25'e karşı +0,25 (beklenen yönde ama GA sıfırı içeriyor). |
| 2026-12-06 | K3 | 2021-02 → 2026-06 | Önceden kayıtlı test: 7 günde sermaye artırımı bildirimi → tutma düşük | **Doğrulanmadı.** %66,6'ya karşı %67,1 (−0,5 puan, GA −3,4 / +2,2), n=1.149, Holm p=0,70. İkincil: işlem getirisi −0,02'ye karşı +0,26 (−0,29 puan, GA −0,59 / −0,01; ikincil, düzeltmesiz). |
