"""The expression SDD of Q1 (val and height), left- and right-recursive forms."""
import re
from engine import *
LG = Grammar('''E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( E ) | digit''')
RG = Grammar('''E -> T X
X -> + T X | - T X | ε
T -> F Y
Y -> * F Y | / F Y | ε
F -> ( E ) | digit''')
OPS = {"+": lambda a,b: a+b, "-": lambda a,b: a-b, "*": lambda a,b: a*b, "/": lambda a,b: a//b}
def lex(s):
    out = []
    for w in re.findall(r"\d|\S", s):
        if w.isdigit(): out.append(("digit", w))
        elif w in "+-*/()": out.append((w, w))
        else: raise SyntaxError(f"rejected: illegal character {w!r}")
    return out
def height_rule(g, i):
    n = len(g.P[i][1])
    if g.P[i][1] == ("digit",): return (0, "height", [], lambda: 0)
    deps = [(j+1, "height") for j, s in enumerate(g.P[i][1]) if s in g.N]
    return (0, "height", deps, lambda *h: 1 + max(h, default=0))
same = lambda x: x
L = {i: [height_rule(LG, i)] for i in range(len(LG.P))}
for i, (h, b) in enumerate(LG.P):
    if len(b) == 3 and b[1] in OPS: L[i].append((0, "val", [(1,"val"), (3,"val")], OPS[b[1]]))
    elif b == ("digit",): L[i].append((0, "val", [(1,"lexval")], int))
    elif b[0] == "(": L[i].append((0, "val", [(2,"val")], same))
    else: L[i].append((0, "val", [(1,"val")], same))
R = {i: [height_rule(RG, i)] for i in range(len(RG.P))}
for i, (h, b) in enumerate(RG.P):
    if h in ("E", "T"): R[i] += [(2, "inh", [(1,"val")], same), (0, "val", [(2,"syn")], same)]
    elif h in ("X", "Y"):
        if b: R[i] += [(3, "inh", [(0,"inh"), (2,"val")], OPS[b[0]]), (0, "syn", [(3,"syn")], same)]
        else: R[i].append((0, "syn", [(0,"inh")], same))
    elif b == ("digit",): R[i].append((0, "val", [(1,"lexval")], int))
    else: R[i].append((0, "val", [(2,"val")], same))
def run(expr, right=False):
    t = parse(RG if right else LG, lex(expr))
    nodes, edges, order = evaluate(t, R if right else L)
    nn = sum(1 for _ in walk(t))
    evals = sum(1 for n, a in order if a == "val")
    return t, t.val["val"], t.val["height"], nn, evals
