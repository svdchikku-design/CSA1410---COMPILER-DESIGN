"""Generic attribute-grammar engine: parse tree -> dependency graph -> topological evaluation."""
import subprocess
from toolkit import Grammar, lr_parse

class Node:
    def __init__(s, sym, kids=(), lex=None):
        s.sym, s.kids, s.lex, s.val, s.prod = sym, list(kids), lex, {}, None

def parse(g, tokens):
    """tokens = [(kind, lexeme)]; returns the parse tree (LALR(1) table of the toolkit)."""
    ok, rows, t = lr_parse(g, [k for k, _ in tokens], "lalr")
    if not ok: raise SyntaxError("rejected: " + rows[-1][-1])
    it = iter(tokens)
    def build(n):
        sym, kids = n
        if sym not in g.N:
            return Node(sym, lex=next(it)[1])
        node = Node(sym, [build(k) for k in kids])
        node.prod = next(i for i, (h, b) in enumerate(g.P) if h == sym and list(b) == [k[0] for k in kids])
        return node
    return build(t)

def walk(n):
    yield n
    for k in n.kids: yield from walk(k)

def graph(tree, rules):
    """rules[prod] = [(target_position, attr, [(position, attr)...], function)], position 0 = head."""
    nodes, edges = {}, []
    for n in walk(tree):
        if n.lex is not None and n.sym in ("digit", "id", "num"):
            nodes[n, "lexval"] = (lambda n=n: n.lex, [])
        for tgt, attr, deps, fn in rules.get(n.prod, []):
            at = [n] + n.kids
            d = [(at[i], a) for i, a in deps]
            nodes[at[tgt], attr] = (fn, d)
            edges += [(x, (at[tgt], attr)) for x in d]
    return nodes, edges

def topo(nodes, edges, pick=min):
    """Kahn's algorithm. Raises ValueError on a cycle. pick chooses among the ready nodes."""
    keys = list(nodes); idx = {k: i for i, k in enumerate(keys)}
    indeg = [0]*len(keys); succ = [[] for _ in keys]
    for a, b in edges: succ[idx[a]].append(idx[b]); indeg[idx[b]] += 1
    ready = [i for i, d in enumerate(indeg) if d == 0]; order = []
    while ready:
        i = pick(ready); ready.remove(i); order.append(keys[i])
        for j in succ[i]:
            indeg[j] -= 1
            if not indeg[j]: ready.append(j)
    if len(order) != len(keys): raise ValueError("cycle detected in dependency graph")
    return order

def evaluate(tree, rules, pick=min):
    nodes, edges = graph(tree, rules)
    order = topo(nodes, edges, pick)
    for node, attr in order:
        fn, deps = nodes[node, attr]
        node.val[attr] = fn(*[n.val[a] for n, a in deps])
    return nodes, edges, order

def text(n, pre="", last=True, top=True):
    label = n.sym if n.lex is None or n.lex == n.sym else f"{n.sym}({n.lex})"
    at = " ".join(f"{a}={v}" for a, v in n.val.items() if a != "lexval")
    out = [label + ("  [" + at + "]" if at else "") if top else pre + ("`- " if last else "|- ") + label + ("  [" + at + "]" if at else "")]
    child = "" if top else pre + ("   " if last else "|  ")
    for i, k in enumerate(n.kids): out.append(text(k, child, i == len(n.kids)-1, False))
    return "\n".join(out)

def draw(tree, name, dep=None, order=None):
    """annotated tree; with dep edges, draws the dependency graph on top of it, numbered."""
    ids = {n: f"n{i}" for i, n in enumerate(walk(tree))}
    num = {k: i+1 for i, k in enumerate(order or [])}
    out = ["digraph G{ranksep=.35;nodesep=.2;node[shape=box,style=rounded,fontname=Helvetica,fontsize=11];"]
    for n, i in ids.items():
        lab = n.sym if n.lex is None or n.lex == n.sym else f"{n.sym} {n.lex}"
        for a, v in n.val.items():
            if a != "lexval": lab += f"\\n{a}={v}" + (f"  ({num[n,a]})" if (n, a) in num else "")
        if (n, "lexval") in num: lab += f"\\n({num[n,'lexval']})"
        out.append(f'{i}[label="{lab}"];')
        for k in n.kids: out.append(f'{i}->{ids[k]}[dir=none,color=gray{",style=dashed" if dep else ""}];')
    for (a, _), (b, _) in dep or []:
        if a is not b: out.append(f"{ids[a]}->{ids[b]}[color=red,constraint=false];")
    out.append("}")
    open(name+".dot", "w").write("\n".join(out))
    subprocess.run(["dot", "-Tpng", "-Gdpi=140", name+".dot", "-o", f"outputs/{name}.png"], check=True)
