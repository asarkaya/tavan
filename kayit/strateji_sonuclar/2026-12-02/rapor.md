# Giriş/çıkış kuralları: ilk deneme (2 Aralık 2026)

**Kısaca (3 Aralık açılış fiyatlarıyla güncellendi):** En iyi sonucu erken giriş verdi. Kural: kilit oluşmadan, tavana %1 kala, satış duvarı 5M TL'den azsa satışları süpür; kilit bozulursa ya da 2 dk'da kilit gelmezse sat. Bu kural +4.034 TL yazdı (8 giriş, hisse başı 50 bin TL). Gün içinde kapanan 6 işlemin toplamı -1.457 TL. Geceye kalan AKENR +%5,4, ASUZU +%5,6 açıldı. Kilit anında kuyruğa girip tutmak -13.794 TL (dolan 6 hissenin 5'i zararla açıldı). Aynı girişe bozulma + baskı çıkışı eklenince -1.776 TL.

## Kapanış özeti

Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla değeri (satış komisyonu düşülmüş). Son sütun geceye kalanları ertesi gün açılışından sayar.

| Kural | Girilen para | Gün sonu elde olan | Fark | Ertesi açılışla | Fark |
|---|---|---|---|---|---|
| Kilitte kuyruğa gir, tut | 300.005 TL | 290.050 TL | -9.955 TL | 286.210 TL | -13.794 TL |
| Kilitte kuyruğa gir, bozulma/baskıda sat | 250.033 TL | 248.256 TL | -1.776 TL | 248.256 TL | -1.776 TL |
| Erken gir (tavana %1), tut | 397.176 TL | 386.984 TL | -10.192 TL | 391.855 TL | -5.321 TL |
| Erken gir (tavana %1), bozulma/stop/zamanda sat | 397.176 TL | 396.289 TL | -886 TL | 401.209 TL | +4.034 TL |
| Erken gir (tavana %1), tüm çıkış kuralları | 397.176 TL | 396.289 TL | -886 TL | 398.682 TL | +1.507 TL |

> **Uyarı: tek günlük, 1,5 saatlik veri.** Kayıt bugün 16:29'da başladı (İstanbul). Tavana %5'ten yakın 46 hisse var, 20'si kilitlendi, kilitlenmeden erken giriş denenebilen yalnız 8 hisse (ARENA, PRDGS, OBASE, ASUZU, AKENR, LIDER, OZATD, PASEU) var. Aşağıdaki sayılar kuralların çalıştığını ve yönünü gösteriyor, parametre seçmek için yeterli değil. Her şey parametrik; günler biriktikçe aynı komutla yeniden çalıştırılacak.

## Değerleme

Geceye kalan pozisyonlar **3 Aralık açılış fiyatından** (Yahoo günlük Open) satılmış sayıldı. Gün içinde kapananlar kendi satış fiyatından değerlendi. Hisse başı 50.000 TL, komisyon tek yön binde 0,5.

## Kurallar

**Giriş**
- `kilit`: kilit (satış tarafı boş, alış tavanda) en az N sn sürünce tavandan alış, kuyruğun sonuna.
- `erken`: kilit yokken fiyat tavana ≤ %u, son 30 sn'de ≥ %h yükselmiş, tavana kadar satış duvarı ≤ D TL ise tavandan alış. Bir sonraki defterdeki satışları süpürür, kalanı kuyruğa girer.

**Çıkış** (kuyrukta dolmamış emir de aynı sinyalle iptal edilir)
- `bozulma`: kilit bozulunca (satış açıldı) alış kademelerine piyasa satışı.
- `baski`: kilitliyken son 30 sn'de tavana gelen satış, tavandaki alış lotunun ≥ %30'u ise tavandan sat.
- `erime`: kilitliyken tavandaki alış lotu kilit zirvesinden ≥ %30 erirse tavandan sat.
- `stop` / `zaman`: erken girişte kilit oluşmadan fiyat maliyetin %2 altına inerse ya da 2 dk içinde kilit gelmezse sat.

Emir, sinyalden sonraki defter görüntüsüyle (~0,5 sn gecikme) işlenir. Kuyrukta fiyat-zaman önceliği var; iptaller kuyruğa orantılı dağılır.

## Sonuçlar (110 kombinasyondan seçmeler)

| Kural | Sinyal | Dolan | Gün içi çıkış | Geceye kalan | Toplam TL | Ort. % | En kötü % |
|---|---|---|---|---|---|---|---|
| kilit, tut | 19 | 6 | 0 | 6 | **-13.794** | -4,60 | -9,78 |
| kilit + bozulma | 19 | 6 | 5 | 1 | -2.821 | -0,94 | -1,60 |
| kilit + bozulma + baskı | 19 | 5 | 5 | 0 | -1.776 | -0,71 | -1,60 |
| erken u1 h0,3 D5M, tut | 8 | 8 | 0 | 8 | -5.321 | -1,34 | -8,94 |
| erken u1 h0,3 D5M + bozulma, stop, zaman | 8 | 8 | 6 | 2 | **+4.034** | +1,02 | -1,10 |
| erken u1 h0,3 D5M + bozulma, erime, baskı, stop, zaman | 8 | 8 | 7 | 1 | +1.507 | +0,38 | -1,10 |
| erken u3 h1 D5M + bozulma, stop, zaman | 10 | 10 | 8 | 2 | +2.606 | +0,53 | -3,80 |
| erken u3 h0,3 D5M + bozulma, stop, zaman | 14 | 14 | 14 | 0 | -6.763 | -0,99 | -3,80 |

Kilit + tut işlemlerinin açılış getirileri: ARENA +%2,2, DSTKF -%1,1, LIDER -%6,7, OBASE -%9,8, OZATD -%5,3, PRDGS -%6,9.

Tam liste `strateji_ozet.csv`, her işlemin adım adım hikâyesi `strateji_islemler.csv` (olaylar kolonu).

## Ne öğrendik

1. **Kilitte kuyruğa girmek yine ters seçim.** 19 kilit sinyalinin 13'ünde emir hiç dolmadı (önde 8 ila 62 milyon TL alış vardı). Dolan 6 hisseden 3'ü kilit bozulurken (ARENA, LIDER, OBASE), 3'ü kuyruk birden eridiğinde (DSTKF, OZATD, PRDGS) doldu. 4'ü tavanda kapanmadı. Tutunca OBASE -%9,9, LIDER -%5,2, PRDGS -%4,4.
2. **Çıkış kuralları kayıpları %80 kesiyor.** "Bozulunca sat" OBASE'i -%9,9 yerine -%1,3'te, LIDER'i -%5,2 yerine -%0,4'te kapattı. "Satış baskısı" PRDGS'de kuyruğun önündeki 131 bin lot 55 sn'de eridiğinde devreye girdi ve tavandan zararsız çıktı. Kilit bozulmadan önce davranan tek sinyal bu oldu.
3. **Bedeli var:** ARENA'da bozulma kuralı 11,17'den sattırdı (-%1,6), hisse sonra tekrar kilitlenip tavanda kapandı. Kısa süreli açılmalara tolerans (örneğin X sn açık kalırsa sat) denenecek.
4. **Erken giriş gerçekten "hızlı gitmek" demek.** Tavana %1 kala satışları süpüren emir 8 hissenin 8'inde doldu. Kilitlenenlerde (AKENR, ASUZU, ARENA) maliyet tavanın %0,6 ila 0,8 altında. Kilitlenmeyen 5 hissenin (LIDER, MAKIM, OBASE, SEGMN, SEGYO) 2 dk zaman kuralıyla zararı -%1,1 ile +%0,2 arasında kaldı. Tutulsalardı OBASE -%9,1, LIDER -%4,9, SEGYO -%4,2 olurdu.
5. **Gevşek erken giriş (tavana %3) zarar yazıyor:** 14 giriş, hiçbiri geceye kalmadı. Bugünkü veriyle eşik %1 civarında olmalı.
6. **Erime kuralı tartışmalı.** ASUZU'yu tavanda kilitliyken 17:29'da sattırdı. Hisse kilitli kapandı ve ertesi gün +%5,1 açıldı, yani erime kuralı bu işlemde ~2.500 TL kaçırdı. Erime iptallerden de oluyor, baskı sinyali daha temiz görünüyor.

## Sıradaki adımlar

- Gün sayısı arttıkça ızgarayı her gün çalıştırıp kural sıralamasının tutarlı kalıp kalmadığına bakmak. En az 10 ila 15 günde 50+ kilit olayı lazım.
- Bozulmaya tolerans, baskı eşiği (0,2/0,3/0,5) ve alış emir sayısındaki düşüşü yeni sinyal olarak eklemek.
- Kayıt robotunun 10:00'dan itibaren çalışması: sabah kilitlenenler bugünkü veride yok.

## Çalıştırma

```
python kayit/strateji.py C:\TavanData\2026-12-02 --izgara                     # tüm ızgara
python kayit/strateji.py C:\TavanData\2026-12-02 --giris erken --u 1 --h 0.3 --duvar 5000000 --cikis bozulma,baski,stop,zaman
python kayit/acilis_yahoo.py 2026-12-03 --islemler strateji_islemler.csv > acilis.csv
python kayit/strateji.py C:\TavanData\2026-12-02 --izgara --acilis-csv acilis.csv
```
