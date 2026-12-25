"""Erime/baskı çıkışı ve sabit stop: kayıt verisinde 'tut' ile karşılaştırma (satal.py ile aynı varsayımlar)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
import satal, strateji as S
EPS=1e-9; MAL=satal.MAL; TUTAR=satal.TUTAR

def calistir(h, d1, mod, p):
    tv=h.tavan; kl=np.flatnonzero(h.kilit)
    if len(kl)==0: return None
    j0=int(kl[0]); L=int(TUTAR//tv); n=len(h.zaman)
    nakit=-L*tv; ciro=L*tv; poz=float(L); zirve=0.0; kilit_bas=None; tetik=None
    w=np.timedelta64(30_000,'ms')
    for j in range(j0, n):
        t=h.zaman[j]; kilit=bool(h.kilit[j])
        if kilit:
            zirve=max(zirve, h.alis_lot[j])
        sat=False
        if mod=="erime" and kilit and zirve>0 and (1-h.alis_lot[j]/zirve)*100>=p: sat=True
        elif mod=="baski" and kilit and h.alis_lot[j]>0:
            sl=S._tick_aralik(h,t-w,t)
            ss=float(h.t_adet[sl][(np.abs(h.t_fiyat[sl]-tv)<EPS)&(h.t_yon[sl]==2)].sum())
            sat = ss/h.alis_lot[j] >= p
        elif mod=="stop":
            son=S._son_fiyat(h,t)
            sat = np.isfinite(son) and son <= tv*(1-p/100)
        if sat:
            jj=satal._jj(h,j); dolan,f=S._sat(h.bids[jj],poz)
            if dolan>0: nakit+=dolan*f; ciro+=dolan*f; poz-=dolan
            tetik=pd.Timestamp(t).strftime('%H:%M')
            break
    kk=bool(h.kilit[-1]); son_f = d1 if (kk and d1 and np.isfinite(d1)) else h.kapanis
    if poz>0: nakit+=poz*son_f; ciro+=poz*son_f
    return dict(sonuc_tl=nakit-MAL*ciro, tetik=tetik, kilitli_kapanis=kk)

VAR=[("TUT",None,None)]+[(f"erime{p}","erime",p) for p in (30,50,70)]+[(f"baski{p}","baski",p) for p in (0.3,0.6,1.0)]+[(f"stop{p}","stop",p) for p in (5,7)]
if __name__=="__main__":
    klasor,tarih,d1csv,cikti=sys.argv[1:5]
    d1=pd.read_csv(d1csv); d1=dict(zip(d1[d1.tarih==tarih].sembol, d1[d1.tarih==tarih].d1_acilis))
    rows=[]
    for h in S.hazirla(Path(klasor),"Europe/Berlin"):
        if h.tavan<=0 or not h.kilit.any(): continue
        for ad,m,p in VAR:
            r = calistir(h,d1.get(h.sembol),"stop",1e9) if ad=="TUT" else calistir(h,d1.get(h.sembol),m,p)
            if r: rows.append(dict(tarih=tarih,sembol=h.sembol,varyant=ad,**r))
    pd.DataFrame(rows).to_csv(cikti,index=False); print(tarih,"ok",len(rows))
