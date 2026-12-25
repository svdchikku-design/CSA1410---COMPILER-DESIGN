"""B4: optimisation levels, counter-cases."""
from tac import *
from codegen import *
from passes import *
from programs import *
PROGS = {"search": (SEARCH, {"found","miss","pos"}, dict(INPUT,key=100)),
 "sensor": ("t1 = a + b\nt2 = a + b\nt3 = t1 * 1\nt4 = t2 + 0\nt5 = t3 * t4\nt9 = c * d\nif t5 > lim goto (9)\nalarm = 0\nx = a + b\ny = x * 2", {"x","y","alarm"}, dict(a=2,b=3,c=4,d=5,lim=100,alarm=7)),
 "sum loop": ("s = 0\ni = 0\nif i >= n goto (8)\nt1 = k * 4\ns = s + t1\ni = i + 1\ngoto (3)\nr = s + 0", {"r"}, dict(n=50,k=3))}
def row(name, level, src, out, env, order=None):
    c = parse(src); tac, g, effort = compile_level(c, out, level, order=order); m = execute(g, env); e = run(c, env)
    assert all(m.get(v,0) == e.get(v,0) for v in out), (name, level)
    n, cst, size = metrics(g)
    print(f"  {name:<10}{level:<16}{len(c):<8}{len(tac):<8}{n:<8}{cst:<6}{size:<7}{m['#executed']:<10}{m['#cost']:<11}{effort}")
head = f"  {'program':<10}{'level':<16}{'TAC in':<8}{'TAC out':<8}{'target':<8}{'cost':<6}{'bytes':<7}{'executed':<10}{'run cost':<11}effort"
print("LEVELS\n" + head)
for p,(src,out,env) in PROGS.items():
    for level in ("none","size","speed"): row(p, level, src, out, env)
print("\nCOUNTER-CASE 1: global CSE and pass order (size level variants)\n" + head)
for label, order in (("dead,dag,dead", ["dead","dag","dead"]), ("dead,dag,cse,dead", ["dead","dag","cse","dead"]), ("dead,cse,dag,dead", ["dead","cse","dag","dead"])):
    for p in PROGS:
        src,out,env = PROGS[p]
        c = parse(src); tac,g,eff = compile_level(c,out,"size",order=order); m = execute(g,env); assert all(m.get(v,0)==run(c,env).get(v,0) for v in out)
        print(f"  {p:<10}{label:<20}TAC {len(tac):<4} target {len(g.code):<4} cost {total_cost(g):<4} effort {eff}")
