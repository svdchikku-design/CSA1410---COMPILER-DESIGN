#!/usr/bin/env python3
"""Best of 7 runs per program and size. usage: bench.py out.csv mode prog... (mode: plain|errors|feed)"""
import sys, subprocess, csv
out, mode, progs = sys.argv[1], sys.argv[2], sys.argv[3:]
rows=[]
for n in (100,1000,10000,100000):
    subprocess.run(["python3","gen.py",str(n),"m.ds"]+([] if mode=="plain" else ["--"+mode]),check=True)
    for p in progs:
        best=None
        for _ in range(7):
            o=subprocess.run(["./"+p,"-q","m.ds"],capture_output=True,text=True).stdout.split("SUMMARY")[1]
            d=dict(x.split("=") for x in o.split())
            if best is None or float(d["time_ms"])<float(best["time_ms"]): best=d
        rows.append(dict(program=p,**best))
w=csv.DictWriter(open(out,"w"),fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
