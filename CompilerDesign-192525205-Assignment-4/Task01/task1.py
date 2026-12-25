import subprocess
from compiler import Compiler, format_quad
from testcases import REFERENCE
DECL = REFERENCE[:REFERENCE.index("// ---------------- rule body")].replace("float avgHr, shock, map;","float avgHr, shock, map, risk;")
STMT = "risk = (sbp - dbp) * (sbp - dbp) + hr[(head + 7) % 8] / (sbp - dbp);"
c = Compiler(DECL + STMT).compile()
def show(title, code):
    print(f"\n{title}\n  {'#':<4}{'op':<12}{'arg1':<7}{'arg2':<7}result")
    for i,(op,a,b,r) in enumerate(code): print(f"  {i:<4}{op:<12}{str(a if a is not None else ''):<7}{str(b if b is not None else ''):<7}{r or ''}")
print("SOURCE:", STMT)
print("\nPOSTFIX: sbp dbp - sbp dbp - * inttofloat hr head 7 + 8 % [] inttofloat sbp dbp - inttofloat / + risk =")
show("QUADRUPLES (from the syntax tree)", c.code)
from triples import triples
T = triples(c.code)
def show_t(title, rows):
    print(f"\n{title}"); [print(f"  ({i})  {o:<12}{a}  {'' if b is None else b}") for i,(o,a,b) in enumerate(rows)]
show_t("TRIPLES", T)
print("\nINDIRECT TRIPLES: statement list -> triple\n  " + "  ".join(f"[{35+i}]->({i})" for i in range(len(T))))
# DAG by value numbering
seen, rename, dag = {}, {}, []
for op,a,b,r in c.code:
    a, b = rename.get(a,a), rename.get(b,b)
    if op != "=" and (op,a,b) in seen: rename[r] = seen[op,a,b]; continue
    seen[op,a,b] = r; dag.append([op,a,b,r])
show("QUADRUPLES FROM THE DAG (shared nodes computed once)", dag)
temps = lambda q: len({r for op,_,_,r in q if op != "="})
print(f"\nTEMPORARIES: syntax-tree quadruples {temps(c.code)}, DAG quadruples {temps(dag)}, triples 0 (results are referred to by position)")
def refs(rows, k):
    """operand references that must be renumbered if triple k is moved to the front"""
    return sum(1 for r in rows for x in r[1:] if isinstance(x,str) and x.startswith("(") and int(x[1:-1]) <= k)
k = next(i for i,r in enumerate(T) if i and r[0]=="-")
print(f"\nMOVE EXPERIMENT: move instruction {k} to the front")
print(f"  quadruples       : 1 instruction moved, 0 operands rewritten (results are names)")
print(f"  triples          : {refs(T,k)} operand references must be renumbered")
print(f"  indirect triples : statement list reordered, 0 operands rewritten")
print("\nMEMORY with 4-byte fields: quadruples", len(c.code)*16, "B; triples", len(T)*12, "B; indirect triples", len(T)*16, "B (12 B triple + 4 B pointer)")
def graph(name, nodes, edges):
    open(name+".dot","w").write("digraph G{node[shape=circle,fontname=Helvetica,fontsize=11];ordering=out;" + "".join(f'{i}[label="{l}"{",style=filled,fillcolor=lightgrey" if s else ""}];' for i,l,s in nodes) + "".join(f"{a}->{b};" for a,b in edges) + "}")
    subprocess.run(["dot","-Tpng","-Gdpi=120",name+".dot","-o",f"outputs/{name}.png"],check=True)
def build(expr, share):
    nodes, edges, memo = [], [], {}
    def add(e):
        if share and e in memo: return memo[e]
        i = f"n{len(nodes)}"; memo[e] = i
        label = e if isinstance(e,str) else e[0]; shared = share and e == ("-","sbp","dbp")
        nodes.append((i,label,shared))
        if not isinstance(e,str):
            for k in e[1:]: edges.append((i, add(k)))
        return i
    add(expr); graph("dag" if share else "tree", nodes, edges)
d = ("-","sbp","dbp")
expr = ("=","risk",("+",("*",d,d),("/",("[]","hr",("%",("+","head","7"),"8")),d)))
build(expr, False); build(expr, True)
