"""Bit-vector data-flow analysis: live variables and available expressions, sweeps and worklist."""
from tac import *
class Counter:
    def __init__(s): s.ops = s.visits = s.sweeps = 0
def variables(code): return sorted({x for i in code for x in uses_of(i) + ([i.dst] if i.dst else [])})
def expressions(code): return sorted({(i.op, str(i.a), str(i.b)) for i in code if i.kind == "bin"})
def use_def(code, B, V):
    bit = {v: 1 << k for k, v in enumerate(V)}; use, deff = [], []
    for s, e in B:
        u = d = 0
        for i in code[s-1:e]:
            for x in uses_of(i):
                if not d & bit[x]: u |= bit[x]
            if i.dst: d |= bit[i.dst]
        use.append(u); deff.append(d)
    return use, deff, bit
def gen_kill(code, B, E):
    bit = {e: 1 << k for k, e in enumerate(E)}
    touching = {}
    for e in E:
        for x in e[1:]: touching[x] = touching.get(x, 0) | bit[e]
    gen, kill = [], []
    for s, e in B:
        g = k = 0
        for i in code[s-1:e]:
            if i.kind == "bin": x = bit[i.op, str(i.a), str(i.b)]; g |= x; k &= ~x
            if i.dst: g &= ~touching.get(i.dst, 0); k |= touching.get(i.dst, 0)
        gen.append(g); kill.append(k)
    return gen, kill, bit
def solve(n, succ, pred, gen, kill, backward, union, full, boundary, worklist, trace=None, exits=()):
    """backward: live variables. forward with intersection: available expressions."""
    c = Counter()
    near, far = (succ, pred) if backward else (pred, succ)
    IN = [0]*n; OUT = [0 if union else full for _ in range(n)]     # IN = joined side, OUT = transferred side
    def visit(b):
        c.visits += 1
        if backward: at_boundary = not near[b]
        else: at_boundary = b == 0
        if at_boundary: join = boundary
        else:
            join = 0 if union else full
            if backward and b in exits: join |= boundary        # a way out besides the successor blocks
            for j in near[b]:
                join = (join | OUT[j]) if union else (join & OUT[j]); c.ops += 1
        IN[b] = join
        new = gen[b] | (join & ~kill[b]); c.ops += 3
        changed = new != OUT[b]; OUT[b] = new; return changed
    if worklist:
        pending = set(range(n))
        while pending:
            b = max(pending) if backward else min(pending); pending.remove(b)
            if visit(b): pending |= set(far[b])
    else:
        changed = True
        while changed:
            c.sweeps += 1; changed = False
            for b in range(n): changed |= visit(b)
            if trace is not None: trace.append([(IN[b], OUT[b]) for b in range(n)])
    return IN, OUT, c
def exit_blocks(code, B):
    """blocks from which control can leave the program: jump past the end, or fall off the end"""
    n = len(code)
    return {b for b, (s, e) in enumerate(B) if (code[e-1].target or 0) > n or (e == n and code[e-1].kind != "goto")}
def live(code, exit_live, worklist=False, trace=None):
    B, succ, pred = flow(code); V = sorted(set(variables(code)) | set(exit_live))
    use, deff, bit = use_def(code, B, V)
    boundary = sum(bit[x] for x in exit_live)
    out_, in_, c = solve(len(B), succ, pred, use, deff, True, True, 0, boundary, worklist, trace, exit_blocks(code, B))
    names = lambda m: {v for v in V if m & bit[v]}
    return [names(x) for x in in_], [names(x) for x in out_], c, (B, V, use, deff, names)
def available(code, worklist=False):
    B, succ, pred = flow(code); E = expressions(code)
    gen, kill, bit = gen_kill(code, B, E)
    IN, OUT, c = solve(len(B), succ, pred, gen, kill, False, False, (1 << len(E))-1, 0, worklist)
    names = lambda m: {e for e in E if m & bit[e]}
    return [names(x) for x in IN], [names(x) for x in OUT], c
def remove(code, keep):
    """delete instructions and renumber jump targets"""
    new, n = {}, 1
    for k in range(1, len(code)+2):
        new[k] = n
        if k <= len(code) and keep[k-1]: n += 1
    out = []
    for k, i in enumerate(code):
        if keep[k]:
            j = I(i.kind, i.dst, i.a, i.b, i.op, new[i.target] if i.target else None); out.append(j)
    return out
def dead_code(code, exit_live, effort=None):
    while True:
        _, out, c, (B, V, *_) = live(code, exit_live, worklist=True)
        if effort is not None: effort[0] += c.ops + len(code)
        keep = [True]*len(code)
        for b, (s, e) in enumerate(B):
            alive = set(out[b])
            for k in range(e, s-1, -1):
                i = code[k-1]
                if i.dst and i.dst not in alive and not (i.kind == "bin" and i.op == "/"): keep[k-1] = False; continue
                if i.dst: alive.discard(i.dst)
                alive |= set(uses_of(i))
        if all(keep): return code
        code = remove(code, keep)
def global_cse(code, effort=None):
    IN, _, c = available(code, worklist=True); B, _, _ = flow(code)
    if effort is not None: effort[0] += c.ops + 2*len(code)
    redundant = {}
    for b, (s, e) in enumerate(B):
        have = set(IN[b])
        for k in range(s, e+1):
            i = code[k-1]
            if i.kind == "bin":
                key = (i.op, str(i.a), str(i.b))
                if key in have: redundant[k] = key
                have.add(key)
            if i.dst: have = {x for x in have if i.dst not in x[1:]}
    if not redundant: return code
    name = {key: f"u{n}" for n, key in enumerate(sorted(set(redundant.values())), 1)}
    out, new = [], {}
    for k, i in enumerate(code, 1):
        new[k] = len(out)+1
        key = (i.op, str(i.a), str(i.b)) if i.kind == "bin" else None
        if k in redundant: out.append(I("copy", i.dst, name[key]))
        elif key in name:
            out.append(I("bin", name[key], i.a, i.b, i.op)); out.append(I("copy", i.dst, name[key]))
        else: out.append(I(i.kind, i.dst, i.a, i.b, i.op, i.target))
    new[len(code)+1] = len(out)+1
    for i in out:
        if i.target: i.target = new[i.target]
    return out
