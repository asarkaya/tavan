# Geçmiş giriş kurallarını özelliklere göre kırar. Çalıştırma: olay klasöründe (girisler.csv, gecmis_olaylar.csv)

import pandas as pd, numpy as np, sys
pd.set_option('display.width',250)
d=pd.read_csv('girisler.csv')
ev=pd.read_csv('gecmis_olaylar.csv')
# seri: önceki işlem günü tavanda kapandı mı
gunler=sorted(ev.tarih.unique())
onceki={g:gunler[i-1] for i,g in enumerate(gunler) if i>0}
kt=set(zip(ev.sembol[ev.kapanis_tavanda],ev.tarih[ev.kapanis_tavanda]))
d['dun_tavan']=[(s,onceki.get(t)) in kt for s,t in zip(d.sembol,d.tarih)]
w=d.pivot_table(index=['sembol','tarih'],columns='u',values='giris_dk')
w.columns=['g0','g1','g2','g3']
d=d.merge(w.reset_index(),on=['sembol','tarih'])
d['hiz3']=d.g0-d.g3   # %3 altından tavana dakika
d['hiz1']=d.g0-d.g1

d['saat']=pd.cut(d.giris_dk,[599,630,720,840,960,1050,1080],labels=['10:00-10:30','10:30-12','12-14','14-16','16-17:30','17:30-18'])
d['hk']=pd.cut(d.hacim_giris_kat,[0,0.5,1,2,4,1e9]); d['tl']=pd.cut(d.tl_giris/1e6,[0,5,20,50,200,1e9])
d['acg']=pd.cut(d.acilis_getiri,[-20,0,2,5,8,10])
R='r_tut'; R2='r_boz20_z10'
def tab(df,col):
    t=df.groupby(col,observed=True).agg(n=('sembol','size'),tut=('kapanis_tavanda','mean'),r_tut=(R,'mean'),r_kural=(R2,'mean'))
    return t.round(3)
for u in [0.0,0.01]:
    x=d[d.u==u]
    print(f'===== u={u}  (n={len(x)})')
    for c in ['hk','tl']:
        print(tab(x,c)); print()
    x=x.assign(h=pd.cut(x.hiz3,[-1,0,2,5,15,60,600]))
    print(tab(x,'h'))
d.to_csv('girisler_ozellik.csv',index=False)
