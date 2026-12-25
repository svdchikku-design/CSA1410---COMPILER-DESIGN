"""B1: correctness, two register policies, measurements."""
from tac import *
from codegen import *
from flow import flow
from programs import *
import fuzz
PRESSURE = "t1 = a + b\nt2 = c + d\nt3 = e + f\nt4 = a - d\nx = t2 * t3\ny = x + t4\nz = y + t2\nw = z * t1"
TESTS = [("search, key present", SEARCH, dict(INPUT,key=7), ["found","miss","pos"], "loop, both exits, indexed load"),
 ("search, key absent", SEARCH, dict(INPUT,key=4), ["found","miss","pos"], "exit through the bound test"),
 ("self update x = y - x", "x = y - x", dict(x=3,y=10), ["x"], "old value of x must be read before x is redefined"),
 ("jump to last instruction", "s = 1\nif s > 0 goto (4)\ns = 9\nr = s + 1", {}, ["r","s"], "block boundaries and a one-instruction block"),
 ("empty program", "", {}, [], "no blocks must not crash"),
 ("register pressure", PRESSURE, dict(a=7,b=3,c=4,d=5,e=2,f=6), ["w"], "forces spills and victim choice")]
print("CORRECTNESS (three-address result vs generated code, k = 2)")
for name, src, env, out, why in TESTS:
    c = parse(src); g = generate(c, 2, set(out)) ; e = run(c, env); m = execute(g, env)
    a = {v:e.get(v) for v in out}; b = {v:m.get(v) for v in out}
    print(f"  {'PASS' if a==b else 'FAIL'}  {name:<26} expected {a} got {b}   catches: {why}")
for name, src, env, out, _ in (TESTS[0], TESTS[5]):
    c = parse(src); B, succ, _ = flow(c)
    print(f"\nMEASUREMENTS: {name}   blocks={len(B)} edges={sum(map(len,succ))}")
    print(f"  {'k':<3}{'version':<10}{'instr':<7}{'loads':<7}{'stores':<8}{'spills':<8}{'regs':<6}{'cost':<6}executed")
    for k in (2,3,4,6):
        for p, label in (("lru","1 LRU"),("nextuse","2 next-use")):
            g = generate(c,k,set(out),p); m = execute(g,env)
            assert all(m.get(v)==run(c,env).get(v) for v in out)
            print(f"  {k:<3}{label:<10}{len(g.code):<7}{g.loads:<7}{g.stores:<8}{g.spills:<8}{len(g.used):<6}{total_cost(g):<6}{m['#executed']}")
g = generate(parse(SEARCH),2,{"found","miss","pos"}); print("\nTARGET CODE for the search program (k = 2)\n" + listing(g))
t, n = fuzz.check(); print(f"\nRANDOM TEST: {t} random programs, {n} compiled executions, all agree with the three-address code")
