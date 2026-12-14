"""Bir günün kayıt klasörünü tavana değen hisselere süzer (derinlik + işlem akışı + islem.csv)."""
import sys, re, os, time
def bekle(y):
    a=-1
    while True:
        b=y.stat().st_size
        if b==a: return
        a=b; time.sleep(4)

from pathlib import Path
import pandas as pd
kaynak, hedef = Path(sys.argv[1]), Path(sys.argv[2])
hedef.mkdir(parents=True, exist_ok=True)
mod = sys.argv[3] if len(sys.argv) > 3 else "hepsi"   # islem | derinlik | hepsi
aday_yol = hedef / "adaylar.txt"
if mod in ("islem", "hepsi") and (kaynak / "islem.csv").exists():
    i = pd.read_csv(kaynak / "islem.csv", sep=";", dtype=str, on_bad_lines="skip")
    i = i[i.zaman != "zaman"]
    for c in ["son_fiyat", "tavan"]:
        i[c] = pd.to_numeric(i[c], errors="coerce")
    hm = i.zaman.str[11:16]
    s = i[(hm >= "08:00") & (hm < "16:00") & (i.tavan > 0) & (i.son_fiyat >= i.tavan - 1e-9)]
    aday = sorted(set(s.sembol))
    aday_yol.write_text("\n".join(aday))
    i[i.sembol.isin(aday)].to_csv(hedef / "islem.csv", sep=";", index=False)
    print("aday", len(aday))
aday = set(aday_yol.read_text().split())
desen = re.compile(r'"SymbolName"\s*:\s*"([^"]+)"')
for yol in sorted(kaynak.glob("*.jsonl")) + sorted((kaynak / "akis").glob("*.jsonl")):
    bekle(yol)
    with open(yol, encoding="utf-8", errors="replace") as f, open(hedef / "islem_akisi.jsonl", "a", encoding="utf-8") as g:
        for s in f:
            m = desen.search(s)
            if m and m.group(1) in aday:
                g.write(s)
    print("akis", yol.name); os.remove(yol)
for yol in sorted(kaynak.glob("derinlik*.csv")) + sorted(kaynak.glob("parca_*.csv")):
    ad = yol.name if yol.name.startswith("derinlik_") else "derinlik_p" + yol.stem.split("_")[1] + ".csv"
    bekle(yol); ilk = True
    for d in pd.read_csv(yol, sep=";", dtype=str, on_bad_lines="skip", chunksize=2_000_000):
        d = d[d.sembol.isin(aday)]
        d.to_csv(hedef / ad, sep=";", index=False, mode="w" if ilk else "a", header=ilk)
        ilk = False
    print("derinlik", yol.name); os.remove(yol)
