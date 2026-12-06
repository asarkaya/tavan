"""TavanKayit çıktılarını (derinlik.csv, islem.csv) okuyan ortak yardımcılar.

Zaman damgaları kayıt bilgisayarının yerel saatiyle yazılır (Ali'nin PC'si: Europe/Berlin).
Burada hepsi İstanbul saatine çevrilir, böylece seans saatleri (10:00-18:00) doğrudan kullanılabilir.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

PC_SAAT_DILIMI = "Europe/Berlin"
BORSA_SAAT_DILIMI = "Europe/Istanbul"

# Sürekli işlem seansı (İstanbul saati). Açılış/kapanış seansındaki derinlik teorik eşleşme
# gösterdiği için kilit istatistiklerinde kullanılmaz.
SEANS_BASI = "10:00"
SEANS_SONU = "18:00"


def _istanbul(seri: pd.Series, pc_tz: str) -> pd.Series:
    z = pd.to_datetime(seri, format="%Y-%m-%d %H:%M:%S.%f", errors="coerce")
    return z.dt.tz_localize(pc_tz, ambiguous="NaT", nonexistent="NaT").dt.tz_convert(BORSA_SAAT_DILIMI).dt.tz_localize(None)


def _sayi(df: pd.DataFrame, kolonlar) -> None:
    for c in kolonlar:
        if c in df:
            df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", "."), errors="coerce")


def derinlik_dosyalari(klasor: Path) -> list:
    k = Path(klasor)
    return sorted([*k.glob("derinlik.csv"), *k.glob("derinlik_*.csv")])


def oku_derinlik(klasor: Path, pc_tz: str = PC_SAAT_DILIMI, chunksize: int = 2_000_000) -> pd.DataFrame:
    """Derinlik kayıtlarını parça parça okur ve analize yetecek kadarını tutar:
    her iki tarafın 1. kademesi + alış tarafının toplam lotu (toplam_alis_lot sütunu, A1 satırlarında).
    Tam gün ~1,5 GB olduğu için bütün kademeler belleğe alınmaz. df.attrs["satir"] toplam satır sayısıdır."""
    parcalar, toplamlar, n = [], [], 0
    for yol in derinlik_dosyalari(klasor):
        for d in pd.read_csv(yol, sep=";", dtype=str, on_bad_lines="skip", chunksize=chunksize):
            d = d[d["zaman"] != "zaman"]
            n += len(d)
            _sayi(d, ["kademe", "fiyat", "lot", "emir"])
            a = d[d.taraf == "A"]
            toplamlar.append(a.groupby(["zaman", "sembol"])["lot"].sum())
            parcalar.append(d[d.kademe == 1])
    if not parcalar:
        bos = pd.DataFrame(columns=["zaman", "sembol", "taraf", "kademe", "fiyat", "lot", "emir", "toplam_alis_lot"])
        bos.attrs["satir"] = 0
        return bos
    d = pd.concat(parcalar, ignore_index=True)
    top = pd.concat(toplamlar).groupby(level=[0, 1]).sum().rename("toplam_alis_lot").reset_index()
    d = d.merge(top, on=["zaman", "sembol"], how="left")
    d["zaman"] = _istanbul(d["zaman"], pc_tz)
    d = d.dropna(subset=["zaman", "fiyat"])
    d.attrs["satir"] = n
    return d


ISLEM_KOLONLARI = ["zaman", "sembol", "son_fiyat", "son_adet", "toplam_adet", "islem_saati",
                   "alan", "satan", "tavan", "alis_emir", "satis_emir"]


def oku_islem(klasor: Path, pc_tz: str = PC_SAAT_DILIMI) -> pd.DataFrame:
    """islem.csv'yi okur. Eski (v1) sürümün farklı başlıklı satırları atlanır."""
    yol = Path(klasor) / "islem.csv"
    if not yol.exists():
        return pd.DataFrame(columns=ISLEM_KOLONLARI)
    satirlar = []
    with open(yol, encoding="utf-8", errors="replace") as f:
        for s in f:
            p = s.rstrip("\r\n").split(";")
            if len(p) == len(ISLEM_KOLONLARI) and p[0] != "zaman":
                satirlar.append(p)
    i = pd.DataFrame(satirlar, columns=ISLEM_KOLONLARI)
    i["zaman"] = _istanbul(i["zaman"], pc_tz)
    _sayi(i, ["son_fiyat", "son_adet", "toplam_adet", "tavan", "alis_emir", "satis_emir"])
    i = i.dropna(subset=["zaman"]).sort_values(["sembol", "zaman"])
    # 500 ms aralıkta gerçekleşen adet: toplam adetteki artış (ilk satırda bilinmez)
    i["adet_artis"] = i.groupby("sembol")["toplam_adet"].diff().clip(lower=0)
    return i.reset_index(drop=True)


def tavan_fiyatlari(d: pd.DataFrame, i: pd.DataFrame) -> dict:
    """Sembol -> tavan fiyatı. Önce Matriks'in LimitUp alanı, yoksa satışsız anlardaki en yüksek alış."""
    t = {}
    if not i.empty:
        # Seans kapandıktan sonra Matriks LimitUp alanını değiştirebiliyor (ertesi gün/teorik
        # değer); bu yüzden yalnızca sürekli seanstaki en sık değer kullanılır.
        ii = seans_ici(i[i["tavan"] > 0])
        if ii.empty:
            ii = i[i["tavan"] > 0]
        for s, x in ii.groupby("sembol"):
            t[s] = float(x["tavan"].mode().iloc[0])
    if not d.empty:
        g = anlik_goruntuler(d, {})
        for s, x in g[g["satis_fiyat"].isna()].groupby("sembol"):
            t.setdefault(s, float(x["alis_fiyat"].max()))
    return t


def anlik_goruntuler(d: pd.DataFrame, tavanlar: dict) -> pd.DataFrame:
    """Her (zaman, sembol) anlık görüntüsü için en iyi alış/satış, tavandaki lot ve kilit durumu.

    kilit: satış tarafında hiç kademe yok ve en iyi alış tavan fiyatında
    (tavan bilinmiyorsa yalnızca satış tarafının boş olmasına bakılır).
    """
    if d.empty:
        return pd.DataFrame(columns=["zaman", "sembol", "alis_fiyat", "alis_lot", "alis_emir",
                                     "satis_fiyat", "satis_lot", "toplam_alis_lot", "kilit"])
    a1 = d[(d.taraf == "A") & (d.kademe == 1)]
    a1 = a1[~a1.duplicated(["zaman", "sembol"], keep="last")].set_index(["zaman", "sembol"])[["fiyat", "lot", "emir", "toplam_alis_lot"]]
    a1.columns = ["alis_fiyat", "alis_lot", "alis_emir", "toplam_alis_lot"]
    s1 = d[(d.taraf == "S") & (d.kademe == 1)]
    s1 = s1[~s1.duplicated(["zaman", "sembol"], keep="last")].set_index(["zaman", "sembol"])[["fiyat", "lot"]]
    s1.columns = ["satis_fiyat", "satis_lot"]
    g = a1.join(s1, how="left").reset_index()
    tv = g["sembol"].map(tavanlar)
    satis_bos = g["satis_fiyat"].isna() | (g["satis_lot"].fillna(0) == 0)
    g["tavan"] = tv
    g["kilit"] = satis_bos & (tv.isna() | (g["alis_fiyat"] >= tv - 1e-9))
    return g.sort_values(["sembol", "zaman"]).reset_index(drop=True)


def seans_ici(df: pd.DataFrame, bas: str = SEANS_BASI, son: str = SEANS_SONU) -> pd.DataFrame:
    if df.empty:
        return df
    t = df["zaman"].dt.strftime("%H:%M")
    return df[(t >= bas) & (t < son)]
