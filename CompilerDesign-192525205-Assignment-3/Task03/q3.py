import random
from engine import *
from exprsdd import LG, L, lex
import decl
def name(k, tree):
    n, a = k
    same = [m for m in walk(tree) if m.sym == n.sym]
    base = n.sym + (str(same.index(n)+1) if len(same) > 1 else "") + (f"({n.lex})" if n.lex else "")
    return f"{base}.{a}"
def orders(nodes, edges, limit=100000):
    out, keys = [], list(nodes)
    pred = {k: {a for a, b in edges if b == k} for k in keys}
    def go(done, seq):
        if len(out) >= limit: return
        if len(seq) == len(keys): out.append(seq); return
        for k in keys:
            if k not in done and pred[k] <= done: go(done | {k}, seq + [k])
    go(set(), []); return out
valonly = {i: [r for r in v if r[1] == "val"] for i, v in L.items()}
for label, tree, rl, out in (("float a, b", parse(decl.G, decl.lex("float a , b")), None, "dep_decl"),
                             ("2+3*4", parse(LG, lex("2+3*4")), valonly, "dep_expr")):
    if rl is None:
        table = {}; rl = decl.rules(table, [])
    nodes, edges = graph(tree, rl)
    a = topo(nodes, edges, min); b = topo(nodes, edges, max)
    print(f"DEPENDENCY GRAPH  {label}: {len(nodes)} attribute instances, {len(edges)} edges")
    print("  edges:", ", ".join(f"{name(x,tree)}→{name(y,tree)}" for x, y in edges))
    print("  order A:", " , ".join(name(k,tree) for k in a))
    print("  order B:", " , ".join(name(k,tree) for k in b))
    results = set()
    every = orders(nodes, edges, 2000)
    for o in every[:200]:
        if "expr" in out:
            for n, at in o:
                fn, deps = nodes[n, at]; n.val[at] = fn(*[x.val[y] for x, y in deps])
            results.add(tree.val["val"])
    if "expr" in out: print(f"  valid orders enumerated (cap 2000): {len(every)}; root value over 200 of them: {results}")
    else:
        print(f"  valid orders: {len(every)}")
        for o in every: table.clear(); [n.val.__setitem__(at, nodes[n,at][0](*[x.val[y] for x,y in nodes[n,at][1]])) for n,at in o]; results.add(tuple(sorted(table.items())))
        print(f"  distinct symbol tables over all orders: {len(results)} {results}")
    evaluate(tree, rl); draw(tree, out, dep=edges, order=a)
    print()
print("CYCLIC SDD:  A -> B   A.s = B.i ;  B.i = A.s + 1")
g = Grammar("A -> B\nB -> b")
t = parse(g, [("b","b")])
try: evaluate(t, {0: [(0,"s",[(1,"i")], lambda x: x), (1,"i",[(0,"s")], lambda x: x+1)]})
except ValueError as e: print("  ", e)
