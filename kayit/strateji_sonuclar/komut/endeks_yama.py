"""Yahoo endeks barlarında boş (None) OHLC değerlerini önceki ham_* indirmelerinden doldurur.
Kullanım: python endeks_yama.py data/ham_YYYYMMDD   (data/ altındaki diğer ham_* klasörlerine bakar)"""
import json, sys, glob, os
yeni = sys.argv[1].rstrip('/')
eski = sorted(d for d in glob.glob(os.path.join(os.path.dirname(yeni), 'ham_*')) if d != yeni)[::-1]
for s in ('XU100', 'XUTUM', 'XU030'):
    p = f'{yeni}/1d/{s}.json'
    if not os.path.exists(p): print(s, 'dosya yok'); continue
    j = json.load(open(p)); r = j['chart']['result'][0] if 'chart' in j else j; q = r['indicators']['quote'][0]
    son = r['timestamp'][-1] // 86400
    bos = [i for i, c in enumerate(q['close']) if c is None and son - r['timestamp'][i] // 86400 <= 60]  # yalnız son 60 gün
    for i in bos:
        t = r['timestamp'][i]; gun = t // 86400
        for d in eski:
            try:
                jj = json.load(open(f'{d}/1d/{s}.json')); rr = jj['chart']['result'][0] if 'chart' in jj else jj; qq = rr['indicators']['quote'][0]
            except Exception: continue
            k = [n for n, tt in enumerate(rr['timestamp']) if tt // 86400 == gun and qq['close'][n] is not None]
            if k:
                for a in ('open', 'high', 'low', 'close', 'volume'):
                    if a in q and a in qq: q[a][i] = qq[a][k[0]]
                print(s, 'doldu', gun, 'kaynak', d); break
        else:
            print(s, 'UYARI: doldurulamadi', gun)
    if bos: json.dump(j, open(p, 'w'))
    print(s, 'bos', len(bos))
