import time, tracemalloc, subprocess
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from engine import text, draw, topo, walk
from minilang import MiniLang, TwoPass
PROG = """int a, b;
float x;
a = 3;
b = a * 2 + 1;
x = a + b * 2.5;
if (a < b) { a = a + 1; } else b = b - 1;
while (a > 0) a = a - 1;
"""
def run(src, cls=MiniLang, trace=True):
    m = cls(src, trace); tree = m.translate(); return m, tree
def tac_exec(code, limit=10000):
    """tiny interpreter for the generated code, so correctness is checked by running it"""
    lab = {l[:-1]: i for i, l in enumerate(code) if l.endswith(":")}; env = {}; pc = 0
    val = lambda w: env[w] if w in env else float(w) if "." in w else int(w)
    for _ in range(limit):
        if pc >= len(code): return env
        p = code[pc].split(); pc += 1
        if p[0] == "goto": pc = lab[p[1]]
        elif p[0] == "if":
            if eval(f"{val(p[1])} {p[2]} {val(p[3])}"): pc = lab[p[5]]
        elif len(p) == 3: env[p[0]] = val(p[2])
        elif len(p) == 4: env[p[0]] = float(val(p[3]))
        elif len(p) == 5:
            a, b = val(p[2]), val(p[4]); op = p[3]
            env[p[0]] = a+b if op=="+" else a-b if op=="-" else a*b if op=="*" else (a//b if isinstance(a,int) else a/b)
    raise RuntimeError("did not stop")
m, tree = run(PROG)
print("SOURCE\n" + PROG); print("SYMBOL TABLE:", m.sym); print("ERRORS:", m.errors or "none")
print("\nTHREE-ADDRESS CODE\n" + "\n".join("  "+c for c in m.code))
print("\nANNOTATED PARSE TREE"); print(text(tree))
nodes = {k: None for k in m.attrs}
missing = [d for d, _ in m.deps if d not in nodes]
order = topo(nodes, [(a,b) for a,b in m.deps if a in nodes])
print(f"\nDEPENDENCY GRAPH: {len(nodes)} attribute instances, {len(m.deps)} edges, unresolved dependencies: {len(missing)}")
print(f"  topological order exists: {len(order) == len(nodes)} (so no cycle)")
pos = {k: i for i,k in enumerate(m.attrs)}
print("  every edge points forward in one left-to-right pass:", all(pos[a] < pos[b] for a,b in m.deps))
ids = {n: i for i, n in enumerate(dict.fromkeys(n for n,_ in m.attrs))}
out = ["digraph G{rankdir=LR;ranksep=.4;nodesep=.08;node[shape=record,fontname=Helvetica,fontsize=10];"]
for n,i in ids.items():
    lab = n.sym if n.lex is None else f"{n.sym} {n.lex}"
    lab = lab.replace("<","\\<").replace(">","\\>")
    out.append(f'n{i}[label="{lab}|' + "|".join(f"<{a}>{a}={v} ({pos[n,a]+1})" for (x,a),v in [((x,a),x.val[a]) for x,a in m.attrs if x is n]) + '"];')
out += [f"n{ids[a[0]]}:{a[1]}->n{ids[b[0]]}:{b[1]};" for a,b in m.deps]
open("fulldep.dot","w").write("\n".join(out)+"}"); subprocess.run(["dot","-Tpng","-Gdpi=110","fulldep.dot","-o","outputs/fulldep.png"],check=True)
env = tac_exec(m.code); print("\nRUNNING THE GENERATED CODE:", {k: env[k] for k in ("a","b","x")})
print("\nTEST CASES")
T = [("valid nested",  "int i,j,s; i=0; s=0; while(i<3){ j=0; while(j<i){ if(j==1) s=s+10; else s=s+1; j=j+1; } i=i+1; }", {"s": 12}, []),
 ("if without else", "int a; a=5; if(a>3) a=a*2; a=a+1;", {"a": 11}, []),
 ("int to float",    "float f; int k; k=3; f=k+1;", {"f": 4.0}, []),
 ("duplicate",       "int a; float a;", None, ["duplicate"]),
 ("undeclared",      "int a; a = b + 1;", None, ["undeclared"]),
 ("float to int",    "int c; c = 2.5;", None, ["type error"]),
 ("three errors",    "int a; int a; b = 1; a = 1.5;", None, ["duplicate","undeclared","type error"]),
 ("syntax error",    "int a; a = ;", None, ["syntax"])]
for name, src, want, errs in T:
    try:
        x,_ = run(src); got = x.errors
        ok = len(got) == len(errs) and all(e in g for e,g in zip(errs,got))
        if want: e = tac_exec(x.code); ok &= all(e[k] == v for k,v in want.items())
        y,_ = run(src, TwoPass); ok &= y.code == x.code and sorted(y.errors) == sorted(got)
        print(f"  {name:<17}{'PASS' if ok else 'FAIL'}  {want or ''} {got}")
    except SyntaxError as e: print(f"  {name:<17}{'PASS' if errs==['syntax'] else 'FAIL'}  {e}")
print("\nONE-PASS vs TWO-PASS (best of 5; peak memory by tracemalloc, token list excluded)")
print(f"  {'statements':<11}{'tokens':<9}{'TAC lines':<11}{'one-pass ms':<13}{'two-pass ms':<13}{'one-pass MB':<13}{'two-pass MB':<13}same code")
data = []
for n in (100,1000,10000,50000):
    src = "int a,b; " + "a = b + a * 2; if (a < 10) b = a + 1; else b = 0; " * (n//2)
    res = []
    for cls in (MiniLang, TwoPass):
        best = 1e9
        for _ in range(5):
            x = cls(src, False); a = time.perf_counter(); x.translate(); best = min(best, time.perf_counter()-a)
        y = cls(src, False); tracemalloc.start(); y.translate(); mem = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
        res.append((best*1000, mem/1e6, x))
    data.append((len(res[0][2].t)-1, res[0][0], res[1][0]))
    print(f"  {n:<11}{data[-1][0]:<9}{len(res[0][2].code):<11}{res[0][0]:<13.2f}{res[1][0]:<13.2f}{res[0][1]:<13.2f}{res[1][1]:<13.2f}{res[0][2].code == res[1][2].code}")
tk,a,b = zip(*data); plt.figure(figsize=(6,3.2)); plt.loglog(tk,a,"o-",label="one-pass SDT"); plt.loglog(tk,b,"s-",label="two-pass baseline")
plt.xlabel("tokens"); plt.ylabel("ms"); plt.legend(); plt.grid(True); plt.tight_layout(); plt.savefig("outputs/timing.png",dpi=150)
