#!/usr/bin/env python3
"""TavanRobot gölge değerlendirmesi (oturum 02, Hakem R1).

Gün klasörlerindeki `golge.csv` dosyalarını (TavanRobot v1.20+) okur, `pozisyonlar.csv` ile pozisyon kimliği (`id`)
üzerinden birleştirir ve gölge kural başına özet verir:

  tetik            TETIK satırı (pozisyon/kural başına ilk tetik; HAZIRLIK gün başına)
  yetisir_1        tetik anında yetisir = 1 olanların oranı (ERIME_*, IPTAL_*)
  kilitli_1800     18:00'de kilit hâlâ sürüyordu (SONUC_1800 "kilitli"): erime/iptal için "yanlış alarm" adayı
  sonuclu          TL farkı hesaplanabilen tetik (aynı gün SONUC satırı ya da pozisyonlar.csv'de çıkış fiyatı, D+1 dahil)
  kazanc_tl        "gölge kural açık olsaydı" TL farkı, maliyetsiz. POZİTİF = kural kazandırırdı.
                   ERIME_*: (gölge fiyat − gerçek çıkış) × gölge lot (robotun fark_tl'si ile aynı işaret)
                   IPTAL_*: −(gerçek çıkış − tavan) × (iptal olsaydı alınmayacak lot)  (robotun fark_tl'sinin tersi)
                   giriş engelleyen kurallar (MIN_KILIT/KUYRUK_ACILIS "girilmezdi", GIRIS_FRENI, VERI_DONUK,
                   UYUM_EMIR_ANI, HAZIRLIK): −(çıkış × dolan − tutar)
  kazanc_yetisir1  aynı toplam, yalnız yetisir = 1 tetikler
  en_buyuk         mutlak değeri en büyük tek katkı ve toplamdaki payı (|en büyük| / Σ|katkı|)

SATILAMAZ (K2.4) bir kural değil, etikettir: etiketli satış sayısı ve bu pozisyonların toplam sonucu ("üst sınır")
gösterilir.

Kullanım:
  python3 robot/golge_degerlendir.py                       # /mnt/project-files/robot/canli/
  python3 robot/golge_degerlendir.py KLASOR [--pozisyonlar DOSYA] [--detay detay.csv] [--bas 2026-12-11] [--son ...]

`pozisyonlar.csv`: --pozisyonlar verilmezse KLASOR/pozisyonlar.csv ve gün klasörlerindeki kopyalar okunur; aynı kimlik
için en son gün klasöründeki satır kullanılır (kapanmış satır açık satıra tercih edilir).
"""
import argparse
import csv
import os
import re
import sys

VARSAYILAN = "/mnt/project-files/robot/canli/"
GUN_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
GIRIS_KURALLARI = {"GIRIS_FRENI", "VERI_DONUK", "UYUM_EMIR_ANI"}
D1_ACILIS = {}   # (gun, sembol) -> ertesi işlem gününün açılışı (puanlar.csv); KUYRUK_ALT için
KURAL_SIRASI = ["ERIME_BASKI", "ERIME_ERIME", "IPTAL_BITIS", "IPTAL_BASKI", "MIN_KILIT", "KUYRUK_ACILIS", "KUYRUK_ALT",
                "GIRIS_FRENI", "VERI_DONUK", "UYUM_EMIR_ANI", "HAZIRLIK", "SATILAMAZ"]


def sayi(s):
    try:
        return float(s) if s not in (None, "") else None
    except ValueError:
        return None


def oku_csv(yol):
    with open(yol, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def gun_klasorleri(kok, bas=None, son=None):
    gunler = []
    for ad in sorted(os.listdir(kok)):
        if GUN_RE.match(ad) and os.path.isdir(os.path.join(kok, ad)):
            if (bas and ad < bas) or (son and ad > son):
                continue
            gunler.append(ad)
    return gunler


def pozisyonlari_oku(kok, gunler, dosya=None):
    """id -> pozisyon satırı. Sonraki kaynak öncekini ezer; kapanmış satır açık satırla ezilmez."""
    kaynaklar = [dosya] if dosya else [os.path.join(kok, g, "pozisyonlar.csv") for g in gunler] + [os.path.join(kok, "pozisyonlar.csv")]
    poz = {}
    for y in kaynaklar:
        if not y or not os.path.exists(y):
            continue
        try:
            satirlar = oku_csv(y)
        except (OSError, csv.Error) as e:
            print(f"uyarı: {y} okunamadı: {e}", file=sys.stderr)
            continue
        for r in satirlar:
            i = (r.get("id") or "").strip()
            if not i:
                continue
            eski = poz.get(i)
            if eski and eski.get("durum") == "kapandi" and r.get("durum") != "kapandi":
                continue
            poz[i] = r
    return poz


def poz_sonuc(p):
    """Pozisyonun maliyetsiz TL sonucu (çıkış × dolan − tutar); kapanmamışsa None."""
    if not p or p.get("durum") != "kapandi":
        return None
    cf, dolan, tutar = sayi(p.get("cikis_fiyat")), sayi(p.get("dolan")), sayi(p.get("tutar"))
    if cf is None or dolan is None or tutar is None:
        return None
    return cf * dolan - tutar


def degerlendir(golge, poz):
    """golge: [(gun, satır)] -> tetik kayıtları listesi."""
    tetik = {}          # (gun, id, kural) -> kayıt
    sira = []
    for gun, r in golge:
        kural, olay, i = r.get("kural", ""), r.get("olay", ""), r.get("id", "")
        anahtar = (gun, i if i else (r.get("sembol") or "-"), kural)
        k = tetik.get(anahtar)
        if olay == "TETIK" and k is None:
            k = {"gun": gun, "id": i, "kural": kural, "sembol": r.get("sembol", ""), "zaman": r.get("zaman", ""),
                 "yetisir": r.get("yetisir", ""), "golge_fiyat": sayi(r.get("golge_fiyat")), "golge_lot": sayi(r.get("golge_lot")),
                 "tavan": sayi(r.get("tavan")), "aciklama": r.get("aciklama", ""), "kilitli_1800": None, "sonuc_fark": None,
                 "ab_lot": None, "girilmezdi": None}
            if kural in ("MIN_KILIT", "KUYRUK_ACILIS") and "girilmezdi" in k["aciklama"] and "kilit bitmisti" in k["aciklama"]:
                k["girilmezdi"] = True
            if kural in ("MIN_KILIT",) and "engellemezdi" in k["aciklama"]:
                k["girilmezdi"] = False
            tetik[anahtar] = k
            sira.append(anahtar)
            continue
        if k is None:
            continue
        a = r.get("aciklama", "")
        if olay == "SONUC_1800":
            k["kilitli_1800"] = a.startswith("18:00 kilitli:") or a.endswith("18:00 kilitli")
            if kural == "KUYRUK_ALT":
                k["son_1800"] = sayi(r.get("gercek_fiyat"))
            if kural.startswith("IPTAL_"):
                k["ab_lot"] = sayi(r.get("golge_lot"))
        elif olay == "ARA" and kural in ("MIN_KILIT", "KUYRUK_ACILIS"):
            k["girilmezdi"] = "girilmezdi" in a
        elif olay == "SONUC":
            k["sonuc_fark"] = sayi(r.get("fark_tl"))
            k["sonuc_gercek"] = sayi(r.get("gercek_fiyat"))
            if kural.startswith("IPTAL_"):
                k["ab_lot"] = sayi(r.get("golge_lot"))

    kayitlar = []
    for anahtar in sira:
        k = tetik[anahtar]
        kural = k["kural"]
        p = poz.get(k["id"]) if k["id"] else None
        cikis = sayi(p.get("cikis_fiyat")) if p and p.get("durum") == "kapandi" else None
        kazanc, kaynak = None, ""
        if kural.startswith("ERIME_"):
            if k["sonuc_fark"] is not None:
                kazanc, kaynak = k["sonuc_fark"], "ayni_gun"
            elif cikis is not None and k["golge_fiyat"] is not None and k["golge_lot"] is not None:
                kazanc, kaynak = (k["golge_fiyat"] - cikis) * k["golge_lot"], "pozisyonlar"
        elif kural.startswith("IPTAL_"):
            if k["sonuc_fark"] is not None:
                kazanc, kaynak = -k["sonuc_fark"], "ayni_gun"
            elif cikis is not None and k["ab_lot"] is not None:
                tavan = sayi(p.get("tavan")) if p else None
                if tavan is not None:
                    kazanc, kaynak = -(cikis - tavan) * k["ab_lot"], "pozisyonlar"
        elif kural in ("MIN_KILIT", "KUYRUK_ACILIS"):
            if k["girilmezdi"]:
                if k["sonuc_fark"] is not None:
                    kazanc, kaynak = k["sonuc_fark"], "ayni_gun"
                else:
                    s = poz_sonuc(p)
                    if s is not None:
                        kazanc, kaynak = -s, "pozisyonlar"
        elif kural in GIRIS_KURALLARI:
            s = poz_sonuc(p)
            if s is not None:
                kazanc, kaynak = -s, "pozisyonlar"
        elif kural == "HAZIRLIK":
            gunluk = [poz_sonuc(q) for q in poz.values() if q.get("tarih") == k["gun"]]
            if gunluk and all(s is not None for s in gunluk):
                kazanc, kaynak = -sum(gunluk), "pozisyonlar (gün)"
        elif kural == "KUYRUK_ALT":
            # v1.31: kural açık olsaydı tavandan tam dolum varsayımıyla (iyimser): 18:00 kilitliyse ertesi açılış, değilse 18:00 son fiyatı
            t, lot = k["tavan"], k["golge_lot"]
            if t is not None and lot:
                if k["kilitli_1800"] is True and (k["gun"], k["sembol"]) in D1_ACILIS:
                    kazanc, kaynak = (D1_ACILIS[(k["gun"], k["sembol"])] - t) * lot, "ertesi açılış (tam dolum)"
                elif k["kilitli_1800"] is False and k.get("son_1800") is not None:
                    kazanc, kaynak = (k["son_1800"] - t) * lot, "18:00 son fiyat (tam dolum)"
        elif kural == "SATILAMAZ":
            s = poz_sonuc(p)
            if s is not None:
                kazanc, kaynak = s, "etiketli satış sonucu"   # kural değil: pozisyonun sonucu ("üst sınır")
        k["kazanc"], k["kaynak"] = kazanc, kaynak
        kayitlar.append(k)
    return kayitlar


def tl(v):
    return "-" if v is None else f"{v:,.0f}".replace(",", ".")


def ozet(kayitlar):
    kurallar = sorted({k["kural"] for k in kayitlar}, key=lambda x: (KURAL_SIRASI.index(x) if x in KURAL_SIRASI else 99, x))
    satirlar = []
    for kural in kurallar:
        ks = [k for k in kayitlar if k["kural"] == kural]
        yet = [k for k in ks if k["yetisir"] in ("0", "1")]
        y1 = [k for k in yet if k["yetisir"] == "1"]
        kil = [k for k in ks if k["kilitli_1800"] is not None]
        sonuclu = [k for k in ks if k["kazanc"] is not None]
        top = sum(k["kazanc"] for k in sonuclu)
        top_y1 = sum(k["kazanc"] for k in sonuclu if k["yetisir"] == "1")
        en = max(sonuclu, key=lambda k: abs(k["kazanc"]), default=None)
        mutlak = sum(abs(k["kazanc"]) for k in sonuclu)
        satirlar.append({
            "kural": kural, "tetik": len(ks),
            "yetisir_1": f"{len(y1)}/{len(yet)}" if yet else "-",
            "kilitli_1800": f"{sum(1 for k in kil if k['kilitli_1800'])}/{len(kil)}" if kil else "-",
            "sonuclu": len(sonuclu), "kazanc_tl": tl(top) if sonuclu else "-",
            "kazanc_yetisir1": tl(top_y1) if y1 and sonuclu else "-",
            "en_buyuk": (f"{tl(en['kazanc'])} ({en['id'] or en['gun']}, %{abs(en['kazanc']) / mutlak * 100:.0f})" if en and mutlak > 0 else "-"),
        })
    return satirlar


def yazdir(satirlar, gunler, n_golge, n_poz):
    print(f"Gölge değerlendirmesi: {len(gunler)} gün ({gunler[0] if gunler else '-'} .. {gunler[-1] if gunler else '-'}), "
          f"{n_golge} golge.csv satırı, {n_poz} pozisyon")
    print("kazanc_tl: gölge kural açık olsaydı TL farkı (maliyetsiz, pozitif = kural kazandırırdı; SATILAMAZ satırında "
          "etiketli satışların gerçek sonucu)\n")
    kol = ["kural", "tetik", "yetisir_1", "kilitli_1800", "sonuclu", "kazanc_tl", "kazanc_yetisir1", "en_buyuk"]
    gen = {c: max(len(c), *(len(str(s[c])) for s in satirlar)) if satirlar else len(c) for c in kol}
    print("  ".join(c.ljust(gen[c]) for c in kol))
    print("  ".join("-" * gen[c] for c in kol))
    for s in satirlar:
        print("  ".join(str(s[c]).ljust(gen[c]) for c in kol))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("klasor", nargs="?", default=VARSAYILAN, help="gün klasörlerinin bulunduğu klasör")
    ap.add_argument("--pozisyonlar", help="pozisyonlar.csv (varsayılan: klasör ve gün klasörlerindeki kopyalar)")
    ap.add_argument("--detay", help="tetik başına ayrıntı CSV'si yazılacak dosya")
    ap.add_argument("--bas", help="ilk gün (yyyy-mm-dd)")
    ap.add_argument("--son", help="son gün (yyyy-mm-dd)")
    a = ap.parse_args()

    if not os.path.isdir(a.klasor):
        sys.exit(f"klasör yok: {a.klasor}")
    gunler = gun_klasorleri(a.klasor, a.bas, a.son)
    golge, golge_gun = [], []
    for g in gunler:
        y = os.path.join(a.klasor, g, "golge.csv")
        if os.path.exists(y):
            golge.extend((g, r) for r in oku_csv(y))
            golge_gun.append(g)
    poz = pozisyonlari_oku(a.klasor, gun_klasorleri(a.klasor), a.pozisyonlar)
    if not golge:
        print(f"golge.csv bulunamadı ({len(gunler)} gün klasörü; robot v1.20+ gerekir).")
        return
    tum = gun_klasorleri(a.klasor)
    for g0, g1 in zip(tum, tum[1:]):
        y = os.path.join(a.klasor, g1, "puanlar.csv")
        if os.path.exists(y):
            for r in oku_csv(y):
                v = sayi(r.get("acilis"))
                if v:
                    D1_ACILIS[(g0, r.get("sembol", ""))] = v
    kayitlar = degerlendir(golge, poz)
    eksik = sorted({k["id"] for k in kayitlar if k["id"] and k["id"] not in poz})
    yazdir(ozet(kayitlar), golge_gun, len(golge), len(poz))
    if eksik:
        print(f"\nuyarı: pozisyonlar.csv'de bulunamayan {len(eksik)} kimlik: {' '.join(eksik[:10])}{' ...' if len(eksik) > 10 else ''}")
    acik = [k for k in kayitlar if k["kazanc"] is None and k["kural"] not in ("SATILAMAZ",)]
    if acik:
        print(f"not: {len(acik)} tetiğin sonucu henüz yok (pozisyon açık, kural engellemezdi ya da 18:00 bilgisi eksik).")
    if a.detay:
        alanlar = ["gun", "id", "sembol", "kural", "zaman", "yetisir", "golge_fiyat", "golge_lot", "ab_lot", "kilitli_1800",
                   "girilmezdi", "kazanc", "kaynak", "aciklama"]
        with open(a.detay, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=alanlar, delimiter=";", extrasaction="ignore")
            w.writeheader()
            for k in kayitlar:
                w.writerow(k)
        print(f"ayrıntı: {a.detay}")


if __name__ == "__main__":
    main()
