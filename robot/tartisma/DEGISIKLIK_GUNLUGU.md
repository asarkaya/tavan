# TavanRobot değişiklik günlüğü

`robot/TavanRobot.cs` (Matriks IQ Algo, sanal emirli canlı robot) sürüm geçmişi. Kural: tartışma oturumlarında kabul
edilen (ya da kısmen kabul edilen) her eleştiri ayrı bir sürüm ve ayrı bir commit olur. Sürüm numarası koddaki
`Surum` sabitiyle aynıdır. Kategoriler: **hata düzeltme**, **sağlamlık**, **loglama**, **kalıcılık**,
**KURALLAR uyumu**, **gölge parametre** (strateji kararı; varsayılan eski davranış, yalnız olaylar.txt'ye "GOLGE" satırı
yazar ya da kapalıdır; açıp açmamak Ali'nin kararıdır).

## Geçmiş (oturum öncesi)

| Sürüm | Tarih | Commit | Ne değişti |
|---|---|---|---|
| v1.0 | 2026-12-06 | e79b8f7 | İlk sürüm: hazırlık + iki LightGBM modelini okur, 10:00'da puanlar, erken ve kuyruk bacağında sanal emir, 18:00 geceye kalma, D+1/D+2 çıkışları, `pozisyonlar.csv` kalıcılığı. |
| v1.1 | 2026-12-06 | a643cee | Matriks derlemesi: `using System.Threading;` kaldırıldı (`Interlocked` tam adla), `Emir` metodu yeniden adlandırıldı. 7-9 Aralık canlı çıktıları bu sürümle üretildi. |
| v1.2 | 2026-12-08 | 75676b7 | "Collection was modified" (8 Ara 12:36, 9 Ara 14:16): derinlik listeleri `Kopya` ile kopyalanıp geziliyor. |

## Oturum 01 (2026-12-10, `tartisma/oturum_01/`)

### v1.3 (2026-12-10) — E1.1: derinlik kopyası doğrulanıyor, okunamayan defter kilit sayılmıyor
- **Ne değişti:**
  - `DefterOku`: `Kopya` alış ya da satış tarafında `null` dönerse tur "defter okunamadı" sayılır (`DefterOk=false`). Önceden satış kopyası `null` iken `satisBos=true` kalıyor ve defter **kilitli** sayılıyordu.
  - Yeni `KademeDogrula`: kopyada null satır, fiyat ≤ 0, negatif lot ya da sıra bozukluğu (alışta artan, satışta azalan fiyat) varsa görüntü yırtık sayılır ve tur atlanır. `Price`/`Size` satır başına bir kez okunur.
  - Erken süpürme (`BekleyeniUygula`) derinliği yeniden okumuyor; aynı turun doğrulanmış satış görüntüsünü (`Hisse.SatisF/SatisL`) kullanıyor (yeniden okuma `null` dönünce emrin tamamı kuyruğa düşüyordu).
  - Sayaçlar: kopya hatası, yırtık defter, şüpheli kilit (kilitli görünüyor ama son işlem tavanın altında) nabız satırına yazılır.
  - **Gölge parametre `OnayTur` (varsayılan 1 = v1.2 davranışı):** kuyruk girişi için kilit, kalan emrin dolmuş sayılması için kilit bozulması bu kadar ardışık tutarlı görüntüyle onaylanır. 1 iken tek görüntüyle verilen her karardan sonra "GOLGE OnayTur" satırı bir sonraki görüntüde kararın teyit edilip edilmediğini yazar.
- **Neden:** v1.2'de kopya alınamayınca defter sessizce kilitli sayılabiliyordu (sahte kuyruk girişi, sahte dolum); `List<T>.ToArray()` sürüm kontrolü yapmadığı için yırtık kopya iz bırakmıyordu.
- **Kategori:** hata düzeltme + sağlamlık + loglama; `OnayTur` gölge parametre.
- **Davranış değişikliği:** Yalnız hatalı okumalarda (önceden yanlış karar üretiyordu). Tutarlı defterde sonuç aynı.
