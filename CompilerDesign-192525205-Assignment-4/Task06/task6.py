import math
from compiler import Compiler
from checker import check
from testcases import error_cases, REFERENCE
from suite import run_case
import medvm
def program(labels, default=True):
    body = "".join(f"case {v}: notify(STATION, {k}); break; " for k,v in enumerate(labels))
    return "int level; proc notify(int s, int l); switch (level) { " + body + ("default: notify(STATION, 9); " if default else "") + "}"
def measure(c, value):
    r = medvm.run(c, {"level": value})
    return sum(1 for i in r["path"] if c.code[i][0].startswith("if")), r["count"], r["actions"]
NAMES = {"seq":"A sequential", "binary":"B binary search", "table":"C jump table"}
L = REFERENCE.split("\n"); sw = "\n".join(L[31:38]); D = REFERENCE[:REFERENCE.index("// ---------------- rule body")]
for k in NAMES:
    c = Compiler(D+sw, switch=k).compile()
    print(f"\n========== reference switch, strategy {NAMES[k]}\n{c.listing()}\n  checker: {check(c) or 'no problems'}")
    for v in (0,1,2,3,7,-1):
        r = medvm.run(c, {"level":v, ("p",16):7}); print(f"    level={v:<3} actions={r['actions'] or 'none'}  executed={r['count']}")
SETS = {"dense {0,1,2,3}": ([0,1,2,3], 99), "sparse {101,102,250,4040,9001}": ([101,102,250,4040,9001], 5), "three {0,1,2}": ([0,1,2], 99)}
def compare(sets):
    print(f"  {'dispatcher':<34}{'strategy':<18}{'instr':<7}{'first':<7}{'middle':<8}{'last':<6}{'none':<6}table bytes")
    for name,(labels,miss) in sets.items():
        for k in NAMES:
            c = Compiler(program(labels), switch=k).compile()
            vals = [labels[0], labels[len(labels)//2], labels[-1], miss]
            cm = [measure(c,v)[0] for v in vals]; mem = 4*sum(len(t) for t in c.tables.values())
            print(f"  {name:<34}{NAMES[k]:<18}{len(c.code):<7}{cm[0]:<7}{cm[1]:<8}{cm[2]:<6}{cm[3]:<6}{mem}")
print("\n========== COMPARISON (columns first..none = comparisons executed)"); compare(SETS)
print("\n========== PREDICT then verify: add level 100 to the dense dispatcher\n  predicted: jump table grows from 4 to 101 entries (404 bytes); sequential worst case 5 comparisons; binary search stays small (about 5)")
compare({"dense + 100": ([0,1,2,3,100], 50)})
print("\n========== BOUNDARY TESTS")
base = "int level; proc notify(int s, int l); level = -1; "
for label, src in (("empty switch", "switch (level) { }"), ("default only", "switch (level) { default: notify(STATION, 9); }"),
                   ("negative selector", "switch (level) { case 0: break; case 1: notify(STATION,1); break; default: notify(STATION,9); }"),
                   ("default removed", "switch (level) { case 0: break; case 1: notify(STATION,1); break; }")):
    try: Compiler(base+src).compile(); print(f"\n{label}: accepted (strict mode)")
    except Exception as e: print(f"\n{label}: strict mode -> {e}")
    for k in NAMES:
        c = Compiler(base+src, switch=k, require_default=False).compile(); r = medvm.run(c, {})
        print(f"  {NAMES[k]:<17} {len(c.code)} quads, actions for level=-1: {r['actions'] or 'NONE (silent)'}, checker: {check(c) or 'ok'}")
    print("\n".join(c.listing().split("\n")))
print("\nTC-E2:", end=" ")
try: Compiler(error_cases()["TC-E2"][0]).compile()
except Exception as e: print(e)
