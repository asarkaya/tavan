"""rapor.py ve simulator.py'yi denemek için TavanKayit biçiminde sahte iki günlük kayıt üretir.

  python kayit/sahte_veri.py /tmp/sahte
AAA: 10:30'da tavana kilitlenir, 14:00'te kilit bozulur, ertesi gün düşük açılır.
BBB: 11:00'de kilitlenir, kapanışa kadar tutar, ertesi gün yüksek açılır.
Zamanlar PC saatiyle (Europe/Berlin, İstanbul'dan 2 saat geri) yazılır.
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

BERLIN_FARK = timedelta(hours=2)


def ts(gun, hhmmss):
    t = datetime.strptime(f"{gun} {hhmmss}", "%Y-%m-%d %H:%M:%S") - BERLIN_FARK
    return t.strftime("%Y-%m-%d %H:%M:%S.000")


def gun1(klasor: Path, gun: str):
    der, isl = ["zaman;sembol;taraf;kademe;fiyat;lot;emir"], [
        "zaman;sembol;son_fiyat;son_adet;toplam_adet;islem_saati;alan;satan;tavan;alis_emir;satis_emir"]
    toplam = {"AAA": 0, "BBB": 0}

    def goruntu(t, s, alis, satis):
        for k, (f, l, e) in enumerate(alis, 1):
            der.append(f"{t};{s};A;{k};{f};{l};{e}")
        for k, (f, l, e) in enumerate(satis, 1):
            der.append(f"{t};{s};S;{k};{f};{l};{e}")

    def islem(t, s, fiyat, adet, tavan):
        toplam[s] += adet
        isl.append(f"{t};{s};{fiyat};{adet};{toplam[s]};;;;{tavan};0;0")

    # AAA, tavan 11.00
    start = datetime.strptime("10:20:00", "%H:%M:%S")
    for m in range(0, 230):  # her dakika bir görüntü, 10:20 - 14:10
        t = (start + timedelta(minutes=m)).strftime("%H:%M:%S")
        T = ts(gun, t)
        if t < "10:30:00":
            goruntu(T, "AAA", [(10.95, 20000, 5), (10.94, 15000, 4)], [(10.96, 8000, 2), (11.0, 30000, 6)])
            islem(T, "AAA", 10.96, 5000, 11.0)
        elif t < "14:00:00":
            k = m - 10
            lot = 200000 + 3000 * k if t < "13:30:00" else max(20000, 200000 + 3000 * 180 - 25000 * (m - 190))
            goruntu(T, "AAA", [(11.0, lot, 40 + k), (10.99, 30000, 10)], [])
            islem(T, "AAA", 11.0, 2000, 11.0)
        else:
            goruntu(T, "AAA", [(10.9, 50000, 20), (10.88, 30000, 9)], [(10.92, 40000, 12)])
            islem(T, "AAA", 10.9, 80000, 11.0)
    # AAA kilit bozulurken (13:59:30) tavandan büyük satış: tavandaki kuyruğu tüketir
    islem(ts(gun, "13:59:30"), "AAA", 11.0, 400000, 11.0)

    # BBB, tavan 22.00
    start = datetime.strptime("10:50:00", "%H:%M:%S")
    for m in range(0, 431):  # 10:50 - 18:00
        t = (start + timedelta(minutes=m)).strftime("%H:%M:%S")
        T = ts(gun, t)
        if t < "11:00:00":
            goruntu(T, "BBB", [(21.9, 10000, 3)], [(21.95, 5000, 2)])
            islem(T, "BBB", 21.95, 3000, 22.0)
        else:
            k = m - 10
            goruntu(T, "BBB", [(22.0, 500000 + 2000 * k - 1000 * (k // 3), 100 + k)], [])
            islem(T, "BBB", 22.0, 1500, 22.0)
    der.sort(key=lambda s: s.split(";")[0] if not s.startswith("zaman") else "")
    isl[1:] = sorted(isl[1:], key=lambda s: (s.split(";")[1], s.split(";")[0]))
    klasor.mkdir(parents=True, exist_ok=True)
    (klasor / "derinlik.csv").write_text("\n".join(der) + "\n", encoding="utf-8")
    (klasor / "islem.csv").write_text("\n".join(isl) + "\n", encoding="utf-8")


def gun2(klasor: Path, gun: str):
    isl = ["zaman;sembol;son_fiyat;son_adet;toplam_adet;islem_saati;alan;satan;tavan;alis_emir;satis_emir",
           f"{ts(gun, '10:00:01')};AAA;10.5;50000;50000;;;;11.99;0;0",
           f"{ts(gun, '10:00:01')};BBB;23.1;30000;30000;;;;24.2;0;0"]
    klasor.mkdir(parents=True, exist_ok=True)
    (klasor / "islem.csv").write_text("\n".join(isl) + "\n", encoding="utf-8")


if __name__ == "__main__":
    kok = Path(sys.argv[1] if len(sys.argv) > 1 else "sahte")
    gun1(kok / "2026-12-02", "2026-12-02")
    gun2(kok / "2026-12-03", "2026-12-03")
    print("Sahte veri:", kok)
