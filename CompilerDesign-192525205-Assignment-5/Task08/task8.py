"""B3: two solvers, checks, cautious and unsafe cases, growth."""
import time
from tac import *
from flow import *
def optimise(code, out): return dead_code(global_cse(code), out)
P = {1: ("x = a + b\ny = a + b\nz = x * y\na = z + 1\nw = a + b", {"w","y"},
         [{"a","b"}], [set()], ["y = a + b"]),
     2: ("x = a + b\nif a > b goto (5)\ny = x * 2\ngoto (6)\ny = x - 1\nz = a + b", {"y","z"},
         [{"a","b"},{"x","a","b"},{"x","a","b"},{"a","b","y"}], [set(),{"a+b"},{"a+b"},{"a+b"}], ["z = a + b"]),
     3: ("s = 0\ni = 0\nif i >= n goto (8)\nt1 = k * 2\ns = s + t1\ni = i + 1\ngoto (3)\nr = s + 0", {"r"},
         [{"n","k"},{"i","n","s","k"},{"i","n","s","k"},{"s"}], [set(),set(),set(),set()], [])}
for n,(src,out,hand_live,hand_av,hand_red) in P.items():
    c = parse(src); IN = live(c,out)[0]; AV = [{a+o+b for o,a,b in s} for s in available(c)[0]]
    opt = optimise(c,out)
    print(f"\nPROGRAM {n}: {src.replace(chr(10),'; ')}")
    print(f"  live-in  by hand {[sorted(s) for s in hand_live]}\n  live-in  program {[sorted(s) for s in IN]}   same: {IN==hand_live}")
    print(f"  avail-in by hand {[sorted(s) for s in hand_av]}\n  avail-in program {[sorted(s) for s in AV]}   same: {AV==hand_av}")
    print("  optimised:", "; ".join(map(str,opt)))
    ok = []
    for env in (dict(a=1,b=2,n=0,k=3),dict(a=5,b=-2,n=1,k=4),dict(a=0,b=0,n=4,k=-1)):
        x,y = run(c,env), run(opt,env); ok.append([x.get(v) for v in sorted(out)] == [y.get(v) for v in sorted(out)])
    print("  same output before and after for 3 inputs:", all(ok))
C = parse("if p > 0 goto (3)\ngoto (4)\nu = a + b\nif p <= 0 goto (6)\ngoto (7)\nv = a + b\nw = a + b")
B = flow(C)[0]; IN = available(C)[0]
print("\nCAUTIOUS CASE"); [print(f"  ({n}) {i}") for n,i in enumerate(C,1)]
print("  blocks:", B, "\n  available at entry of the last block (7):", IN[-1] or "nothing")
print("  optimised w is still recomputed:", "w = a + b" in [str(i) for i in global_cse(C)])
print("  real runs: p=1 executes (3) then (7); p=-1 executes (6) then (7). The path B1->B2->B3(4)->B(7) skipping (3) and (6) exists only in the graph.")
print("\nUNSAFE TRANSFORMATIONS")
a1 = parse("x = a + b\na = a + 1\ny = a + b"); bad1 = parse("x = a + b\na = a + 1\ny = x")
e = dict(a=1,b=2); print(f"  reuse across a change of a: correct y={run(a1,e)['y']}, transformed y={run(bad1,e)['y']}")
a2 = parse("r = 0\nif d == 0 goto (4)\nr = n / d\ns = r + 1"); bad2 = parse("t1 = n / d\nr = 0\nif d == 0 goto (5)\nr = t1\ns = r + 1")
e = dict(n=10,d=0); print(f"  division moved above its guard (d=0): original s={run(a2,e)['s']}", end="")
try: run(bad2,e); print()
except ZeroDivisionError: print(", transformed code: DIVISION BY ZERO")
def grow(m, d):
    L = ["s = 0"]
    for a in range(m):
        heads = []
        for lv in range(d):
            L.append(f"c{a}x{lv} = 0"); heads.append(len(L)+1); L.append(f"EXIT{lv}")
        L += [f"x{a} = a + b", f"y{a} = x{a} * c", f"s = s + y{a}"]
        for lv in reversed(range(d)):
            L += [f"c{a}x{lv} = c{a}x{lv} + 1", f"goto ({heads[lv]})"]
            L[heads[lv]-1] = f"if c{a}x{lv} >= n goto ({len(L)+1})"
    L.append("r = s + 0")
    return parse("\n".join(L))
print("\nGROWTH  (live + available together; set ops = bit-vector operations)")
print(f"  {'loops':<6}{'depth':<6}{'blocks':<7}{'exprs':<6}{'names':<6}{'sweeps V1':<10}{'visits V2':<10}{'set ops V1':<11}{'set ops V2':<11}{'V1/V2':<7}{'blocks x sweeps':<16}ms V2")
for m,d in ((1,1),(1,2),(1,4),(1,8),(2,2),(4,2),(8,2),(16,2),(32,2),(64,2),(128,2),(32,4)):
    code = grow(m,d); env = dict(a=1,b=2,c=3,n=1)
    if len(code) < 400: assert run(code,env)["r"] == run(optimise(code,{"r"}),env)["r"]
    l1 = live(code,{"r"})[2]; l2 = live(code,{"r"},worklist=True)[2]; a1 = available(code)[2]
    t = time.perf_counter(); a2 = available(code,worklist=True)[2]; live(code,{"r"},worklist=True); ms = (time.perf_counter()-t)*1000
    assert live(code,{"r"})[0] == live(code,{"r"},worklist=True)[0] and available(code)[0] == available(code,worklist=True)[0]
    nb = len(flow(code)[0]); sw = l1.sweeps + a1.sweeps
    print(f"  {m:<6}{d:<6}{nb:<7}{len(expressions(code)):<6}{len(variables(code)):<6}{f'{l1.sweeps}+{a1.sweeps}':<10}{l2.visits+a2.visits:<10}{l1.ops+a1.ops:<11}{l2.ops+a2.ops:<11}{(l1.ops+a1.ops)/(l2.ops+a2.ops):<7.1f}{nb*sw:<16}{ms:.1f}")
