import subprocess
from toolkit import *
g = Grammar('''S -> M | U
M -> if ( C ) M else M | dose E ;
U -> if ( C ) S | if ( C ) M else U
C -> C || D | D
D -> D && K | K
K -> ! K | R
R -> E relop E | E
E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( C ) | id | num''')
toks = "if ( id > num ) dose num * id ; else dose num ;".split()
REL = {">",">=","<"}
def norm(w): return ["relop" if x in REL else x for x in w]
ok, _, tree = lr_parse(g, norm(toks), "lalr"); assert ok
print("RULE:", " ".join(toks), "   (relop stands for the > in the rule)\n")
def deriv(tree, left=True):
    form = [tree]; out = [tree[0]]
    while True:
        idx = [i for i, n in enumerate(form) if n[1]]
        if not idx: return out
        i = idx[0] if left else idx[-1]
        form[i:i+1] = form[i][1]; out.append(" ".join(n[0] for n in form))
for name, l in (("LEFTMOST", True), ("RIGHTMOST", False)):
    print(name, "DERIVATION"); print("  " + "\n  => ".join(deriv(tree, l))); print()
def dot(t, name):
    out = ["digraph G{node[shape=plaintext,fontname=Helvetica,height=.25];ranksep=.2;"]; c = [0]
    def walk(n):
        i = c[0]; c[0] += 1; out.append(f'n{i}[label="{n[0]}"];')
        for k in n[1]: out.append(f"n{i}->n{walk(k)};")
        return i
    walk(tree if t is None else t); out.append("}")
    open(name+".dot","w").write("\n".join(out))
    subprocess.run(["dot","-Tpng","-Gdpi=130",name+".dot","-o",f"outputs/{name}.png"],check=True)
dot(None, "parse_tree")
L = lambda s: (s, [])
dot(("+", [("*", [L("2"), L("weight")]), L("5")]), "tree_A")
dot(("*", [L("2"), ("+", [L("weight"), L("5")])]), "tree_B")
for w in (40, 70):
    print(f"weight={w}:  tree A (2*weight)+5 = {2*w+5}    tree B 2*(weight+5) = {2*(w+5)}")
print()
for kind in ("lr0","slr","lalr","lr1"):
    n, c = g.conflicts(kind); print(f"repaired grammar {kind.upper():<5}: {n} states, {len(c)} conflicting table cells")
print("\nTEST RULES")
tests = [("if ( id >= num && ! id ) dose num * id + num ; else if ( id < num || id < num ) dose id / num ; else dose num ;", True),
 ("if ( id ) if ( id ) dose num ; else dose num ;", True), ("dose ( id + num ) * num ;", True),
 ("if ( id >= ) dose num ;", False), ("dose num", False), ("if id dose num ;", False)]
for s, exp in tests:
    ok = lr_parse(g, norm(s.split()), "lalr")[0]; print(f"  {'PASS' if ok==exp else 'FAIL'} {'accept' if ok else 'reject'}  {s}")
count = lambda n: 1 + sum(count(k) for k in n[1])
print(f"\nTREE SIZE for the sample rule: parse tree {count(tree)} nodes, abstract syntax tree 10 nodes")
