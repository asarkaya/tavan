import json, subprocess, sys, time
from pathlib import Path
import pandas as pd
gunler = ["2026-12-04","2026-12-07","2026-12-08","2026-12-09","2026-12-10","2026-12-11","2026-12-14"]
semb = set()
for g in gunler:
    p = Path(f"gun/{g}/adaylar.txt")
    if p.exists(): semb |= set(p.read_text().split())
rows = []
p1 = 1796083200  # 2026-12-01
p2 = int(time.time()) + 86400
for s in sorted(semb):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{s}.IS?period1={p1}&period2={p2}&interval=1d"
    for k in range(3):
        r = subprocess.run(["curl","-s","-A","Mozilla/5.0",u],capture_output=True,text=True)
        try:
            j = json.loads(r.stdout)["chart"]["result"][0]; break
        except Exception:
            time.sleep(2); j = None
    if not j: print("yok", s); continue
    ts = j["timestamp"]; q = j["indicators"]["quote"][0]
    for t, o in zip(ts, q["open"]):
        rows.append((s, pd.Timestamp(t, unit="s", tz="Europe/Istanbul").strftime("%Y-%m-%d"), o))
d = pd.DataFrame(rows, columns=["sembol","gun","acilis"]).dropna().sort_values(["sembol","gun"])
d["onceki_gun"] = d.groupby("sembol").gun.shift(1)
out = d.dropna(subset=["onceki_gun"]).rename(columns={"onceki_gun":"tarih","acilis":"d1_acilis"})[["tarih","sembol","d1_acilis"]]
out.to_csv("d1.csv", index=False); print(len(semb), len(out)); print(out.tail())
