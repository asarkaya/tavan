"""Tavan giriş/çıkış kurallarını kayıt verisi üzerinde deneyen strateji katmanı (emir GÖNDERMEZ).

Soru: "Tavana kilitlenmeden önce (erken) ya da kilit anında girseydik, kilit bozulmaya başlayınca
hangi kuralla çıksaydık ne olurdu?"

Kullanım:
  python kayit/strateji.py C:\\TavanData\\2026-12-02 [--ertesi C:\\TavanData\\2026-12-03] [--izgara]

Girdi: TavanKayit çıktıları (derinlik.csv, islem_akisi.jsonl). Derinlik yalnız tavana %5'ten yakın
hisseler için kaydedildiğinden evren = o gün tavana yaklaşan hisseler (kilitlenmeyenler dahil;
erken giriş kurallarının yanlış alarmları bu sayede ölçülür).

Sinyaller (her derinlik görüntüsünde, yalnız o ana kadar bilinen veriyle):
  uzaklik_yuzde   son işlem fiyatının tavana uzaklığı
  hiz_yuzde       son W saniyedeki fiyat artışı (tavanın yüzdesi olarak)
  duvar_tl        tavana kadar satış kademelerindeki toplam TL (süpürülmesi gereken satış duvarı)
  alici_tl        son W saniyede alıcı yönlü (BidAsk=1) işlem tutarı
  erime_yuzde     kilitliyken tavandaki alış lotunun kilit içi zirvesine göre azalması
  satis_baskisi   son W saniyede tavandan satıcı yönlü (BidAsk=2) işlem adedi / tavandaki alış lotu

Giriş kuralları (--giris):
  kilit  kilit en az --min-kilit-sn sürünce tavandan alış emri, kuyruğun sonuna girer.
  erken  kilit yokken uzaklik <= --u, hiz >= --h, duvar_tl <= --duvar, alici_tl >= --alici olunca
         tavandan alış emri: bir sonraki görüntüdeki satış kademelerini tavana kadar süpürür,
         kalan kısım tavandaki alışların arkasına kuyruğa girer.
Çıkış kuralları (virgülle birleştirilebilir, --cikis):
  bozulma  kilitliyken kilit bozulursa (satış tarafı açıldı) piyasa satışı (alış kademelerine).
  erime    kilitliyken erime_yuzde >= --erime olursa tavandan sat (alışlar hâlâ tavanda).
  baski    kilitliyken satis_baskisi >= --baski olursa tavandan sat.
  stop     erken girişte kilit oluşmadan fiyat ort. maliyetin --stop yüzde altına inerse sat.
  zaman    erken girişte --zaman-sn içinde kilit oluşmazsa sat.
  yok      gün sonuna kadar tut.
Kuyruktaki dolmamış emir, bir çıkış sinyali gelince iptal edilir (--iptal-yok ile kapatılır).

Gecikme: sinyal görüntü j'de oluşur, emir j+1 görüntüsündeki defter ve o aradaki işlemlerle işlenir.
Kuyruk: fiyat-zaman önceliği; tavandan satıcı yönlü işlemler önce önümüzdekileri tüketir; tavandaki
lot işlemden fazla azalırsa fark iptal sayılır ve kuyruğa orantılı dağıtılır. Emir dururken en iyi alış
tavanın altına inerse kalan emir dolmuş sayılır (kilit bozulurken dolum).
Değerleme: açık kalan pozisyon ertesi gün açılışından (--ertesi), yoksa günün kapanışından.
"""
from __future__ import annotations

import argparse
import itertools
import json
from dataclasses import dataclass, asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd

import veri

EPS = 1e-9
GECIKME_MAKS = np.timedelta64(1000, "ms")


# ---------------------------------------------------------------- veri hazırlama

def oku_tick(klasor: Path, pc_tz: str = veri.PC_SAAT_DILIMI) -> pd.DataFrame:
    """islem_akisi.jsonl -> zaman (robotun gördüğü an, İstanbul), sembol, fiyat, adet, yon, alan, satan.
    yon: 1 alıcı yönlü, 2 satıcı yönlü, 0 seans/eşleşme."""
    yol = Path(klasor) / "islem_akisi.jsonl"
    satir = []
    if yol.exists():
        with open(yol, encoding="utf-8", errors="replace") as f:
            for s in f:
                try:
                    o = json.loads(s)
                except ValueError:
                    continue
                d = o.get("d") or {}
                t = d.get("Transaction") or {}
                if not t or d.get("IsRefresh"):
                    continue
                satir.append((o.get("t"), t.get("SymbolName"), t.get("TransactionPrice"), t.get("TransactionSize"),
                              t.get("BidAsk"), (d.get("Buyer") or {}).get("Name"), (d.get("Seller") or {}).get("Name")))
    k = pd.DataFrame(satir, columns=["zaman", "sembol", "fiyat", "adet", "yon", "alan", "satan"])
    if k.empty:
        return k
    k["zaman"] = veri._istanbul(k["zaman"], pc_tz)
    k = k.dropna(subset=["zaman", "fiyat"])
    k["adet"] = k["adet"].fillna(0).astype(float)
    k["yon"] = k["yon"].fillna(0).astype(int)
    return k.sort_values(["sembol", "zaman"]).reset_index(drop=True)


@dataclass
class Hisse:
    sembol: str
    tavan: float
    zaman: np.ndarray        # görüntü zamanları (datetime64)
    kilit: np.ndarray
    alis_fiyat: np.ndarray
    alis_lot: np.ndarray
    alis_emir: np.ndarray
    bids: list               # her görüntü için [(fiyat, lot), ...] en iyiden
    asks: list
    t_zaman: np.ndarray      # tick zamanları
    t_fiyat: np.ndarray
    t_adet: np.ndarray
    t_yon: np.ndarray
    kapanis: float


DEFTER_KADEME = 25   # süpürme/satış için tutulan kademe sayısı (satış derin kademelere inebiliyor, kesme)


def oku_derinlik_defter(klasor: Path, pc_tz: str, chunksize: int = 2_000_000, semboller=None) -> pd.DataFrame:
    """Derinliği parça parça okur, her iki tarafın ilk DEFTER_KADEME kademesini ve alış tarafının
    toplam lotunu (toplam_alis_lot) tutar. veri.oku_derinlik yalnız 1. kademeyi tuttuğu için ayrı."""
    parcalar, toplamlar = [], []
    for yol in veri.derinlik_dosyalari(klasor):
        for d in pd.read_csv(yol, sep=";", dtype=str, on_bad_lines="skip", chunksize=chunksize):
            d = d[d["zaman"] != "zaman"]
            if semboller is not None:
                d = d[d.sembol.isin(semboller)]
            veri._sayi(d, ["kademe", "fiyat", "lot", "emir"])
            toplamlar.append(d[d.taraf == "A"].groupby(["zaman", "sembol"])["lot"].sum())
            d = d[d.kademe <= DEFTER_KADEME].astype({"sembol": "category", "taraf": "category"})
            parcalar.append(d.astype({"lot": "float32", "emir": "float32", "kademe": "int8"}))
    if not parcalar:
        return pd.DataFrame(columns=["zaman", "sembol", "taraf", "kademe", "fiyat", "lot", "emir", "toplam_alis_lot"])
    d = pd.concat(parcalar, ignore_index=True)
    d["sembol"] = d["sembol"].astype(str)
    d["taraf"] = d["taraf"].astype(str)
    top = pd.concat(toplamlar).groupby(level=[0, 1]).sum().rename("toplam_alis_lot").reset_index()
    d = d.merge(top, on=["zaman", "sembol"], how="left")
    d["zaman"] = veri._istanbul(d["zaman"], pc_tz)
    return d.dropna(subset=["zaman", "fiyat"])


def hazirla(klasor: Path, pc_tz: str, semboller=None) -> list[Hisse]:
    """semboller: yalnız bu hisseler (tam gün çok bellek tutuyorsa gruplar halinde hazırlamak için)."""
    d = oku_derinlik_defter(klasor, pc_tz, semboller=semboller)
    isl = veri.oku_islem(klasor, pc_tz)
    k = oku_tick(klasor, pc_tz)
    tavanlar = veri.tavan_fiyatlari(d, isl)
    g = veri.seans_ici(veri.anlik_goruntuler(d, tavanlar))
    d = veri.seans_ici(d)
    hisseler = []
    for sembol, x in g.groupby("sembol"):
        if sembol not in tavanlar:
            continue
        tv = tavanlar[sembol]
        ds = d[d.sembol == sembol].sort_values(["zaman", "taraf", "kademe"])
        defter = {}
        zs = ds.zaman.to_numpy()
        tr = ds.taraf.to_numpy()
        fl = list(zip(ds.fiyat.to_numpy(float), ds.lot.to_numpy(float)))
        if len(zs):
            sinir = np.flatnonzero(zs[1:] != zs[:-1]) + 1
            for b, e in zip(np.r_[0, sinir], np.r_[sinir, len(zs)]):
                defter[pd.Timestamp(zs[b])] = ([fl[i] for i in range(b, e) if tr[i] == "A"],
                                               [fl[i] for i in range(b, e) if tr[i] == "S"])
        ks = k[k.sembol == sembol] if not k.empty else k
        kapanis = float(ks.fiyat.iloc[-1]) if not ks.empty else float("nan")
        ks = veri.seans_ici(ks) if not ks.empty else ks
        hisseler.append(Hisse(
            sembol, tv, x.zaman.to_numpy(), x.kilit.to_numpy(bool), x.alis_fiyat.to_numpy(float),
            x.alis_lot.to_numpy(float), x.alis_emir.fillna(0).to_numpy(float),
            [defter.get(z, ([], []))[0] for z in x.zaman], [defter.get(z, ([], []))[1] for z in x.zaman],
            ks.zaman.to_numpy() if not ks.empty else np.array([], "datetime64[ns]"),
            ks.fiyat.to_numpy(float) if not ks.empty else np.array([]),
            ks.adet.to_numpy(float) if not ks.empty else np.array([]),
            ks.yon.to_numpy(int) if not ks.empty else np.array([], int),
            kapanis))
    return hisseler


def ertesi_acilis(klasor: Path | None, pc_tz: str, csv: Path | None = None) -> dict:
    """Ertesi gün açılış fiyatları: önce --acilis-csv (sembol,fiyat), sonra ertesi gün kaydı."""
    acilis = {}
    if csv:
        c = pd.read_csv(csv)
        acilis.update(dict(zip(c.sembol, c.fiyat.astype(float))))
    if not klasor:
        return acilis
    k = oku_tick(klasor, pc_tz)
    if k.empty:
        return {}
    k = k[k.zaman.dt.strftime("%H:%M") >= "10:00"]
    for sembol, f in k.groupby("sembol").fiyat.first().items():
        acilis.setdefault(sembol, float(f))
    return acilis


# ---------------------------------------------------------------- kurallar

@dataclass
class Kural:
    ad: str = ""
    giris: str = "kilit"          # kilit | erken
    min_kilit_sn: float = 0.0
    min_tavan_tl: float = 0.0
    u: float = 2.0                # erken: tavana en fazla bu yüzde uzaklık
    h: float = 0.5                # erken: son W sn'de en az bu kadar yüzde artış
    duvar: float = 1_000_000.0      # erken: tavana kadar satış duvarı en fazla bu TL
    alici: float = 0.0              # erken: son W sn'de en az bu TL alıcı yönlü işlem
    w_sn: float = 30.0
    son_giris: str = "17:30"
    cikis: str = "yok"            # virgüllü: bozulma,erime,baski,stop,zaman
    erime: float = 30.0             # yüzde
    baski: float = 0.3            # oran
    stop: float = 2.0             # yüzde
    zaman_sn: float = 120.0
    iptal: bool = True
    duvar_mod: str = "tl"         # erken: satış duvarı eşiği "tl" (sabit TL, --duvar), "hacim" (20 günlük ort.
                                  # günlük hacmin binde --duvar-oran'ı) ya da "sure" (son W sn alıcı akışıyla
                                  # en fazla --supurme-sn saniyede süpürülebilir)
    duvar_oran: float = 5.0       # binde, duvar_mod=hacim
    supurme_sn: float = 60.0      # saniye, duvar_mod=sure
    min_puan: float = 0.0         # 'tavan tutar mı' puanı filtresi (kilit: puan_degme, erken: puan_yak1)
    tutar: float = 50_000
    komisyon: float = 0.0005


def _tick_aralik(h: Hisse, bas, son):
    i0 = h.t_zaman.searchsorted(bas, side="right")
    i1 = h.t_zaman.searchsorted(son, side="right")
    return slice(i0, i1)


def _son_fiyat(h: Hisse, t):
    i = h.t_zaman.searchsorted(t, side="right")
    return h.t_fiyat[i - 1] if i > 0 else np.nan


def _sat(defter_alis, lot):
    """Alış kademelerine piyasa satışı: (dolan lot, ort. fiyat)."""
    kalan, tutar = lot, 0.0
    for p, l in defter_alis:
        al = min(kalan, l)
        tutar += al * p
        kalan -= al
        if kalan <= 0:
            break
    dolan = lot - kalan
    return dolan, (tutar / dolan if dolan > 0 else np.nan)


def erken_ozellik(h: Hisse, w_sn: float) -> dict:
    """Her görüntü için erken giriş sinyalleri (vektörel, hisse başına bir kez hesaplanıp saklanır)."""
    anahtar = ("_oz", w_sn)
    if anahtar in h.__dict__:
        return h.__dict__[anahtar]
    w = np.timedelta64(int(w_sn * 1000), "ms")
    n = len(h.zaman)
    if len(h.t_zaman) == 0:
        oz = {"uz": np.full(n, np.nan), "hiz": np.full(n, np.nan), "duvar": np.zeros(n), "alici": np.zeros(n)}
    else:
        i_son = h.t_zaman.searchsorted(h.zaman, side="right") - 1
        i_once = h.t_zaman.searchsorted(h.zaman - w, side="right") - 1
        son = np.where(i_son >= 0, h.t_fiyat[np.maximum(i_son, 0)], np.nan)
        once = np.where(i_once >= 0, h.t_fiyat[np.maximum(i_once, 0)], np.nan)
        kum = np.r_[0.0, np.cumsum(np.where(h.t_yon == 1, h.t_fiyat * h.t_adet, 0.0))]
        oz = {"uz": (h.tavan - son) / h.tavan * 100, "hiz": (son - once) / h.tavan * 100,
              "duvar": np.array([sum(p * l for p, l in a if p <= h.tavan + EPS) for a in h.asks]),
              "alici": kum[i_son + 1] - kum[i_once + 1]}
    oz["hm"] = np.array([pd.Timestamp(t).strftime("%H:%M") for t in h.zaman])
    h.__dict__[anahtar] = oz
    return oz


def calistir(h: Hisse, k: Kural, acilis: float | None, puan: dict | None = None) -> dict | None:
    hacim20 = (puan or {}).get("hacim20_tl")
    if k.giris == "erken" and k.duvar_mod == "hacim" and not (hacim20 and np.isfinite(hacim20)):
        return None
    if k.min_puan > 0:
        p = (puan or {}).get("puan_degme" if k.giris == "kilit" else "puan_yak1")
        if p is None or not np.isfinite(p) or p < k.min_puan:
            return None
    cik = set(k.cikis.split(","))
    w = np.timedelta64(int(k.w_sn * 1000), "ms")
    lot = int(k.tutar // h.tavan)
    if lot <= 0:
        return None
    tv = h.tavan
    n = len(h.zaman)

    durum = "bekle"           # bekle -> kuyruk/poz -> bitti
    emir_kalan = 0.0          # kuyruktaki dolmamış lot
    onumuzde = 0.0
    poz, maliyet = 0.0, 0.0   # eldeki lot, toplam alış tutarı
    satis_tutar, satilan = 0.0, 0.0
    giris_t = cikis_t = None
    cikis_neden = ""
    kilit_bas = None
    zirve_lot = 0.0
    kilitlendi_mi = False     # girişten sonra kilit gördü mü
    bekleyen = None           # (eylem, neden) bir sonraki görüntüde uygulanacak
    olaylar = []
    g_ozellik = {}            # giriş anındaki sinyal değerleri (analiz için)

    def doldur(adet_tavanda_satici, t):
        nonlocal onumuzde, emir_kalan, poz, maliyet
        if emir_kalan <= 0 or adet_tavanda_satici <= 0:
            return
        tuk = min(onumuzde, adet_tavanda_satici)
        onumuzde -= tuk
        kalan = adet_tavanda_satici - tuk
        al = min(emir_kalan, kalan)
        if al > 0:
            emir_kalan -= al
            poz += al
            maliyet += al * tv
            olaylar.append(f"{_hm(t)} kuyruktan {int(al)} lot doldu")

    j_bas = 0
    if k.giris == "erken":
        oz = erken_ozellik(h, k.w_sn)
        if k.duvar_mod == "hacim":
            duvar_ok = oz["duvar"] <= k.duvar_oran / 1000 * hacim20
        elif k.duvar_mod == "sure":
            duvar_ok = oz["duvar"] <= k.supurme_sn * oz["alici"] / k.w_sn
        else:
            duvar_ok = oz["duvar"] <= k.duvar
        with np.errstate(invalid="ignore"):
            aday = (~h.kilit & (oz["hm"] < k.son_giris) & (oz["uz"] <= k.u) & (oz["hiz"] >= k.h)
                    & duvar_ok & (oz["alici"] >= k.alici))
        ilk = np.flatnonzero(aday)
        if len(ilk) == 0:
            return None
        j_bas = int(ilk[0])
    for j in range(j_bas, n):
        t = h.zaman[j]
        kilit = bool(h.kilit[j])
        alis_tavanda = abs(h.alis_fiyat[j] - tv) < EPS
        # kilit içi zirve lot takibi
        if kilit:
            if kilit_bas is None:
                kilit_bas, zirve_lot = t, h.alis_lot[j]
            zirve_lot = max(zirve_lot, h.alis_lot[j])
        else:
            kilit_bas, zirve_lot = None, 0.0

        # önceki görüntüden bu yana işlemler: kuyruk ilerlemesi + iptaller
        if j > 0 and emir_kalan > 0:
            sl = _tick_aralik(h, h.zaman[j - 1], t)
            tavan_satici = float(h.t_adet[sl][(np.abs(h.t_fiyat[sl] - tv) < EPS) & (h.t_yon[sl] != 1)].sum())
            doldur(tavan_satici, t)
            if alis_tavanda and abs(h.alis_fiyat[j - 1] - tv) < EPS and h.alis_lot[j - 1] > 0:
                iptal_lot = h.alis_lot[j - 1] - h.alis_lot[j] - tavan_satici
                if iptal_lot > 0:
                    onumuzde = max(0.0, onumuzde - iptal_lot * min(1.0, onumuzde / h.alis_lot[j - 1]))
            if not alis_tavanda and emir_kalan > 0:
                # en iyi alış tavanın altına indi: duran emrimiz önce dolmuş olmalı
                poz += emir_kalan
                maliyet += emir_kalan * tv
                olaylar.append(f"{_hm(t)} kilit bozulurken kalan {int(emir_kalan)} lot doldu")
                emir_kalan = 0.0

        # zaman aşımı görüntüler arasındaki boşlukta dolduysa (robot zamanlayıcıyla bakar)
        if (durum == "aktif" and bekleyen is None and "zaman" in cik and not kilitlendi_mi and poz > 0
                and (t - giris_t) / np.timedelta64(1, "s") >= k.zaman_sn
                and (h.zaman[j - 1] - giris_t) / np.timedelta64(1, "s") < k.zaman_sn):
            bekleyen = ("sat", "zaman")

        # bekleyen eylemi uygula. Gecikme: bir sonraki görüntü (~0,5 sn). Defter yalnız değişince
        # kaydedildiği için sonraki görüntü 1 sn'den geç geldiyse defter o arada değişmemiştir:
        # emir sinyal anındaki defterle, sinyalden 0,5 sn sonra işlenir.
        if bekleyen is not None:
            eylem, neden = bekleyen
            bekleyen = None
            jj = j if (t - h.zaman[j - 1]) <= GECIKME_MAKS else j - 1
            te = t if jj == j else h.zaman[j - 1] + np.timedelta64(500, "ms")
            tavanda_jj = abs(h.alis_fiyat[jj] - tv) < EPS
            if neden == "zaman" and jj == j - 1:
                te = max(te, giris_t + np.timedelta64(int(k.zaman_sn * 1000), "ms"))
            if eylem == "al_kuyruk":
                emir_kalan, onumuzde = float(lot), float(h.alis_lot[jj]) if tavanda_jj else 0.0
                g_ozellik.update(onumuzde_lot=int(onumuzde), sinyal=_hm(t))
                giris_t, durum = te, "aktif"
                olaylar.append(f"{_hm(te)} tavandan alış emri, önde {int(onumuzde)} lot")
            elif eylem == "al_supur":
                kalan, tutar = float(lot), 0.0
                for p, l in h.asks[jj]:
                    if p > tv + EPS or kalan <= 0:
                        break
                    al = min(kalan, l)
                    tutar += al * p
                    kalan -= al
                poz, maliyet = lot - kalan, tutar
                emir_kalan = kalan
                onumuzde = float(h.alis_lot[jj]) if tavanda_jj else 0.0
                giris_t, durum = te, "aktif"
                olaylar.append(f"{_hm(te)} erken alış: {int(poz)} lot süpürüldü"
                               + (f", {int(kalan)} lot kuyrukta (önde {int(onumuzde)})" if kalan > 0 else ""))
            elif eylem == "sat":
                if k.iptal and emir_kalan > 0:
                    olaylar.append(f"{_hm(te)} kuyruktaki {int(emir_kalan)} lot iptal")
                    emir_kalan = 0.0
                if poz > 0:
                    dolan, fiyat = _sat(h.bids[jj], poz)
                    if dolan > 0:
                        satis_tutar += dolan * fiyat
                        satilan += dolan
                        poz -= dolan
                        olaylar.append(f"{_hm(te)} {neden}: {int(dolan)} lot {fiyat:.2f}'dan satıldı")
                if poz <= 0 and emir_kalan <= 0:
                    durum, cikis_t, cikis_neden = "bitti", te, neden
                    break
                bekleyen = ("sat", neden) if poz > 0 else None

        hm = pd.Timestamp(t).strftime("%H:%M")
        # giriş sinyali
        if durum == "bekle" and hm < k.son_giris:
            if k.giris == "kilit" and kilit:
                if (t - kilit_bas) / np.timedelta64(1, "s") >= k.min_kilit_sn and h.alis_lot[j] * tv >= k.min_tavan_tl:
                    bekleyen = ("al_kuyruk", "")
                    durum = "sinyal"
            elif k.giris == "erken" and not kilit:
                son = _son_fiyat(h, t)
                once = _son_fiyat(h, t - w)
                if np.isfinite(son) and np.isfinite(once):
                    uz = (tv - son) / tv * 100
                    hiz = (son - once) / tv * 100
                    duvar = sum(p * l for p, l in h.asks[j] if p <= tv + EPS)
                    sl = _tick_aralik(h, t - w, t)
                    alici = float((h.t_fiyat[sl] * h.t_adet[sl])[h.t_yon[sl] == 1].sum())
                    if k.duvar_mod == "hacim":
                        duvar_ok = duvar <= k.duvar_oran / 1000 * hacim20
                    elif k.duvar_mod == "sure":
                        duvar_ok = duvar <= k.supurme_sn * alici / k.w_sn
                    else:
                        duvar_ok = duvar <= k.duvar
                    if uz <= k.u and hiz >= k.h and duvar_ok and alici >= k.alici:
                        g_ozellik.update(uz=round(uz, 2), hiz=round(hiz, 2), duvar_tl=round(duvar),
                                         alici_tl=round(alici), sinyal=_hm(t))
                        bekleyen = ("al_supur", "")
                        durum = "sinyal"
            continue

        if durum != "aktif" or bekleyen is not None:
            continue
        if kilit:
            kilitlendi_mi = True
        # çıkış sinyalleri
        neden = None
        if kilit:
            if "erime" in cik and zirve_lot > 0 and (1 - h.alis_lot[j] / zirve_lot) * 100 >= k.erime:
                neden = "erime"
            elif "baski" in cik and h.alis_lot[j] > 0:
                sl = _tick_aralik(h, t - w, t)
                ss = float(h.t_adet[sl][(np.abs(h.t_fiyat[sl] - tv) < EPS) & (h.t_yon[sl] == 2)].sum())
                if ss / h.alis_lot[j] >= k.baski:
                    neden = "baski"
        else:
            if "bozulma" in cik and kilitlendi_mi:
                neden = "bozulma"
            elif not kilitlendi_mi and poz > 0:
                ort = maliyet / poz
                son = _son_fiyat(h, t)
                if "stop" in cik and np.isfinite(son) and son <= ort * (1 - k.stop / 100):
                    neden = "stop"
                elif "zaman" in cik and (t - giris_t) / np.timedelta64(1, "s") >= k.zaman_sn:
                    neden = "zaman"
        if neden:
            bekleyen = ("sat", neden)

    if giris_t is None:
        return None
    toplam_alinan = poz + satilan
    # Kapanış özeti: girilen para (alış + alış komisyonu) ve gün sonunda elde olan para
    # (gün içi satışlardan net nakit + açık pozisyonun kapanış fiyatıyla net değeri).
    giris_tl = maliyet * (1 + k.komisyon)
    gun_sonu_tl = (satis_tutar + poz * h.kapanis) * (1 - k.komisyon) if toplam_alinan > 0 else 0.0
    if toplam_alinan <= 0:
        sonuc_tl, getiri = 0.0, None
        degerleme = ""
    else:
        if poz > 0:
            fiyat = acilis if acilis else h.kapanis
            degerleme = "ertesi açılış" if acilis else "gün kapanışı"
            satis_tutar += poz * fiyat
        else:
            degerleme = "gün içi satış"
        brut = satis_tutar - maliyet
        kom = k.komisyon * (satis_tutar + maliyet)
        sonuc_tl = brut - kom
        getiri = sonuc_tl / maliyet * 100
    return {
        "kural": k.ad, "sembol": h.sembol, "tavan": tv, "giris": _hm(giris_t),
        "alinan_lot": int(toplam_alinan), "ort_maliyet": round(maliyet / toplam_alinan, 3) if toplam_alinan else None,
        "gun_ici_satilan": int(satilan), "cikis": _hm(cikis_t) if cikis_t is not None else "",
        "cikis_nedeni": cikis_neden or ("tutuldu" if toplam_alinan else "dolmadı"),
        "degerleme": degerleme, "kapanis": h.kapanis, "kapanista_kilitli": bool(h.kilit[-1]),
        "giris_tl": round(giris_tl, 2), "gun_sonu_tl": round(gun_sonu_tl, 2),
        "son_deger_tl": round(giris_tl + sonuc_tl, 2) if toplam_alinan > 0 else 0.0,
        "sonuc_tl": round(sonuc_tl, 2), "getiri_yuzde": round(getiri, 2) if getiri is not None else None,
        "olaylar": " | ".join(olaylar),
        **{"g_" + a: b for a, b in g_ozellik.items()},
    }


def _hm(t):
    return pd.Timestamp(t).strftime("%H:%M:%S") if t is not None else ""


# ---------------------------------------------------------------- kural setleri

def varsayilan_kurallar(tutar: float) -> list[Kural]:
    b = Kural(tutar=tutar)
    K = []
    for mk in (0, 60):
        for cikis in ("yok", "bozulma", "bozulma,erime", "bozulma,baski", "bozulma,erime,baski"):
            K.append(replace(b, ad=f"kilit{mk}s|{cikis}", giris="kilit", min_kilit_sn=mk, cikis=cikis))
    for u, hz, duvar in itertools.product((1, 2, 3), (0.3, 1.0), (250_000, 1_000_000, 5_000_000)):
        for cikis in ("yok", "bozulma,stop,zaman", "bozulma,erime,stop,zaman", "bozulma,erime,baski,stop,zaman"):
            K.append(replace(b, ad=f"erken u{u} h{hz} d{duvar // 1000:.0f}k|{cikis}", giris="erken",
                             u=u, h=hz, duvar=duvar, cikis=cikis))
        # 3 Aralık: 2 dk zaman kuralı sonradan kilitlenenleri erken sattırdı; 10 dk'lık hali de denenir
        for cikis in ("bozulma,stop,zaman", "bozulma,erime,baski,stop,zaman"):
            K.append(replace(b, ad=f"erken u{u} h{hz} d{duvar // 1000:.0f}k|{cikis}10dk", giris="erken",
                             u=u, h=hz, duvar=duvar, cikis=cikis, zaman_sn=600))
    # 5 Aralık süpürme analizi: duvarı alıcı akışına göre ölçekleyen kural (3 günde en iyi, çapraz doğrulamada değil)
    for u, sn in ((1, 15), (1, 60)):
        K.append(replace(b, ad=f"erken u{u} h0.3 sure{sn}sn|bozulma,stop,zaman10dk", giris="erken", u=u, h=0.3,
                         duvar_mod="sure", supurme_sn=sn, cikis="bozulma,stop,zaman", zaman_sn=600))
    # 'Tavan tutar mı' puanı filtresi (tahmin/ araştırması): filtreli ve filtresiz karşılaştırma için
    temel = {x.ad: x for x in K}
    for ad, esik in (("kilit0s|yok", 0.75), ("kilit0s|bozulma,baski", 0.75),
                     ("erken u1 h0.3 d5000k|yok", 0.60), ("erken u1 h0.3 d5000k|bozulma,stop,zaman", 0.60),
                     ("erken u1 h0.3 d5000k|bozulma,stop,zaman10dk", 0.60),
                     ("erken u1 h0.3 d1000k|bozulma,erime,baski,stop,zaman", 0.60),
                     ("erken u3 h0.3 d5000k|bozulma,stop,zaman10dk", 0.60),
                     ("erken u1 h0.3 sure60sn|bozulma,stop,zaman10dk", 0.60)):
        if ad in temel:
            K.append(replace(temel[ad], ad=f"{ad} P{esik}", min_puan=esik))
    return K


def ozet(sonuc: pd.DataFrame) -> pd.DataFrame:
    if sonuc.empty:
        return sonuc
    sonuc = sonuc.assign(dolan=sonuc.alinan_lot > 0,
                         gece=sonuc.degerleme.isin(["gün kapanışı", "ertesi açılış"]),
                         gun_ici_cikis=sonuc.degerleme == "gün içi satış")
    o = sonuc.groupby("kural", sort=False).agg(
        sinyal=("sembol", "size"), dolan=("dolan", "sum"), gun_ici_cikis=("gun_ici_cikis", "sum"),
        geceye_kalan=("gece", "sum"),
        girilen_tl=("giris_tl", "sum"), gun_sonu_tl=("gun_sonu_tl", "sum"), son_deger_tl=("son_deger_tl", "sum"),
        toplam_tl=("sonuc_tl", "sum"), ort_getiri=("getiri_yuzde", "mean"),
        en_kotu=("getiri_yuzde", "min"), en_iyi=("getiri_yuzde", "max"),
    ).round(2)
    return o.sort_values("toplam_tl", ascending=False)


ONE_CIKAN = {
    "kilit0s|yok": "Kilitte kuyruğa gir, tut",
    "kilit0s|bozulma,baski": "Kilitte kuyruğa gir, bozulma/baskıda sat",
    "erken u1 h0.3 d5000k|yok": "Erken gir (tavana %1), tut",
    "erken u1 h0.3 d5000k|bozulma,stop,zaman": "Erken gir (tavana %1), bozulma/stop/zamanda sat",
    "erken u1 h0.3 d5000k|bozulma,erime,baski,stop,zaman": "Erken gir (tavana %1), tüm çıkış kuralları",
    "erken u1 h0.3 d5000k|bozulma,stop,zaman10dk P0.6": "Erken gir (tavana %1) + puan ≥ 0,60, bozulma/stop/10 dk'da sat",
}


def _tl(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


def kapanis_ozeti(o: pd.DataFrame, acilisli: bool) -> str:
    """Rapora eklenecek kapanış özeti: kural başına girilen para ve gün sonu elde olan para."""
    satir = ["## Kapanış özeti", "",
             "Girilen para: o gün alınan hisselerin tutarı (alış komisyonu dahil). "
             "Gün sonu elde olan: gün içi satışlardan gelen nakit + elde kalan hisselerin kapanış fiyatıyla "
             "değeri (satış komisyonu düşülmüş)." + (" Son sütun geceye kalanları ertesi gün açılışından sayar." if acilisli else ""),
             "",
             "| Kural | Girilen para | Gün sonu elde olan | Fark |" + (" Ertesi açılışla | Fark |" if acilisli else ""),
             "|---|---|---|---|" + ("---|---|" if acilisli else "")]
    for kural, etiket in ONE_CIKAN.items():
        if kural not in o.index:
            continue
        r = o.loc[kural]
        fark = r.gun_sonu_tl - r.girilen_tl
        s = f"| {etiket} | {_tl(r.girilen_tl)} TL | {_tl(r.gun_sonu_tl)} TL | {'+' if fark >= 0 else ''}{_tl(fark)} TL |"
        if acilisli:
            f2 = r.son_deger_tl - r.girilen_tl
            s += f" {_tl(r.son_deger_tl)} TL | {'+' if f2 >= 0 else ''}{_tl(f2)} TL |"
        satir.append(s)
    return "\n".join(satir) + "\n"


def yeniden_degerle(islemler: pd.DataFrame, acilis: dict, komisyon: float = 0.0005) -> pd.DataFrame:
    """Gün kapanışıyla değerlenmiş geceye kalan pozisyonları ertesi açılışla yeniden değerler
    (ızgarayı yeniden çalıştırmadan). Gün içi satış nakdi gun_sonu_tl'den geri çıkarılır."""
    s = islemler.copy()
    m = (s.degerleme == "gün kapanışı") & s.sembol.map(lambda x: x in acilis)
    poz = s.alinan_lot - s.gun_ici_satilan
    nakit = s.gun_sonu_tl / (1 - komisyon) - poz * s.kapanis
    yeni = (nakit + poz * s.sembol.map(acilis).astype(float)) * (1 - komisyon)
    s.loc[m, "son_deger_tl"] = yeni[m].round(2)
    s.loc[m, "sonuc_tl"] = (yeni[m] - s.giris_tl[m]).round(2)
    s.loc[m, "getiri_yuzde"] = (s.sonuc_tl[m] / (s.giris_tl[m] / (1 + komisyon)) * 100).round(2)
    s.loc[m, "degerleme"] = "ertesi açılış"
    return s


def hacim20_oku(gunluk: Path | None, hisseler: list) -> dict:
    """Sembol -> o günden önceki 20 işlem gününün ortalama günlük hacmi (TL), tahmin/gunluk.py çıktısından."""
    if not gunluk or not hisseler:
        return {}
    g = pd.read_parquet(gunluk, columns=["sembol", "tarih", "hacim_tl"])
    tarih = pd.Timestamp(pd.Timestamp(hisseler[0].zaman[0]).date())
    g = g[pd.to_datetime(g.tarih) < tarih].sort_values("tarih")
    return g.groupby("sembol").hacim_tl.apply(lambda x: x.tail(20).mean()).to_dict()


def puan_oku(csv: Path | None, hisseler: list) -> dict:
    """Günün puanları: sembol -> {puan_degme, puan_yak1}. Tarih kayıttaki ilk görüntüden alınır."""
    if not csv or not hisseler:
        return {}
    c = pd.read_csv(csv)
    tarih = str(pd.Timestamp(hisseler[0].zaman[0]).date())
    c = c[c.tarih.astype(str) == tarih]
    return {r.sembol: {"puan_degme": r.puan_degme, "puan_yak1": r.puan_yak1} for r in c.itertuples()}


def main():
    p = argparse.ArgumentParser(description="Tavan giriş/çıkış kuralları simülasyonu")
    p.add_argument("klasor", type=Path)
    p.add_argument("--ertesi", type=Path, help="Ertesi gün kayıt klasörü (açılış fiyatı için)")
    p.add_argument("--acilis-csv", type=Path, help="Ertesi gün açılış fiyatları (sembol,fiyat)")
    p.add_argument("--tutar", type=float, default=50_000)
    p.add_argument("--gunluk", type=Path, help="tahmin/gunluk.py çıktısı (duvar_mod=hacim için günlük hacim)")
    p.add_argument("--puan-csv", type=Path, help="'Tavan tutar mı' puanları (tarih,sembol,puan_degme,puan_yak1)")
    p.add_argument("--yeniden-degerle", type=Path,
                   help="Izgara çalıştırmadan: bu strateji_islemler.csv'yi --acilis-csv ile yeniden değerle")
    p.add_argument("--izgara", action="store_true", help="Varsayılan kural ızgarasının hepsini çalıştır")
    p.add_argument("--cikti", type=Path, help="Çıktı klasörü (varsayılan: gün klasörü)")
    p.add_argument("--pc-tz", default=veri.PC_SAAT_DILIMI)
    for f in Kural.__dataclass_fields__.values():
        if f.name in ("ad", "tutar"):
            continue
        tip = type(f.default)
        if tip is bool:
            p.add_argument("--iptal-yok", dest="iptal", action="store_false")
        else:
            p.add_argument("--" + f.name.replace("_", "-"), type=tip, default=f.default)
    a = p.parse_args()

    if a.yeniden_degerle:
        s = yeniden_degerle(pd.read_csv(a.yeniden_degerle), ertesi_acilis(None, a.pc_tz, a.acilis_csv), a.komisyon)
        out = a.cikti or a.yeniden_degerle.parent
        s.to_csv(out / "strateji_islemler.csv", index=False)
        o = ozet(s)
        o.to_csv(out / "strateji_ozet.csv")
        (out / "kapanis_ozeti.md").write_text(kapanis_ozeti(o, True), encoding="utf-8")
        print(o.head(20).to_string())
        return
    hisseler = hazirla(a.klasor, a.pc_tz)
    acilis = ertesi_acilis(a.ertesi, a.pc_tz, a.acilis_csv)
    puanlar = puan_oku(a.puan_csv, hisseler)
    for sembol, v in hacim20_oku(a.gunluk, hisseler).items():
        puanlar.setdefault(sembol, {})["hacim20_tl"] = v
    if a.izgara:
        kurallar = varsayilan_kurallar(a.tutar)
    else:
        alanlar = {n: getattr(a, n) for n in Kural.__dataclass_fields__ if n not in ("ad",) and hasattr(a, n)}
        k = Kural(**alanlar)
        k.ad = f"{k.giris}|{k.cikis}"
        kurallar = [k]
    satirlar = []
    for k in kurallar:
        for h in hisseler:
            r = calistir(h, k, acilis.get(h.sembol), puanlar.get(h.sembol))
            if r:
                satirlar.append(r)
    s = pd.DataFrame(satirlar)
    out = a.cikti or a.klasor
    out.mkdir(parents=True, exist_ok=True)
    s.to_csv(out / "strateji_islemler.csv", index=False)
    o = ozet(s)
    o.to_csv(out / "strateji_ozet.csv")
    (out / "kapanis_ozeti.md").write_text(kapanis_ozeti(o, bool(acilis)), encoding="utf-8")
    pd.set_option("display.width", 250)
    print(f"{len(hisseler)} hisse tavana %5'ten yakın kaydedildi.")
    print(o.to_string())


if __name__ == "__main__":
    main()
