from compiler import Compiler
from testcases import REFERENCE, error_cases
import medvm
D = REFERENCE[:REFERENCE.index("// ---------------- rule body")]
for s in ("spo2 = read(SPO2);", "page(oncall(p.bed), level);", "notify(STATION, 1);", "avgHr = average(hr, valid);"):
    c = Compiler(D+s).compile(); print(f"\n{s}\n  argument queue: " + " | ".join(c.queue_log) + "\n" + c.listing())
try: Compiler(error_cases()["TC-E4"][0]).compile()
except Exception as e: print("\nTC-E4:", e)
print("\n========== EVALUATION ORDER: log2(read(SPO2), read(SPO2)) with FIFO 93, 88\n  predicted: left-to-right logs (93, 88); right-to-left logs (88, 93)")
src = "proc float read(int sensor); proc log2(float first, float second); log2(read(SPO2), read(SPO2));"
for order in ("ltr","rtl"):
    c = Compiler(src, arg_order=order).compile(); r = medvm.run(c, {}, [93.0, 88.0])
    print(f"\n{order}\n{c.listing()}\n  logged {r['logged'][0]}")
