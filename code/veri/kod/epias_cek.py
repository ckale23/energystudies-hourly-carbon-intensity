"""EPIAS Seffaflik Platformu - saatlik kaynak bazli uretim verisi cekimi (eptr2 istemcisi).
Cagrilar: 'rt-gen'  = gercek zamanli uretim (kaynak bazli, MWh, saatlik)
          'uevm'    = uzlastirmaya esas veris miktari (kaynak bazli, saatlik; kesinlesmis)
Kimlik: epias_kimlik.env (EPTR_USERNAME, EPTR_PASSWORD) - bu dosya paylasilmaz.
Cikti: ../ham/rt_gen_YYYY-MM.csv, ../ham/uevm_YYYY-MM.csv ; birlesik: ../epias_rt_gen_saatlik.csv, ../epias_uevm_saatlik.csv
"""
import os, sys, time, calendar
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
HAM = os.path.join(HERE, "..", "ham"); os.makedirs(HAM, exist_ok=True)
for line in open(os.path.join(HERE, "epias_kimlik.env"), encoding="utf-8"):
    if "=" in line:
        k, v = line.strip().split("=", 1); os.environ[k] = v
from eptr2 import EPTR2
e = EPTR2(username=os.environ["EPTR_USERNAME"], password=os.environ["EPTR_PASSWORD"])

START, END = (2018, 1), (2026, 9)
calls = sys.argv[1:] or ["rt-gen", "uevm"]
for call in calls:
    y, m = START
    while (y, m) <= END:
        out = os.path.join(HAM, f"{call.replace('-', '_')}_{y}-{m:02d}.csv")
        if not os.path.exists(out):
            d1 = f"{y}-{m:02d}-01"; d2 = f"{y}-{m:02d}-{calendar.monthrange(y, m)[1]:02d}"
            for t in range(4):
                try:
                    df = e.call(call, start_date=d1, end_date=d2)
                    df.to_csv(out, index=False); print(call, d1, len(df), flush=True); break
                except Exception as ex:
                    print("  hata", call, d1, ex, flush=True); time.sleep(10 * (t + 1))
            time.sleep(0.5)
        m += 1
        if m == 13:
            y, m = y + 1, 1
    parts = sorted(f for f in os.listdir(HAM) if f.startswith(call.replace("-", "_") + "_"))
    alldf = pd.concat([pd.read_csv(os.path.join(HAM, f)) for f in parts], ignore_index=True)
    alldf.to_csv(os.path.join(HERE, "..", f"epias_{call.replace('-', '_')}_saatlik.csv"), index=False)
    print("birlesik", call, alldf.shape, flush=True)
print("DONE")
