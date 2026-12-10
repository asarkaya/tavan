# TavanRobot v1.19 ile v1.2 geçmiş veri karşılaştırması (10 Aralık 2026)

## Kısa sonuç

**v1.19 geçmiş veride verim artışı göstermiyor.** 1 Temmuz – 4 Aralık 2026 (1 dk veri, örnek dışı puanlar) taban senaryoda
v1.2 işlem başı **+%2,23** (357 işlem, isabet %59,4, toplam ~+399 bin TL), v1.19 **+%1,92** (338 işlem, isabet %59,2,
~+325 bin TL). Fark −74 bin TL, %95 aralık −171 / +22 bin TL: **anlamlı değil.** Kuyruk dolumu %50 ya da altına
inince fark anlamlı hale geliyor ve v1.19 aleyhine büyüyor (−107 / −178 bin TL).

Ama bu farkın neredeyse tamamı **Kasım ayından** geliyor (aynı hisselerin art arda tavan serileri: ALKLC, ANELE, BIGEN,
BULGS). Ağustos–Ekim'de v1.2'nin 10:00'daki erken girişleri zararlıydı (ort. −%0,8 / −%1,4 / −%1,3) ve Ekim'de v1.19
**+19,7 bin TL daha iyiydi**. Kasım'ı çıkarınca v1.19 ~+20 bin TL önde. Sonuç rejime bağlı; ne "v1.19 daha iyi" ne de
"v1.19 kötü" denebilir.

Canlı 7–10 Aralık: v1.2 ile v1.19 arasındaki tek fark UFUK (7 Ara 10:00:31, −8.231 TL). v1.19 bu işleme girmezdi:
kümülatif +19.925 → +28.156 TL. Tek işlem, istatistiksel değeri yok.

## Neyi karşılaştırdık

`DEGISIKLIK_GUNLUGU.md`'ye göre v1.3–v1.18 hata düzeltme, loglama ve gölge parametre (varsayılanla davranış aynı).
v1.19'daki tek davranış değişikliği: `ErkenAcilisSaniye = 30` (erken bacakta açılışın ilk 30 sn'si kapalı, erken giriş en
erken 10:01). Bu yüzden iki sürüm aynı kural kitabıyla (KURALLAR.md) simüle edildi, tek fark erken girişin en erken
dakikası. v1.2 bu simülasyonda kâğıt robotla (robot.py kuralları) aynıdır; `DuvarMinKat` canlıda var, kâğıtta yok.

| | v1.2 / kâğıt robot | v1.19 |
|---|---|---|
| Erken giriş en erken | 10:00 (önceki fiyat açılış seansı olabilir) | 10:01 |
| Diğer kurallar | aynı | aynı |

Yöntem (1 dk yaklaşımı): aday = açılış > %2, tavanda açmayan, örnek dışı puan (`puan_yak1` ≥ 0,60 erken, `puan_degme` ≥ 0,75
kuyruk; `tahmin/kod/model.py` walk-forward, 2026 olayları ≤2025 verisiyle eğitilmiş model; AUC 0,609, önceki çalışma 0,611).
Erken tetik: dakika içinde tavana ≤%1, dakika başında kilit yok, önceki fiyattan ≥%0,3 yükseliş (10:00'da önceki fiyat =
açılış). Kuyruk: ilk tavana değme. Aynı hisse-günde önce gelen bacak, günde en fazla 8. Çıkış KURALLAR §3, maliyet taraf başı
%0,075. 359 hisse, 538 aday hisse-gün. Not: Yahoo XUTUM verisi artık boş, `m_xutum_*` için XU100 kullanıldı.

## Duyarlılık (tüm dönem, fark = v1.19 − v1.2, gün yeniden örneklemeli %95 aralık)

Erken giriş fiyatı: kayma 0 = tetik fiyatı (tavanın ~%1 altı), 0,5 = yarı yolda, 1 = tavandan (en kötümser).
Kuyruk dolumu: tutan tavanlarda emrin dolma oranı (bozulanlarda hep dolar).

| Kuyruk dolumu | Erken kayma | v1.2 işlem başı | v1.19 işlem başı | Fark (TL) | %95 aralık |
|---|---|---|---|---|---|
| %100 | 0 | +%2,23 | +%1,92 | −74 bin | −171 / +22 bin |
| %100 | 0,5 | +%1,77 | +%1,54 | −56 bin | −151 / +40 bin |
| %100 | 1 | +%1,31 | +%1,16 | −37 bin | −133 / +59 bin |
| %50 | 0 | +%2,20 | +%1,53 | −144 bin | −256 / −36 bin |
| %50 | 1 | +%1,24 | +%0,70 | −107 bin | −213 / −0,3 bin |
| %25 | 0 | +%2,17 | +%1,31 | −178 bin | −306 / −60 bin |
| %25 | 1 | +%1,20 | +%0,43 | −142 bin | −263 / −26 bin |

Dolum düştükçe v1.19 daha çok kaybediyor, çünkü 10:00'da erken girişi kaçan hisse çoğunlukla hemen kilitleniyor ve v1.19
onu kuyruktan (dolum belirsiz) alıyor.

Geliştirme (Tem–Eyl, 78 işlem) / kapalı (Eki–4 Ara, 279 işlem): taban senaryoda fark −6 bin / −68 bin, ikisi de anlamsız.
Kural bu verilere bakılarak seçilmedi (UFUK'tan geldi), yani iki dönem de bu kural için örnek dışı.

v1.2'nin 10:00 erken girişleri (156 işlem, 57 gün): ort. +%3,15 (%95 aralık +0,38 / +5,74), isabet %62,8; diğer erken
girişler +%1,73. Aylara göre: Ağu −0,84 (10), Eyl −1,36 (7), Eki −1,30 (53), Kas +6,87 (81), Ara +3,59 (4).

## Geçmiş veriyle test EDİLEMEYENLER

Geçmişte derinlik (emir defteri) verisi yok, 1 dk mum var. Bu yüzden:
- **Erken bacağın satış duvarı koşulu** (tavana kadar ≤ 5 milyon TL) ve **uyum kuralı** `DuvarMinKat = 2`: uygulanamadı.
  Gerçekte 10:00 girişlerinin bir kısmı bu koşullarla elenirdi.
- **Kuyruk sırası ve dolum** (iyimser/kötümser model, v1.10): yalnız varsayım tablosuyla gösterildi.
- **Süpürme fiyatı ve kısmi dolum**: erken kayma tablosuyla gösterildi.
- **30 saniyelik zamanlama**: 1 dk çözünürlükte 10:00:00–10:00:30 ile 10:00:30–10:01 ayrılamıyor; v1.19 için 10:00
  dakikasının tamamı kapalı sayıldı (v1.19'da da erken giriş en erken 10:01, yani bu kısım doğru).
- **v1.3 defter doğrulama, OnayTur, v1.8 son geçerli görüntü, yarım gün, yeniden başlatma**: hatalı/eksik okumalara karşı
  düzeltmeler; geçmiş mumlarda bu hatalar olmadığı için etkileri ölçülemez (canlıda sahte kilit/sahte dolumu önler).
- **Günlük veri (2019+, backtest/)**: gün içi zamanlama olmadığı için iki sürümü ayıramaz.
- Açık pozisyon sınırı (12) simülasyonda yok; puan, canlı robotun günlük modeli yerine yıllık walk-forward modelden.

## Öneri

v1.19'u **kararlılık (hata düzeltmeleri) açısından** kullanmaya devam etmek mantıklı: v1.3–v1.18 değişiklikleri canlıdaki
okuma hatalarına karşı ve sonucu kötüleştirmiyor. **`ErkenAcilisSaniye = 30` ise kanıtlı bir iyileştirme değil:** geçmişte
ortalamada nötr ile hafif zararlı arası, dolum düşükse zararlı. Not: v1.19'da parametre 30 iken atlanan sinyal hiç loglanmıyor (kod 978. satırda "GOLGE ErkenAcilis" satırından önce
dönüyor), yani canlıda "0 olsaydı ne olurdu" kendiliğinden görünmüyor. İki yol: (1) atlanan sinyali loglayan küçük bir
sürüm (v1.20, davranış aynı) yapıp 2 hafta izlemek, (2) parametreyi 0'a döndürmek. Kanıt ikisini de desteklemiyor ya da
dışlamıyor; ben (1)'i öneririm.

Dosyalar: `v119_test.py` (kod), `karsilastirma.csv` (tüm senaryolar), `degisen_islemler.csv` (iki sürümde farklı olan
183 hisse-gün).
