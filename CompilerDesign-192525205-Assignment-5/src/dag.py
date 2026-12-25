"""DAG of a basic block: value numbering, identities, folding, dead-node removal."""
from tac import *
class Node:
    def __init__(s, op, kids=(), leaf=None): s.op, s.kids, s.leaf, s.names = op, list(kids), leaf, []
def build(block, effort=None):
    nodes, table, cur, log = [], {}, {}, []
    def leaf(x):
        if isinstance(x, int): key = ("const", x)
        else:
            if x in cur: return cur[x]
            key = ("var", x)
        if key not in table: table[key] = Node(key[0], leaf=x); nodes.append(table[key])
        return table[key]
    def const(n): return n.leaf if n.op == "const" else None
    for i in block:
        if effort is not None: effort[0] += 1
        if i.kind == "copy": n = leaf(i.a)
        else:
            op = "[]" if i.kind == "load" else i.op
            x = leaf(i.b) if i.kind == "load" else leaf(i.a)
            y = leaf(i.a) if i.kind == "load" else leaf(i.b)
            a, b = const(x), const(y)
            if op in OPS and a is not None and b is not None and not (op == "/" and b == 0): n = leaf(arith(op, a, b)); log.append(f"{i.dst}: constant folding -> {n.leaf}")
            elif (op in "+-" and b == 0) or (op in "*/" and b == 1): n = x; log.append(f"{i.dst}: algebraic identity ({i})")
            elif (op == "+" and a == 0) or (op == "*" and a == 1): n = y; log.append(f"{i.dst}: algebraic identity ({i})")
            else:
                if op == "*" and b == 2: log.append(f"{i.dst}: strength reduction possible ({i.a} * 2 = {i.a} + {i.a})")
                ids = (id(x), id(y))
                if op in ("+","*"): ids = tuple(sorted(ids))
                key = (op,) + ids
                if key in table: n = table[key]; log.append(f"{i.dst}: common sub-expression ({i})")
                else: n = table[key] = Node(op, [x, y]); nodes.append(n)
        old = cur.get(i.dst)
        if old and i.dst in old.names: old.names.remove(i.dst)
        cur[i.dst] = n; n.names.append(i.dst)
    return nodes, cur, log
def optimise(block, live_out, effort=None, fresh=None):
    nodes, cur, log = build(block, effort)
    needed, order = set(), []
    def visit(n):                        # operands first: a valid topological order
        if id(n) in needed: return
        needed.add(id(n))
        for k in n.kids: visit(k)
        order.append(n)
    for n in nodes:                      # creation order keeps the source order where possible
        if any(x in live_out for x in n.names) or n.op == "/": visit(n)
    order.sort(key=nodes.index)
    fresh = fresh or [0]
    used = {x for i in block for x in uses_of(i) + [i.dst] if x}
    place = {}
    def new_temp():
        while True:
            fresh[0] += 1; t = f"t{fresh[0]}"
            if t not in used: return t
    out, copies = [], []
    # a variable's entry value that is still needed must be saved before the variable is overwritten
    targets = {x for x in live_out if x in cur}
    for n in order:
        if n.op != "var" or n.leaf not in targets or cur[n.leaf] is n: continue
        new = cur[n.leaf]
        read_later = new.op not in ("var","const") and any(n in m.kids for m in order[order.index(new)+1:])
        if read_later or any(y in live_out for y in n.names):
            t = new_temp(); out.append(I("copy", t, n.leaf)); place[id(n)] = t
    for n in order:
        if n.op in ("var","const"): place.setdefault(id(n), n.leaf); continue
        names = [x for x in n.names if x in live_out]
        name = names[0] if names else (next((x for x in n.names if is_temp(x)), None) or new_temp())
        # the chosen name must not hold another value that is still to be read
        later = order[order.index(n)+1:]
        if any(m.op == "var" and m.leaf == name and place.get(id(m)) == name and (any(m in q.kids for q in later) or any(y in live_out for y in m.names)) for m in order): name = new_temp()
        a, b = (place[id(k)] for k in n.kids)
        out.append(I("load", name, b, a) if n.op == "[]" else I("bin", name, a, b, n.op)); place[id(n)] = name
    for n in order:
        for x in n.names:
            if x in live_out and place[id(n)] != x: out.append(I("copy", x, place[id(n)]))
    removed = len(block) - len(out)
    return out, log, nodes, removed
