# Hakem raporu: Oturum 02, kötü piyasa senaryoları (TavanRobot v1.19 → v1.30)

Tarih: 2026-12-10/11. Konu (Ali'nin isteği): Eleştirmen gerçek piyasadaki en kötü senaryoları sorar, Savunucu robotun bu
olaylarda nasıl hareket edeceğini anlatır, Hakem iyileştirme kararlarını verir.
Dosyalar: [senaryolar.md](senaryolar.md) (19 senaryo), [savunma.md](savunma.md), [kararlar.md](kararlar.md) (tam
tasarımlar, ertelenenler, açma ölçütleri, Faz 2 kontrol listesi). Bu rapor özet ve durum kaydıdır.

## Özet

**Ali'nin 1. sorusu: kilitli kâğıda girdik, tavan erimeye başladı. Çözülmeden aksiyon alabiliyor muyuz?**
v1.19'da hayır. Dolmuş bir pozisyon için gün içinde çıkış yolu yok: robot alış kuyruğunu her 0,5 sn okuyor ama erimeyi
ne kaydediyor ne de karar veriyor. Pozisyon 18:00'de kilitli değilse kapanış seansında satılıyor. v1.30 ile robot
erimeyi kayda geçiriyor ve iki gölge çıkış kuralı çalıştırıyor: **baskı** (son 30 sn'de tavana gelen satış kalan kuyruğun
%30'unu geçerse) ve **erime** (kuyruk zirvesinden %30 eridiyse). Kural tetiklenince "şimdi tavandan satsaydık" satırını
yazıyor, sonra gerçekte ne olduğunu (tavan tuttu mu, gerçek çıkış, TL farkı) aynı kimlikle `golge.csv`'ye ekliyor.
Simülatörde 7 günlük ilk bakış: baskı kuralı başa baş ile hafif olumlu, %30 erime kuralı zararlı (kârlı kilitleri de
erken sattırıyor). Bu yüzden kural kapalı başlıyor; açma kararı 10 iş günü gölge verisinden sonra senin.

**2. soru: 1000 lotluk alış emrinin 300'ü doldu, tavan çözüldü. Ne yapacağız?**
v1.19'da kalan 700 lotu iptal etme kararı yok. Tavan çözüldüğü turda kalan emir tavandan "dolmuş" sayılıyor. Bu borsanın
fiyat-zaman önceliğine uygun (alıcı biz olduğumuz için satıcılar önce bize gelir), yani sanal sonuç dürüst ama koruma
yok. v1.30'da gölge **kalan emir iptali** var: bütün tavan kuyruğunun tahmini bitiş süresi 10 sn'nin altına inince ya da
baskı tetiklenince "kalanı şimdi iptal etseydik" yazıyor; iptalin borsaya yetişip yetişmeyeceğini (1,5 sn gecikme
varsayımıyla) ayrıca işaretliyor. Gerçek emirde asıl çare iptal altyapısı ve "önce iptal onayı, sonra satış" sırası;
bunlar Faz 2 ön koşulu.

**Genel tablo:** 19 senaryonun 7'si kritik. Normal günde alım-satım kararları değişmedi; bu oturum robotu kötü günleri
**görebilir ve ölçebilir** hale getirdi, kuralları açmak veriyle verilecek kararlar. Ayrıca sanal satışların gerçekte
mümkün olup olmadığı artık etiketleniyor (taban kilidi, alıcı yok, kapanışta eşleşme yok, bayat fiyat): sanal kârın
"gerçekleşebilir" kısmı ayrılabilecek. Gerçek emre geçmeden önce kararlar.md §5'teki kontrol listesi tamamlanmalı.

## Senaryolar ve kararlar

| Senaryo | Önem | Hakem kararı |
|---|---|---|
| S2.1 Kilitli pozisyonda tavan erimesi | kritik | İzleme (K2.1) + gölge erime/baskı çıkışı (K2.2) |
| S2.2 Kısmi dolum + tavan çözülmesi | kritik | Gölge kalan emir iptali (K2.3); gerçek iptal Faz 2 (F3) |
| S2.3 Gece kötü haber, D+1 taban kilidi | kritik | Satılabilirlik etiketi (K2.4); "satış bekliyor" Faz 2 (F5); KAP taraması robot dışı (R6) |
| S2.4 Sistemik şok, birlikte bozulma | kritik | Gölge yeni giriş freni (K2.9); Faz 2'de açık olması önerilir |
| S2.5 VBTS tedbirleri (brüt takas, tek fiyat) | kritik | Tedbir listesi robot dışı (R4); robotta okuma sonraki oturum (S4); Faz 2'de tedbirli aday yok (F6) |
| S2.6 Robot-kurum ayrışması | kritik (Faz 2) | Faz 2 ön koşulu (F1, F2, F7) |
| S2.7 Sahte kilit, toplu iptal | yüksek | Gölge en az kilit süresi / açılış bölgesi + toplu iptal izi (K2.10) |
| S2.8 Bayat/donmuş veri | yüksek | Veri akışı nabzı ve uyarı (K2.5); karar dondurma sonraki oturum (S3) |
| S2.9 Pay bazında işlem durdurma | orta-yüksek | Bayat fiyat etiketi (K2.4) + durdurma uyarısı (K2.5) |
| S2.10 Süpürmede kayma, tavanı kendimiz kilitleme | orta (Faz 2 yüksek) | Emir anı duvar gölgesi (K2.8); emir tipi Faz 2 (F8) |
| S2.11 17:59-18:10 bağlantı kopması | yüksek | 18:00 arıza satırı (K2.5); "son bilinen kilit" gölgesi sonraki oturum (S2) |
| S2.12 Gece yeniden başlatma, uyku, güncelleme | yüksek | Bekçi ve kurulum listesi robot dışı (R2, R3); H5 sonraki oturum (S1) |
| S2.13 Çift çalışma, yanlış parametre | yüksek | Tek örnek kilidi + parametre satırı + aralık kontrolü (K2.6) |
| S2.14 Kurum risk limiti, ret, nakit | orta (Faz 2) | Tavan farkı logu (K2.8); gerisi Faz 2 (F10) |
| S2.15 Kendi emrimizle eşleşme, art arda giriş | orta | Önceki oturumdan `AyniHisseAcikkenGiris` gölgesi sürüyor; iptal sırası Faz 2 (F3) |
| S2.16 Hazırlık gelmedi / bozuk model | orta | Hazırlık kontrolü ve gölge fren (K2.8); `HazirlikFreni` sonraki oturum (S5) |
| S2.17 Pozisyon dosyası bozulması | orta | Satır düzeyi okuma, yedek, süreklilik kontrolü (K2.7) |
| S2.18 PC saati kayması | orta | Saat ölçümü sonraki oturum (S6); saat eşitlemesi kurulum listesinde (R3) |
| S2.19 Borsa arızası, seans uzatma, yarım gün hatası | düşük | Elle seans bitişi dosyası sonraki oturum (S2) |

Tartışmada hakemin Savunucuyu haklı bulduğu itirazlar: UFUK (7 Ara) bir kilit erimesi değil erken giriş ve v1.19 bu girişi
yapmazdı; "Collection was modified" bayat veri değil eşzamanlılık hatasıydı (v1.3'te kapandı); ANELE'de kendi emrimizle
eşleşme riski yoktu. Savunucuya iki düzeltme: iptal tetiği `önde/hız` ile değil bütün kuyruğun bitiş süresiyle
hesaplanmalı (önde lot 0 olunca hemen tetiklenirdi); 18:00'den sonra derinlik okunmadığı için "kapanış toplama defteri
okunur" iddiası yanlış.

## Yapılan iyileştirmeler

Mod parametrelerinin hepsi varsayılan 0: normal günde giriş/çıkış/dolum kararları v1.19 ile aynı. Hepsinin ayrıntısı
[DEGISIKLIK_GUNLUGU.md](../DEGISIKLIK_GUNLUGU.md)'de.

| Sürüm | Karar | Ne değişti | Davranış değişikliği |
|---|---|---|---|
| v1.20 | K2.1 | Kuyruk izi (baskı, erime, hız, bitiş süresi, yetişir), `IZ` satırları, bozulma DOLUM açıklamasına önde lot/iptal/süre, `<gün>\golge.csv` | Yok |
| v1.21 | K2.2 | Gölge erime/baskı çıkışı: `ErimeCikisModu=0`, `ErimeBaskiYuzde=30`, `ErimeYuzde=30` | Yok (mod 0) |
| v1.22 | K2.3 | Gölge kalan emir iptali: `IptalModu=0`, `IptalBitisSn=10` | Yok (mod 0) |
| v1.23 | K2.4 | Satılabilirlik ve çıkış fiyatı kaynağı etiketleri (`GOLGE Satilamaz`) | Yok (yalnız açıklama metni) |
| v1.24 | K2.5 | Veri akışı nabzı (XU100/THYAO), donuk veri, 2 dk boş defter, çakışan defter, 18:00 arıza uyarıları | Yok |
| v1.25 | K2.6 | Tek örnek kilidi (`robot\calisiyor.lock`), parametre satırı, aralık kontrolü | İkinci örnek pasif kalır |
| v1.26 | K2.7 | `pozisyonlar.csv` satır satır okuma, başlık kontrolü, bozuk dosya kopyası, günlük yedek (`robot\yedek\`), `son_durum.txt` süreklilik kontrolü | Veri kaybı tespit edilirse yeni giriş durur |
| v1.27 | K2.8 | Hazırlık kontrolü, puan dağılımı, tavan farkı, emir anı duvar gölgesi | Yok |
| v1.28 | K2.9 | Gölge yeni giriş freni: `GirisFreniModu=0`, `EndeksFrenBinde=25` | Yok (mod 0) |
| v1.29 | K2.10 | Gölge `MinKilitSn=0`, `KuyrukAcilisSaniye=0`, toplu iptal izi; `robot/golge_degerlendir.py` (R1) | Yok (0) |
| v1.30 | Hakem denetimi | Kilit sahibinin süreci kapanmışsa (Matriks çöktü) kilit hemen devralınır; `OnStopped` sonrası gelen tur kilidi yeniden yaratmaz; `OnStopped` aktif örnekte her zaman pozisyonları yazar; 10 günden eski `son_durum.txt` yanlış "veri kaybı" vermez | Normal günde yok |

Ayrıca v1.26'da v1.19'da var olan bir veri kaybı yolu kapatıldı: robot ilk turdan önce durdurulursa `OnStopped`
`pozisyonlar.csv`'yi boş listeyle eziyordu.

## Reddedilen / ertelenenler

Hiçbir senaryo reddedilmedi; pakete girmeyenler gerekçeleriyle kararlar.md §3'te:
- **Faz 2 ön koşulu (F1-F12):** emir katmanı ve gerçek dolum, kurum mutabakatı, iptal sırası, çıkış emirleri, "satış
  bekliyor" durumu, tedbirli hisse yasağı, 2 hafta paralel deneme, erken emir tipi (öneri Tavan + KİE), kodda sabit üst
  sınırlar, ret ve nakit, geç başlatmada D+1 kararı, kademeli stop satışı. Gerekçe: sanalda karşılığı yok ya da emir kodu
  gerektiriyor.
- **Robot dışı (R2-R11):** bekçi betiği, kurulum listesi, VBTS tedbir listesi, kurumdan yazılı bilgi, KAP taraması,
  TavanKayit incelemeleri, Matriks API test betiği, `strateji.py` ızgaraları, kriz talimatı, hazırlık özeti.
- **Sonraki oturum (S1-S7):** aşağıda "Açık konular".

## Ali'nin kararları ve gölgeleri açma ölçütleri

Ortak ölçüt: **en az 10 iş günü gölge verisi** ve kurala özgü en az tetik sayısı (yetmezse 20 gün). Ölçüm:
`python robot/golge_degerlendir.py` (varsayılan girdi `/mnt/project-files/robot/canli/`): kural başına tetik sayısı,
"kural açık olsaydı" TL farkı (D+1 dahil), yetişir oranı. Pozitif = kural kazandırırdı.

| Gölge | Açma koşulu | Hakem beklentisi |
|---|---|---|
| Erime çıkışı, BASKI | ≥15 tetik, Σfark > 0, tek işlem Σ'nin yarısını geçmiyor, yetişir ≥ %70 | Açılabilir; `ErimeYuzde=0` ile |
| Erime çıkışı, ERIME (%30) | aynı | Kapalı kalması beklenir |
| Kalan emir iptali | yetişir=1 olan ≥10 tetikte net zarar önlüyor | Kanıt yok, önce veri |
| Yeni giriş freni | normal günlerde ≤1 gün tetik | Faz 2'ye geçerken açılmalı |
| `MinKilitSn` / `KuyrukAcilisSaniye` | ≥20 kuyruk girişi, "girilmezdi" grubu net negatif | Yön olumlu, kanıt az |

Tercih kararları (kararlar.md §4): Faz 2 erken emir tipi, tedbirli hisse politikası, gece maruziyeti (9 Ara'da 350 bin TL
geceye kaldı), Faz 2 başlangıç tutarı.

## Faz 2 kontrol listesi

kararlar.md §5: sanal faz (v1.30 ile 10 kesintisiz gün, uyarıların incelenmesi, gölge raporu, gerçekleşebilir sanal kâr),
işletim (kurulum listesi, bekçi, kriz talimatı, yarım gün listesi), kurum (yazılı bilgiler), kod (F1-F12), paralel deneme
ve **Ali'nin yazılı onayı**.

## Açık konular (sonraki oturumun gündemi, öncelik sırasıyla)

1. **Matriks'te derleme** (v1.19-v1.30 hiç derlenmedi) ve ilk gün `IZ`, `GOLGE`, `UYARI` satırlarının sıklığı; tur süresi.
2. Hakem denetimi bu oturumda kısmen yapıldı (denetim ajanı sınırda kesildi): parantez dengesi, yasak sözdizimi, emir
   çağrısı, CSV başlıkları ve tek örnek kilidi kontrol edildi; **diff'in satır satır tam denetimi sonraki oturumun ilk
   işi** (özellikle v1.20-v1.22 kuyruk izi ve gölge kurallar).
3. R1 ile ilk gerçek gölge raporu (birkaç gün veriden sonra), R4 tedbir listesi, R2/R3 bekçi ve kurulum listesi.
4. S1 H5 + geç başlatmada D+1 gölgesi; S2 son bilinen kilit + elle seans bitişi; S3 donmada karar dondurma.
5. S4 tedbir dosyası; S5 hazırlık freni; S6 saat kayması; S7 gece sınırı ve sektör yoğunlaşması.
6. Oturum 01'den: `AyniHisseAcikkenGiris`, `OnayTur`, `KapanisTavanKontrol` gölgelerinin 2 haftalık değerlendirmesi;
   robot dışı `strateji.py` maliyet (%0,05 → %0,075) ve `kumulatif.py` düzeltmeleri.

## Güncel sürüm ve kurulum notu

- **Güncel sürüm: TavanRobot v1.30** (`robot/TavanRobot.cs`; kopya `/mnt/project-files/robot/v130/`, PC'de
  `C:\TavanData\TavanRobot_v1.30.cs`). Seans bitince v1.1/v1.2 yerine kurulur; Symbol = THYAO, diğer parametreler
  varsayılan.
- **Derleme hatası çıkarsa ilk bakılacak yerler:** tek örnek kilidi (`KilitDene`, `KilitBirak`: `FileStream`,
  `FileShare.None`, `Flush(true)`, `Process.GetProcessById`), `Guid.NewGuid` / `Process.GetCurrentProcess` (OnInit),
  `Debug`'ın zamanlayıcıdan çağrılması (`EkranaYaz`), oturum 01'den `File.Replace`, `Thread.Sleep`,
  `TimeSpan.TryParse`. Hata metninin fotoğrafı yeterli; geri dönüş yolu o satırı daha basit bir çağrıyla değiştirmek.
- **`robot\calisiyor.lock` ne işe yarar:** aynı anda iki robot çalışıp aynı pozisyonları iki kez işlemesin diye. Robot
  durdurulunca silinir. Matriks çökerse yeni açılışta kendiliğinden devralınır (v1.30). Robot yine de "IKINCI ORNEK:
  pasif" yazarsa: önce başka bir TavanRobot çalışmadığından emin ol, sonra robotu durdurup bu dosyayı sil ve yeniden başlat.
- **`UYARI VERI KAYBI`:** dünkü açık pozisyonlar bugün dosyada yoksa yazılır ve o gün yeni giriş yapılmaz. Bu satırı görürsen
  haber ver; `robot\yedek\` klasöründe günlük yedek var.
- Acil durdurma (oturum 01'den): `C:\TavanData\robot\DUR` adlı boş dosya yeni sanal girişleri durdurur.

## Sonraki oturum nasıl başlar

Bu raporun "Açık konular" listesinden: önce Matriks derleme sonucu ve ilk günlerin `olaylar.txt` / `golge.csv` dosyaları
okunur, ardından v1.20-v1.30 diff'inin tam hakem denetimi yapılır. Eleştirmen yeni oturumda en güncel sürüm (v1.30 ya da
sonrası) üzerinden başlar.
