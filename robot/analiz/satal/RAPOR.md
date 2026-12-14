# Bozulunca sat, yeniden yapışınca geri al — kayıt verisiyle test (14 Ara 2026)

**Soru (Ali):** Robot bozulma anında satıp yeniden kilitlenince hemen geri alsa, tutmaktan iyi olur mu?

**Veri:** TavanKayit derinlik (25 kademe) + işlem akışı. Günler: 4, 7, 8, 9, 10, 11 ve 14 Aralık. Tavana kilitlenen 183 hisse-gün var.
Ertesi gün açılışı Yahoo'dan alındı. 14 Ara'nın ertesi günü henüz yok, bu yüzden ana tablo 6 gün ve 133 olay.

**Varsayım:** Her olayda ilk kilit anında tavandan 50 bin TL'lik pozisyon tutuluyor. Giriş tüm kurallar için aynı olduğundan fark yalnız çıkış ve geri alıştan geliyor.
- **Satış:** Bozulmadan sonraki defter görüntüsünde alış kademelerine piyasa satışı yapılır (gerçek fiyatlar).
- **Geri alış (kilit):** Yeniden kilitlenince tavandan emir verilir ve kuyruğun sonuna girilir. Dolum, gerçek tavan işlemleri ve iptallerle hesaplanır. Kuyruk yeniden bozulursa emir dolmuş sayılır (ters seçim).
- **Geri alış (yakın):** Tavana %0,5 kala tavana kadar süpürülür. Kilit görmeden %2 düşerse satılır.
- **Gün sonu:** 18:00'de kilitliyse ertesi açılıştan, değilse kapanıştan değerlenir. Maliyet taraf başına %0,075.

| Kural (133 olay, 4–11 Ara) | Toplam TL | İşlem başı |
|---|---:|---:|
| Tut (bugünkü robot) | +59.302 | +%0,89 |
| Bozulunca sat, geri alma | +41.350 | +%0,62 |
| Bozulma 30 sn sürünce sat, geri alma | +24.743 | +%0,37 |
| Bozulma 30 sn sürünce sat, yapışınca kuyruktan geri al | +17.013 | +%0,26 |
| Bozulma 5 sn sürünce sat, yapışınca kuyruktan geri al | +9.669 | +%0,15 |
| Bozulunca sat, yapışınca kuyruktan geri al | +163 | %0,00 |
| Bozulunca sat, %0,5 kala süpürerek geri al | −76.384 | −%1,15 |

**Neden kaybettiriyor (7 günün hepsi, 183 olay):**
- 183 olayın 101'i gün içinde en az bir kez bozuldu. Bozulanlar ortalama 3,3 kez bozulup yeniden yapıştı (MANAS 11 Ara'da 11 kez).
- Her turda tavanın altından satılıp tavandan geri alınıyor. Kuyrukta sona düşüldüğü için bir kısmında hiç dolum olmuyor. Dolum olduğunda da çoğu kez yeniden bozulurken oluyor (ters seçim).
- Bozulup sonra tavanda kapananlarda satmak 84 bin TL kaybettirdi. Bozuk kapananlarda satmak 59 bin TL kurtardı. Bozulmaların çoğu geçici.
- 7 günün 5'inde "tut" daha iyiydi. Bozulunca satmak yalnız kötü günlerde (4, 7 ve 10 Ara) az farkla öne geçti.

**Sonuç:** Robot hızlı olsa bile kayıp hızdan değil fiyattan geliyor. Kurala geçilmedi. Ay sonunda gölge kayıtlarıyla yalnız "kalıcı bozulmayı geçiciden ayıran" bir işaret aranacak; geri alış fikri tekrar denenmeyecek.

Kod: `suz.py` (günü tavana değenlere süzer), `satal.py` (simülasyon), `d1.py` (Yahoo ertesi açılış). Ham sonuç: `sonuclar.csv`.
