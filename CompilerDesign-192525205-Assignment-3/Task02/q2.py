from decl import *
t, tab, log, *_ = run("float a , b , c")
print("ANNOTATED PARSE TREE  float a, b, c"); print(text(t)); print("actions:", "; ".join(log)); print("symbol table:", tab); draw(t, "decl_tree")
draw(t, "flow", dep=graph(t, rules({}, []))[1])
print("\nTEST CASES")
for s in ("int x , y","float a , b","int a , a","float p , p , q","int m","float , a","int a b"):
    try:
        _, tab, log, *_ = run(s); print(f"  {s:<18} table={tab} errors={[m for m in log if m.startswith('error')]}")
    except SyntaxError as e: print(f"  {s:<18} {e}")
print("\nUNDECLARED USE")
_, tab, *_ = run("int x , y")
for name in ("x","z"): print(f"  lookup({name}) ->", tab.get(name, "error: undeclared identifier"))
print("\nACTION RUN BEFORE L.in IS COMPUTED")
tree = parse(G, lex("float a"))
nodes, edges = graph(tree, {k: v for k, v in rules({}, []).items() if G.P[k][0] != "D"})
try:
    for n, a in topo(nodes, edges):
        fn, deps = nodes[n, a]; n.val[a] = fn(*[x.val[y] for x, y in deps])
except KeyError as e: print("  evaluation fails: attribute", repr(e.args[0]) if isinstance(e.args[0], str) else e.args[0][1], "has no value (the rule L.in = T.type was removed)")

print("\nRIGHT-RECURSIVE  D -> T L ; L -> id R ; R -> , id R | ε   (float a, b, c)")
rg = Grammar('''D -> T L
T -> int | float
L -> id R
R -> , id R | ε''')
tab = {}
def add(n, ty): tab[n] = ty; return "added"
rr = {}
for i,(h,b) in enumerate(rg.P):
    if h == "D": rr[i] = [(2,"in",[(1,"type")], lambda t: t)]
    elif h == "T": rr[i] = [(0,"type",[], lambda i=i: {"int":"integer","float":"real"}[rg.P[i][1][0]])]
    elif h == "L": rr[i] = [(1,"entry",[(1,"lexval"),(0,"in")], add), (2,"in",[(0,"in")], lambda t: t)]
    elif b: rr[i] = [(2,"entry",[(2,"lexval"),(0,"in")], add), (3,"in",[(0,"in")], lambda t: t)]
t = parse(rg, lex("float a , b , c")); evaluate(t, rr); print(text(t)); print("symbol table:", tab)
