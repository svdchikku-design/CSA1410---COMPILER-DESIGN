import re, random, sys, tracemalloc
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from engine import *
G = Grammar('''S -> id = E
E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( E ) | id''')
class A:
    __slots__ = ("op","l","r")
    def __init__(s, op, l=None, r=None): s.op, s.l, s.r = op, l, r
    def __str__(s): return s.op if s.l is None else f"({s.op} {s.l} {s.r})"
log = []
def mkNode(op, l, r): n = A(op, l, r); log.append(f"mkNode('{op}', {l}, {r})"); return n
def mkLeaf(x): log.append(f"mkLeaf(id, {x})"); return A(x)
rules = {}
for i,(h,b) in enumerate(G.P):
    if h == "S": rules[i] = [(0,"node",[(1,"lexval"),(3,"node")], lambda x, e: mkNode("=", mkLeaf(x), e))]
    elif len(b) == 3 and b[1] in "+-*/": rules[i] = [(0,"node",[(1,"node"),(3,"node")], lambda l, r, op=b[1]: mkNode(op, l, r))]
    elif b == ("id",): rules[i] = [(0,"node",[(1,"lexval")], mkLeaf)]
    elif b[0] == "(": rules[i] = [(0,"node",[(2,"node")], lambda x: x)]
    else: rules[i] = [(0,"node",[(1,"node")], lambda x: x)]
def lex(s): return [("id" if w.isalnum() else w, w) for w in re.findall(r"\w+|\S", s)]
def size(a): return 0 if a is None else 1 + size(a.l) + size(a.r)
def bottom_up(s):
    t = parse(G, lex(s))
    # evaluate children before parents (post-order), which is the reduction order of an LR parser
    def post(n):
        for k in n.kids: post(k)
        if n.prod is not None:
            for _, attr, deps, fn in rules[n.prod]: n.val[attr] = fn(*[([n]+n.kids)[i].val.get(a, ([n]+n.kids)[i].lex) for i,a in deps])
    post(t); return t, t.val["node"]
def top_down(s):
    """right-recursive grammar: E -> T E' ; E'.inh carries the tree built so far"""
    t = [w for _,w in lex(s)] + ["$"]; i = 0
    def nxt():
        nonlocal i; i += 1; return t[i-1]
    def Ep(inh, sub, ops):
        if t[i] in ops:
            op = nxt(); r = sub(); return Ep(A(op, inh, r), sub, ops)
        return inh
    def E(): return Ep(T(), T, "+-")
    def T(): return Ep(F(), F, "*/")
    def F():
        x = nxt()
        if x == "(": e = E(); nxt(); return e
        return A(x)
    x = nxt(); nxt(); return A("=", A(x), E())
t, ast = bottom_up("a=b+c*d")
print("STEP BY STEP  a = b + c * d"); print("\n".join(f"  {i}. {m}" for i,m in enumerate(log,1)))
print("\nPARSE TREE"); 
for n in walk(t): n.val.clear()
print(text(t)); print("\nAST:", ast)
draw(t, "parse")
out = ["digraph G{node[shape=box,style=rounded,fontname=Helvetica];"]; c = [0]
def d(a):
    k = c[0]; c[0] += 1; out.append(f'n{k}[label="{a.op}"];')
    for x in (a.l, a.r):
        if x: out.append(f"n{k}->n{d(x)};")
    return k
d(ast); open("ast.dot","w").write("\n".join(out)+"}"); subprocess.run(["dot","-Tpng","-Gdpi=140","ast.dot","-o","outputs/ast.png"],check=True)
print("\nNODE COUNTS (parse tree counts every non-terminal and terminal leaf)")
print(f"  {'input':<22}{'parse':<7}{'AST':<6}{'ratio':<7}same AST top-down")
rows = []
for s in ("a=b","a=b+c","a=b+c*d","a=b+c*d+e","a=b+c*d+e*f","a=b+c*d+e*f+g","a=(b+c)*(d+e)*f","a=((((b))))"):
    log.clear(); t, ast = bottom_up(s); p = sum(1 for _ in walk(t)); q = size(ast); rows.append((s,p,q))
    print(f"  {s:<22}{p:<7}{q:<6}{p/q:<7.2f}{str(ast) == str(top_down(s))}")
rng = random.Random(1)
def rexp(d):
    if d > 4 or rng.random() < .3: return rng.choice("abcde")
    e = rexp(d+1) + rng.choice("+-*/") + rexp(d+1); return f"({e})" if rng.random() < .5 else e
print("  500 random inputs: top-down and bottom-up ASTs identical:", sum(str(bottom_up("x="+e)[1]) == str(top_down("x="+e)) for e in (rexp(0) for _ in range(500))), "/ 500")
sys.setrecursionlimit(20000)
print("\nMEMORY HELD (tracemalloc)")
mem = []
for n in (10,100,500,1000):
    s = "x=" + "+".join("a*b" for _ in range(n)); log.clear()
    tracemalloc.start(); t = parse(G, lex(s)); tree_b = tracemalloc.get_traced_memory()[0]; tracemalloc.stop()
    tracemalloc.start(); a = top_down(s); ast_b = tracemalloc.get_traced_memory()[0]; tracemalloc.stop()
    mem.append((n, sum(1 for _ in walk(t)), size(a), tree_b/1024, ast_b/1024))
    print(f"  terms={n:<5} parse nodes={mem[-1][1]:<6} AST nodes={mem[-1][2]:<6} parse tree {tree_b/1024:8.1f} KB   AST {ast_b/1024:7.1f} KB")
plt.figure(figsize=(7,3.2)); x=range(len(rows)); plt.plot(x,[r[1] for r in rows],"o-",label="parse tree"); plt.plot(x,[r[2] for r in rows],"s-",label="AST")
plt.xticks(x,[r[0] for r in rows],rotation=25,ha="right",fontsize=8); plt.ylabel("nodes"); plt.legend(); plt.tight_layout(); plt.savefig("outputs/growth.png",dpi=150)
