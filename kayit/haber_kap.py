"""Matriks yerel haber arşivinden (C:\\MATRIKS\\DATA\\haber\\haberler\\YYWWHaber.dat) başlıkları çıkarır.

Kullanım: python kayit/haber_kap.py <haberler klasörü> <çıktı.csv>
Kayıt: u16 uzunluk, cp1254 başlık + \\0, double (Delphi TDateTime), ardından ikili alanlar
(haber no, kaynak/kategori baytları, detay ofsetleri, "id|id|" sembol listesi).
KAP başlıkları "KAP: KOD  [DİĞER KODLAR ] ŞİRKET ADI  Konu" biçimindedir.
"""
from __future__ import annotations

import datetime as dt
import re
import struct
import sys
from pathlib import Path

import pandas as pd

TABAN = dt.datetime(1899, 12, 30)
KAP_RE = re.compile(r"^KAP:\s*([A-Z0-9]*)\s*\[([^\]]*)\]\s*(.*)$")


def kayitlar(b: bytes):
    p, n = 0, len(b)
    while p < n - 12:
        e = b.find(b"\x00", p + 2)
        if e < 0:
            break
        baslik = b[p + 2:e].decode("cp1254", "replace")
        q = e + 1
        if q + 8 > n:
            break
        gun = struct.unpack_from("<d", b, q)[0]
        j, sonraki = q + 9, n
        while j < n - 12:
            L2 = b[j] | b[j + 1] << 8
            if 8 < L2 < 600:
                e2 = b.find(b"\x00", j + 2, j + 2 + L2 + 3)
                if e2 > 0 and abs((e2 - j - 2) - L2) <= 2 and e2 + 9 <= n:
                    d2 = struct.unpack_from("<d", b, e2 + 1)[0]
                    if 36000 < d2 < 50000:
                        sonraki = j
                        break
            j += 1
        blok = b[q + 8:sonraki]
        sy = re.findall(rb"((?:\d+\|)+)", blok)
        if 36000 < gun < 50000:
            yield (TABAN + dt.timedelta(days=gun), baslik, blok[8] if len(blok) > 9 else -1,
                   blok[9] if len(blok) > 9 else -1, sy[0].decode() if sy else "")
        p = sonraki


def main():
    klasor, cikti = Path(sys.argv[1]), Path(sys.argv[2])
    satir = []
    for f in sorted(klasor.glob("*Haber.dat")):
        b = f.read_bytes()
        for zaman, baslik, kaynak, kat, sem in kayitlar(b):
            m = KAP_RE.match(baslik)
            satir.append({"zaman": zaman.replace(microsecond=0), "dosya": f.stem[:4], "kaynak": kaynak, "kategori": kat,
                          "kap": bool(m), "kod": m.group(1) if m else "",
                          "diger_kodlar": " ".join(m.group(2).split()) if m else "",
                          "konu_ham": m.group(3) if m else "", "baslik": baslik, "sembol_id": sem})
    df = pd.DataFrame(satir).sort_values("zaman")
    df.to_csv(cikti, index=False)
    k = df[df.kap]
    print(len(df), "haber,", len(k), "KAP;", df.zaman.min(), "-", df.zaman.max())


if __name__ == "__main__":
    main()
