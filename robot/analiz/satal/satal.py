"""'Bozulunca sat, yeniden yapışınca geri al' kuralını kayıt verisinde (derinlik + işlem akışı) dener.
Emir GÖNDERMEZ. Her tavana kilitlenen hisse için ilk kilit anında tavandan 50k TL'lik pozisyon varsayılır
(iki strateji için aynı giriş); fark yalnız gün içi çıkış/yeniden giriş davranışından gelir.
Gece değeri: 18:00'de kilitliyse ertesi gün açılışı, değilse kapanış fiyatı (robotun kuralı).
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "/mnt/project-files/kayit")
import strateji as S

EPS = 1e-9
MAL = 0.00075   # taraf başına maliyet
TUTAR = 50_000

def _jj(h, j):
    """Sinyal j'de; emir j+1 görüntüsündeki defterle işlenir (1 sn içindeyse), yoksa j'deki defterle."""
    if j + 1 < len(h.zaman) and (h.zaman[j + 1] - h.zaman[j]) <= np.timedelta64(1000, "ms"):
        return j + 1
    return j

def _supur(asks, tv, lot):
    kalan, tutar = float(lot), 0.0
    for p, l in asks:
        if p > tv + EPS or kalan <= 0:
            break
        al = min(kalan, l); tutar += al * p; kalan -= al
    return lot - kalan, tutar

def calistir(h, d1, tol_sn, mod_sat, mod_al, son_al="17:30", log=None):
    """mod_sat: 'kilit' (satış tarafı açıldı, tol_sn sürdü) | 'alis' (en iyi alış tavanın altına indi, tol_sn sürdü)
    mod_al: 'yok' | 'kilit' (yeniden kilitlenince kuyruğa) | 'yakin' (%0,5 kala süpür, kalan kuyruğa)"""
    tv = h.tavan
    kl = np.flatnonzero(h.kilit)
    if len(kl) == 0:
        return None
    j0 = int(kl[0])
    L = int(TUTAR // tv)
    n = len(h.zaman)
    hm = np.array([str(pd.Timestamp(t).time())[:5] for t in h.zaman])
    nakit = -L * tv; ciro = L * tv
    poz = float(L); emir = 0.0; onde = 0.0
    bozuk_bas = None; kilit_gordu = True; dongu = 0; satis_say = 0
    for j in range(j0 + 1, n):
        t = h.zaman[j]; kilit = bool(h.kilit[j])
        alis_tv = abs(h.alis_fiyat[j] - tv) < EPS
        # kuyruktaki emir ilerlemesi
        if emir > 0:
            sl = S._tick_aralik(h, h.zaman[j - 1], t)
            sat = float(h.t_adet[sl][(np.abs(h.t_fiyat[sl] - tv) < EPS) & (h.t_yon[sl] != 1)].sum())
            tuk = min(onde, sat); onde -= tuk
            al = min(emir, sat - tuk)
            if al > 0:
                emir -= al; poz += al; nakit -= al * tv; ciro += al * tv
                if log is not None and emir==0: log.append(f'{hm[j]} DOLDU')
            if alis_tv and abs(h.alis_fiyat[j - 1] - tv) < EPS and h.alis_lot[j - 1] > 0:
                ip = h.alis_lot[j - 1] - h.alis_lot[j] - sat
                if ip > 0:
                    onde = max(0.0, onde - ip * min(1.0, onde / h.alis_lot[j - 1]))
            if not alis_tv and emir > 0:      # kuyruk bitti, bekleyen emrimiz dolmuş olmalı
                poz += emir; nakit -= emir * tv; ciro += emir * tv; emir = 0.0
        if kilit:
            kilit_gordu = True
        # satış sinyali
        if poz > 0 and emir == 0:
            if mod_sat == "kilit":
                bozuk = not kilit
            else:
                bozuk = h.alis_fiyat[j] < tv - EPS
            if not kilit_gordu:          # yeniden girişten sonra kilit görmeden düşerse %2 stop
                son = S._son_fiyat(h, t)
                bozuk = np.isfinite(son) and son <= tv * 0.98
                tamam = bozuk
            else:
                if bozuk and bozuk_bas is None:
                    bozuk_bas = t
                if not bozuk:
                    bozuk_bas = None
                tamam = bozuk and (t - bozuk_bas) / np.timedelta64(1, "s") >= tol_sn
            if tamam:
                jj = _jj(h, j)
                dolan, f = S._sat(h.bids[jj], poz)
                if dolan > 0:
                    nakit += dolan * f; ciro += dolan * f; poz -= dolan; satis_say += 1
                    if log is not None: log.append(f'{hm[j]} SAT {int(dolan)} @ {f:.3f}')
                bozuk_bas = None
                continue
        # yeniden alış
        if poz == 0 and emir == 0 and mod_al != "yok" and hm[j] < son_al:
            jj = _jj(h, j)
            if kilit:
                emir, onde = float(L), float(h.alis_lot[jj]) if abs(h.alis_fiyat[jj] - tv) < EPS else 0.0
                if log is not None: log.append(f'{hm[j]} KUYRUK onde {int(onde)}')
                dongu += 1; kilit_gordu = True; bozuk_bas = None
            elif mod_al == "yakin":
                son = S._son_fiyat(h, t)
                if np.isfinite(son) and son >= tv * 0.995:
                    al, tut = _supur(h.asks[jj], tv, L)
                    poz += al; nakit -= tut; ciro += tut
                    emir = L - al
                    onde = float(h.alis_lot[jj]) if abs(h.alis_fiyat[jj] - tv) < EPS else 0.0
                    dongu += 1; kilit_gordu = False; bozuk_bas = None
    kilitli_kapanis = bool(h.kilit[-1])
    son_f = d1 if (kilitli_kapanis and d1 and np.isfinite(d1)) else h.kapanis
    if poz > 0:
        nakit += poz * son_f; ciro += poz * son_f
    sonuc = nakit - MAL * ciro
    return dict(sonuc_tl=sonuc, satis=satis_say, geri_alis=dongu, kapanis_elde=poz > 0,
                kilitli_kapanis=kilitli_kapanis)

VARYANT = [("TUT", None, None, None)] + [
    (f"sat:{ms}+{tol}s|al:{ma}", tol, ms, ma)
    for ms in ("kilit", "alis") for tol in (0, 5, 30) for ma in ("yok", "kilit", "yakin")]

def gun(klasor, d1map, tarih):
    hs = S.hazirla(Path(klasor), "Europe/Berlin")
    rows = []
    for h in hs:
        if h.tavan <= 0 or not h.kilit.any():
            continue
        d1 = d1map.get(h.sembol)
        for ad, tol, ms, ma in VARYANT:
            if ad == "TUT":
                r = calistir(h, d1, 1e9, "kilit", "yok")
            else:
                r = calistir(h, d1, tol, ms, ma)
            if r:
                rows.append(dict(tarih=tarih, sembol=h.sembol, varyant=ad, tavan=h.tavan, d1=d1, kapanis=h.kapanis, **r))
    return pd.DataFrame(rows)

if __name__ == "__main__":
    klasor, tarih, d1csv, cikti = sys.argv[1:5]
    d1 = pd.read_csv(d1csv)
    d1 = d1[d1.tarih == tarih]
    df = gun(klasor, dict(zip(d1.sembol, d1.d1_acilis)), tarih)
    df.to_csv(cikti, index=False)
    print(df.groupby("varyant").sonuc_tl.agg(["count", "sum", "mean"]).round(0).to_string())
