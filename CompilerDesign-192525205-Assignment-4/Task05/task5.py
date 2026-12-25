import random
from compiler import Compiler
from checker import check
from testcases import *
from suite import run_case
import medvm
D = REFERENCE[:REFERENCE.index("// ---------------- rule body")]; L = lines()
c = Compiler(D + "\n".join(L[18:26]), start=100).compile()
print("========== BACKPATCHING, lines 19-26")
for kind, why, items, target, before, after in c.patch_log:
    print(f"\nbackpatch({items}, {target})   [{why}]\n before:\n{before}\n after:\n{after}")
print("\nFINAL CODE\n" + c.listing()); print("checker:", check(c) or "no problems")
print("\n========== DELIBERATELY SKIPPED BACKPATCH ('while true')")
bad = Compiler(REFERENCE, skip_patch="while true").compile()
print("checker:", check(bad))
print("\n========== FOR LOOP AND BREAK")
f = Compiler("int i, s; s = 0; for (i = 0; i < 10; i = i + 1) { if (i == 4) break; s = s + i; }").compile()
print(f.listing()); r = medvm.run(f, {}); print("s =", r["memory"]["s"], "i =", r["memory"]["i"], "checker:", check(f) or "no problems")
print("\n========== CYCLE BUDGET (200)")
full = Compiler(REFERENCE).compile()
for tc in ("TC-01","TC-04","TC-08"): print(f"  {tc}: {run_case(full,tc)['count']}")
rng = random.Random(4); worst = (0,None)
for _ in range(20000):
    hr = [rng.choice([60,100,140,200]) ]*8; head = rng.randrange(8)
    s = {("hr",4*i):v for i,v in enumerate(hr)}; inp = dict(head=head, sbp=rng.choice([0,80,100,150,250]), dbp=rng.choice([40,60,100]), temp=rng.choice([37.0,39.0]))
    s.update(inp); age = rng.choice([10,40]); s[("p",4)] = age; s[("p",16)] = 7
    fifo = [rng.choice([85.0,91.0,97.0]), rng.choice([85.0,91.0,97.0])]
    r = medvm.run(full, s, fifo)
    if r["count"] > worst[0]: worst = (r["count"], dict(hr=hr[0], age=age, fifo=fifo, **inp), s, fifo, r)
n, inputs, s, fifo, r = worst
print(f"  worst case found over 20000 generated inputs: {n} instructions, inputs {inputs}, level {r['memory']['level']}, actions {r['actions']}")
loop_end = max(i for i,(op,a,b,t) in enumerate(full.code) if op=="goto" and t is not None and t < i and i < 40)
loop_start = full.code[loop_end][3]
in_loop = sum(1 for i in r["path"] if loop_start <= i <= loop_end)
print(f"  of which the scan loop (quads {loop_start}-{loop_end}) executes {in_loop} ({100*in_loop/n:.0f}%)")
from optimiser import *
o = Compiler(REFERENCE).compile(); o.code = thread_and_prune(invert_branches(o.code,o.tables), o.tables)
print(f"  same input after branch inversion and jump threading: {medvm.run(o, s, fifo)['count']}")
print("\n========== FORENSICS: the colleague's while production")
for label, src in (("smallest failing input", "int i; i = 0; while (i < 1) i = i + 1;"), ("regression input (condition false at entry)", "int i; i = 5; while (i < 1) i = i + 1;"), ("break inside loop", "int i; i = 0; while (i < 3) { if (i == 1) break; i = i + 1; }")):
    for faulty in (True, False):
        c = Compiler(src, faulty_while=faulty).compile(); r = medvm.run(c, {}, limit=200)
        print(f"\n{label}: {src}   [{'faulty' if faulty else 'repaired'}]\n{c.listing()}\n  checker: {check(c) or "ok"}\n  -> {r['status']}, executed {r['count']}, i = {r['memory'].get('i')}, first quads run {r['path'][:8]}")
