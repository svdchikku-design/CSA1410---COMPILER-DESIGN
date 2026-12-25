from compiler import Compiler
from checker import check
from testcases import *
from suite import run_case, table
import medvm
D = REFERENCE[:REFERENCE.index("// ---------------- rule body")]; L = lines()
for n in (28,30,31):
    c = Compiler(D + L[n-1], start=100).compile()
    print(f"\n========== LINE {n}: {L[n-1].strip()}"); print("\n".join(c.reductions))
    for kind, why, items, target, before, after in c.patch_log:
        print(f"\nbackpatch({items}, {target})   [{why}]\n before:\n{before}\n after:\n{after}")
    print("\nfinal listing\n" + c.listing())
    if n == 30:
        r = medvm.run(c, {"temp":39.0, ("p",0):1}, [85.0, 80.0])
        print("first read below 90: executed", [c.base+i for i in r["path"]], "; skipped", [c.base+i for i in range(len(c.code)) if i not in r["path"]])
print("\n========== NUMERIC versus JUMPING, line 28 on TC-03 (sbp = 0)")
s,_ = state("TC-03")
for label, src in (("sbp != 0 and X", L[27]), ("X and sbp != 0 (reordered)", "if (hr[(head + 7) % 8] / sbp > 0.9 and sbp != 0) level = 2;")):
    for mode in (False, True):
        c = Compiler(D+src, numeric_bool=mode).compile(); r = medvm.run(c, s)
        print(f"\n{label}; {'numeric' if mode else 'jumping'} code\n{c.listing()}\n  -> {r['status']}, instructions executed {r['count']}")
print("\n" + table(Compiler(REFERENCE, numeric_bool=True).compile(), "FULL RULE, NUMERIC TRANSLATION"))
print("\n========== SIDE EFFECTS (predicted: TC-09 consumes 2, level 1, FIFO then empty; TC-10 consumes 1, level 1, next read 80.0)")
c = Compiler(REFERENCE).compile()
for tc in ("TC-09","TC-10"):
    r = run_case(c, tc); print(f"  {tc}: consumed {r['consumed']}, level {r['memory']['level']}, left in FIFO {r['left']}")
hoisted = REFERENCE.replace("spo2 = read(SPO2);", "spo2 = read(SPO2); second = read(SPO2);").replace("read(SPO2) < 92.0", "second < 92.0").replace("float temp, spo2;","float temp, spo2, second;")
for tc in ("TC-04","TC-10"):
    r = run_case(Compiler(hoisted).compile(), tc); print(f"  hoisted second read, {tc}: consumed {r['consumed']} (original {len(state(tc)[1])-len(run_case(c,tc)['left'])}), left {r['left']}")
print("\n========== DE MORGAN (predicted: truelist/falselist exchanged by 'not', same number of instructions, no outcome change)")
new = "if (not ((map >= 65.0 and avgHr <= 130.0) or p.age < 18)) level = 3;"
a, b = Compiler(D+L[30], start=100).compile(), Compiler(D+new, start=100).compile()
print("rewritten\n" + b.listing()); print("\n".join(b.reductions))
print(f"instructions: original {len(a.code)}, rewritten {len(b.code)}")
c2 = Compiler(modified(31,new)).compile()
same = all((x:=run_case(c,t))["actions"] == (y:=run_case(c2,t))["actions"] and x["memory"]["level"] == y["memory"]["level"] and x["consumed"] == y["consumed"] for t in CASES)
print("all 12 cases give the same level, actions and consumption:", same)
