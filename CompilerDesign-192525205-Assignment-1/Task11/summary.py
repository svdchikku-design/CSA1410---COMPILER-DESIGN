import csv
for r in csv.DictReader(open("../Task10/outputs/performance.csv")):
    print(f"{int(r['missions']):>7} missions: {float(r['time_ms']):8.2f} ms, {int(r['tokens'])/float(r['time_ms'])/1000:6.1f} million tokens/s")
