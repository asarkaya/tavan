# TavanRobot tartışma çalışması

`robot/TavanRobot.cs` (Matriks IQ Algo, C#, **sanal emirli** canlı tavan robotu; emir göndermez) üzerinde yürüyen
eleştiri-savunma-hakem çalışması. Amaç robotu hatasız, kural kitabıyla (`robot/KURALLAR.md`) uyumlu ve gerçek emre
geçişe hazır hale getirmek.

## Kurallar (Ali'nin kuralları)

- **Roller:**
  - **Eleştirmen:** en güncel sürümü, kural kitabını ve canlı çıktıları inceler; her eleştiriyi kimlik (`E<oturum>.<sıra>`),
    önem, yer, sorun, kanıt, test ve önerilen yönle yazar. Kodu değiştirmez.
  - **Savunucu:** her eleştiriyi kod ve veriyle kontrol eder; kabul / kısmen kabul / ret kararını gerekçesiyle yazar.
    Kabul ettiği her eleştiriyi uygular. Strateji kararı niteliğindeki değişiklikleri **gölge parametre** olarak ekler
    (varsayılan eski davranış; "GOLGE ..." satırı yazar).
  - **Hakem:** anlaşmazlıkları kanıta bakarak karara bağlar (Savunucu haklı / Eleştirmen haklı / Ali'nin kararı), yapılan
    düzeltmeleri denetler (derlenebilirlik, mantık, dosya biçimi uyumu, emir gönderen çağrı olmaması), küçük ve kesin
    düzeltmeleri kendisi yapar, oturum raporunu yazar.
- **Dil:** Türkçe.
- **Tur sınırı yok:** bir oturum, konular kapanana ya da Ali durdurana kadar sürer.
- **Her zaman en güncel sürüm üzerinden** çalışılır.
- **Kabul edilen (ya da kısmen kabul edilen) her eleştiri bir sürümdür:** ayrı commit, koddaki `Surum` sabiti ve
  `DEGISIKLIK_GUNLUGU.md` kaydı birlikte güncellenir.
- **Oturum kapanınca hakem raporu** (`oturum_NN/RAPOR.md`) yazılır. **Yeni oturum bu rapordan devam eder:** "Açık konular"
  listesi bir sonraki oturumun gündemidir.
- Strateji tercihleri (gölge parametreleri açmak, eşikler, maliyet varsayımı) **Ali'nin kararıdır**; çalışma bunları
  önerir, kendisi açmaz.
- Robot emir göndermez; `pozisyonlar.csv`, `sanal_emirler.csv`, `puanlar.csv` ve hazırlık dosyalarının sütunları akşam
  görevi okuduğu için değiştirilmez (yeni bilgi yeni dosyaya ya da açıklama alanına yazılır).
- Matriks derleyicisi C# 7.3 civarı ve hassastır: yeni `using` eklenmez (geçmişte `using System.Threading;` derlemeyi
  bozdu), yalnız tam adlar ve doğrulanmış API'ler kullanılır.

## Klasör düzeni

```
robot/tartisma/
  README.md                 bu dosya
  DEGISIKLIK_GUNLUGU.md     sürüm geçmişi (her sürüm: ne değişti, neden, kategori, davranış değişikliği)
  oturum_01/
    elestiri.md             Eleştirmen raporu
    savunma.md              Savunucu yanıtı
    RAPOR.md                Hakem raporu (oturum durumu, kararlar, açık konular)
  oturum_02/ ...            sonraki oturumlar aynı düzende
```

İlgili dosyalar: `robot/TavanRobot.cs`, `robot/KURALLAR.md`, `robot/canli_karsilastir.py`. Canlı çıktılar (salt okunur):
`/mnt/project-files/robot/canli/<tarih>/`.

## Sürüm serisi

- **v1.x** bu tartışma çalışmasının serisidir (v1.0-v1.2 oturum öncesi; v1.3 ve sonrası tartışma oturumlarından).
- Ali'nin strateji verisiyle diğer thread'in yapacağı sürüm **v2.0** olacaktır; tabanı o anki **en güncel v1.x**'tir.
  v2.0 çalışması başlarken bu klasördeki son hakem raporunun "Açık konular" ve "Ali'nin karar vermesi gereken konular"
  bölümleri dikkate alınmalıdır.

## Güncel durum

- **Güncel sürüm:** TavanRobot **v1.30** (oturum 02 kötü senaryolar + hakem denetimi).
- **Son rapor:** [oturum_02/RAPOR.md](oturum_02/RAPOR.md) (önceki: [oturum_01/RAPOR.md](oturum_01/RAPOR.md))
