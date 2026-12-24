import subprocess
from toolkit import *
def show(g, label, kind="slr", full=True):
    S, goto, A, G = g.table(kind)
    if full:
        print(f"{label}: productions"); 
        for i,(h,b) in enumerate(g.aug()): print(f"  ({i}) {h} → {' '.join(b)}")
        for i,s in enumerate(S):
            print(f"I{i}: " + " | ".join(sorted(g.item(p,d) for p,d,_ in s)))
        print("GOTO:", ", ".join(f"I{i}-{x}->I{j}" for (i,x),j in goto.items()))
    return S, goto, A, G
g = Grammar('''S -> L
L -> L , I | I
I -> id | [ L ]''')
print("ALL LR(0) ITEMS")
for p,(h,b) in enumerate(g.aug()):
    for d in range(len(b)+1): print("  " + g.item(p,d))
S, goto, A, G = show(g, "Settings grammar")
print("\nFIRST\n"+sets(g.FIRST,g)+"\nFOLLOW\n"+sets(g.FOLLOW,g))
cols = [t for t in g.T]+["$"]; nts = g.N
print("\nSLR(1) ACTION / GOTO")
print(fmt([[i]+["/".join(A.get((i,t),[])) for t in cols]+[G.get((i,n),"") for n in nts] for i in range(len(S))], ["state"]+cols+nts))
out=["digraph D{rankdir=LR;node[shape=box,fontname=Courier,fontsize=10];"]
for i,s in enumerate(S): out.append(f'{i}[label="I{i}\\n'+"\\l".join(sorted(g.item(p,d) for p,d,_ in s))+'\\l"];')
out += [f'{i}->{j}[label="{x}"];' for (i,x),j in goto.items()]+["}"]
open("dfa.dot","w").write("\n".join(out)); subprocess.run(["dot","-Tpng","-Gdpi=130","dfa.dot","-o","outputs/dfa.png"],check=True)
for s in ("[ id , id ]", "[ id id ]"):
    ok, rows, _ = lr_parse(g, s.split()); print(f"\nTRACE {s} $"); print(fmt(rows, ["States","Symbols","Input","Action"]))
h = Grammar('''S -> A a | b A c | d c | b d a
A -> d''')
print(); show(h, "Non-SLR grammar")
print("FOLLOW(A) =", sorted(h.FOLLOW["A"]))
print("\nLR FAMILY COMPARISON")
for name, x in (("settings", g), ("S→Aa|bAc|dc|bda", h)):
    for k in ("lr0","slr","lalr","lr1"):
        n, c = x.conflicts(k); print(f"  {name:<18}{k.upper():<6} states={n:<3} conflicts={len(c)} {[(f'I{i}',a,v) for (i,a),v in c.items()] if k=='slr' else ''}")
