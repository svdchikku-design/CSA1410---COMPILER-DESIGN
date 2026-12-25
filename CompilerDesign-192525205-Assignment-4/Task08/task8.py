import time
from compiler import Compiler
from checker import check
from testcases import *
from suite import table, run_case
from optimiser import *
import medvm
c = Compiler(REFERENCE).compile()
print("========== FINAL LISTING (reference program, v2)\n" + c.listing()); print("checker:", check(c) or "no problems", "| quadruples:", len(c.code), "| data bytes:", c.offset)
print("\n========== COMPILE-TIME CASES")
for k,(src,want) in error_cases().items():
    try: Compiler(src).compile(); print(f"  {k}: FAIL (accepted)")
    except Exception as e: print(f"  {k}: {'PASS' if want in str(e) else 'FAIL'}  {e}")
print("\n" + table(c, "========== RUNTIME CASES"))
print("\n========== STRESS")
ors = " or ".join(f"a == {i}" for i in range(30))
nest = "if (a > 0) "*10 + "a = 1;"
cases200 = "switch (a) { " + "".join(f"case {i}: a = {i}; break; " for i in range(200)) + "default: a = -1; }"
ops = "a = " + " + ".join(["a"]*101) + ";"
for name, body, st, kw in (("30 chained or", f"if ({ors}) a = 1;", {"a":29}, {}), ("10 nested ifs", nest, {"a":5}, {}),
    ("200 cases, sequential", cases200, {"a":199}, {}), ("200 cases, binary", cases200, {"a":199}, dict(switch="binary")),
    ("200 cases, jump table", cases200, {"a":199}, dict(switch="table")), ("100 operators", ops, {"a":1}, {})):
    c2 = Compiler("int a; " + body, **kw).compile(); r = medvm.run(c2, st)
    print(f"  {name:<24} quads={len(c2.code):<5} executed={r['count']:<5} status={r['status']}  checker={'ok' if not check(c2) else 'FAIL'}  {'OVER BUDGET' if r['count']>200 else ''}")
print("\n========== OPTIMISATIONS")
def build(passes):
    x = Compiler(REFERENCE).compile()
    for p in passes: x.code = p(x.code, x.tables)
    return x
stages = [("none", []), ("O1 jump threading + dead code", [thread_and_prune]), ("O2 branch inversion", [invert_branches]), ("O1 then O2", [thread_and_prune, invert_branches])]
print(f"  {'stage':<32}{'quads':<7}" + "".join(f"{t[3:]:<5}" for t in CASES) + "pass")
for name, passes in stages:
    x = build(passes); counts = [run_case(x,t)["count"] for t in CASES]
    ok = sum(run_case(x,t)["actions"] == CASES[t][12] and run_case(x,t)["memory"]["level"] == CASES[t][10] and run_case(x,t)["consumed"] == CASES[t][11] for t in CASES)
    print(f"  {name:<32}{len(x.code):<7}" + "".join(f"{n:<5}" for n in counts) + f"{ok}/12")
print("\noptimised listing\n" + build([thread_and_prune, invert_branches]).listing())
