import csv, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
r=list(csv.DictReader(open("outputs/performance.csv")))
plt.figure(figsize=(6,3.5)); plt.loglog([int(x["missions"]) for x in r],[float(x["time_ms"]) for x in r],"o-")
plt.xlabel("missions"); plt.ylabel("scan time (ms)"); plt.grid(True); plt.tight_layout(); plt.savefig("outputs/performance.png",dpi=150)
