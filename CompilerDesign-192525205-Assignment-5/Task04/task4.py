"""A4: the faulty method, DAG optimisation, peephole."""
import subprocess
from tac import *
from dag import optimise
from codegen import Gen, peephole, listing
FIRST = "t1 = a + b\nt2 = t1 * c\nt4 = t2 * 3\nt5 = t4 + 1\nx = t2 + 1\ny = t1 - x\nx = y * 2"
SECOND = "p1 = k + 0\np2 = 3 * 4\np3 = p1 * p2\np4 = m * 2\np5 = k + 0\nw = p3 + p5"
code = parse(FIRST); left = list(code); gone = []
for i in code:
    rest = left[left.index(i)+1:]
    if not any(i.dst in j.uses() for j in rest): left.remove(i); gone.append(str(i))
print("DropUnused deletes:", gone); print("leaves:", [str(i) for i in left])
for name, src, live in (("BLOCK 1", FIRST, {"x","y"}), ("BLOCK 2", SECOND, {"w"})):
    out, log, nodes, removed = optimise(parse(src), live)
    print(f"\n{name}  live on exit {sorted(live)}\n  DAG nodes: " + "  ".join(f"n{k}:{n.leaf if not n.kids else n.op}{[nodes.index(c) for c in n.kids] if n.kids else ''} names={n.names}" for k,n in enumerate(nodes)))
    for l in log: print("   ", l)
    print("  optimised:", "; ".join(map(str,out)), f"  ({len(parse(src))} -> {len(out)} statements, {removed} removed)")
    env = dict(a=2,b=3,c=4,k=5,m=6); x, y = run(parse(src), env), run(out, env)
    print("  same results:", {v:(x[v], y[v]) for v in sorted(live)})
    dot = "digraph G{ordering=out;node[shape=circle,fontname=Helvetica,fontsize=10];" + "".join(f'n{k}[label="{n.leaf if not n.kids else n.op}",xlabel="{",".join(n.names)}"];' for k,n in enumerate(nodes)) + "".join(f"n{k}->n{nodes.index(c)};" for k,n in enumerate(nodes) for c in n.kids) + "}"
    f = name.replace(" ","").lower(); open(f+".dot","w").write(dot); subprocess.run(["dot","-Tpng","-Gdpi=120",f+".dot","-o",f"outputs/{f}.png"],check=True)
print("\nPEEPHOLE on a sample")
g = Gen(2); g.code = [("ST","x","R0"),("LD","R0","x"),("ADD","R0","#0"),("JMP","B9",None),("MUL","R0","#1"),("ST","y","R0")]; g.labels = {"B9":4}
print("before\n" + listing(g)); peephole(g); print("after\n" + listing(g))
