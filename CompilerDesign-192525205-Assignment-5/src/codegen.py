"""Simple code generator with register and address descriptors, plus target interpreter."""
from tac import *
from flow import live
class Gen:
    def __init__(s, k, policy="nextuse"):
        s.k, s.policy = k, policy
        s.code, s.labels, s.trace = [], {}, []
        s.loads = s.stores = s.spills = 0; s.used = set(); s.clock = 0; s.first_spill = None; s.max_live = 0
    def emit(s, op, a=None, b=None):
        s.code.append((op, a, b))
        if op == "LD" and isinstance(b, str) and not b.startswith(("#","R")): s.loads += 1
        if op == "ST": s.stores += 1
    # ---- descriptors ----
    def reset(s): s.reg = [set() for _ in range(s.k)]; s.fresh_in_reg = set(); s.stamp = [0]*s.k
    def where(s, x):
        return next((r for r in range(s.k) if x in s.reg[r]), None)
    def touch(s, r): s.clock += 1; s.stamp[r] = s.clock; s.used.add(r)
    def needs_store(s, r, state):
        return [x for x in s.reg[r] if x in s.fresh_in_reg and state.get(x, (False, None))[0]]
    def free(s, x):
        for r in s.reg: r.discard(x)
    def get_reg(s, state, pinned, at):
        for r in range(s.k):
            if r not in pinned and not any(state.get(x, (False, None))[0] for x in s.reg[r]):
                s.reg[r].clear(); return r
        cand = [r for r in range(s.k) if r not in pinned]
        if not cand: raise RuntimeError("not enough registers")
        if s.policy == "lru": victim = min(cand, key=lambda r: s.stamp[r])
        else:
            def rank(r):
                dist = min((state[x][1] if state.get(x, (False,None))[1] is not None else 10**6) for x in s.reg[r] if state.get(x,(False,None))[0])
                return (bool(s.needs_store(r, state)), -dist, r)   # in memory first, then farthest use, then lowest number
            victim = min(cand, key=rank)
        for x in s.needs_store(victim, state):
            s.emit("ST", x, f"R{victim}"); s.fresh_in_reg.discard(x); s.spills += 1
            if s.first_spill is None: s.first_spill = f"{at}  (spills {x})"
        s.reg[victim].clear(); return victim
    def operand(s, x):
        if isinstance(x, int): return f"#{x}"
        r = s.where(x); return f"R{r}" if r is not None else x
    def load(s, x, state, pinned, at):
        r = s.where(x) if isinstance(x, str) else None
        if r is None:
            r = s.get_reg(state, pinned, at); s.emit("LD", f"R{r}", s.operand(x))
            if isinstance(x, str): s.reg[r] = {x}
        s.touch(r); return r
    def define(s, x, r, new_register=True):
        s.free(x)
        if new_register: s.reg[r] = {x}
        else: s.reg[r].add(x)
        s.fresh_in_reg.add(x); s.touch(r)
    # ---- one block ----
    def block(s, code, live_out, first):
        s.reset(); after, before = next_use(code, live_out)
        def store_all():
            for x in sorted(live_out):
                if x in s.fresh_in_reg and s.where(x) is not None:
                    s.emit("ST", x, f"R{s.where(x)}"); s.fresh_in_reg.discard(x)
        for n, i in enumerate(code):
            state = dict(before[n]); at = f"({first+n}) {i}"
            def nxt(x):
                if x in state and state[x][0]: return
            if i.kind in ("goto","if"):
                store_all()
                if i.kind == "goto": s.emit("JMP", f"B{i.target}")
                else:
                    r = s.where(i.a) if isinstance(i.a, str) else None
                    if r is None:
                        r = s.get_reg(state, {s.where(i.b)} - {None} if isinstance(i.b, str) and s.k > 1 else set(), at); s.emit("LD", f"R{r}", s.operand(i.a))
                    s.used.add(r); other = s.operand(i.b); s.emit("SUB", f"R{r}", other); s.reg[r] = set()
                    for j in {"<":["JLT"], ">":["JGT"], "==":["JEQ"], ">=":["JGT","JEQ"], "<=":["JLT","JEQ"], "!=":["JLT","JGT"]}[i.op]:
                        s.emit(j, f"R{r}", f"B{i.target}")
            elif i.kind == "copy":
                if isinstance(i.a, str):
                    r = s.load(i.a, state, set(), at); s.define(i.dst, r, new_register=False)
                else:
                    s.free(i.dst); r = s.get_reg(state, set(), at); s.emit("LD", f"R{r}", f"#{i.a}"); s.define(i.dst, r)
            elif i.kind == "load":
                ri = s.load(i.a, state, set(), at)
                live_after = after[n]
                st = dict(state); 
                if not live_after.get(i.a, (False,None))[0]: st[i.a] = (False, None)
                r = s.get_reg(st, set(), at) if live_after.get(i.a,(False,None))[0] else ri
                s.emit("LD", f"R{r}", f"{i.b}(R{ri})"); s.loads += 1; s.define(i.dst, r)
            else:
                pinned = {s.where(i.b)} - {None} if isinstance(i.b, str) and s.k > 1 else set()
                ry = s.load(i.a, state, pinned, at)
                keep = [x for x in s.reg[ry] if x != i.dst and after[n].get(x, state.get(x, (False,None)))[0]]
                if keep:                                   # the register will be overwritten
                    lost = [x for x in keep if x in s.fresh_in_reg]
                    if lost:
                        spare = next((r for r in range(s.k) if r != ry and r not in pinned and not any(state.get(x,(False,None))[0] for x in s.reg[r])), None)
                        if spare is not None:
                            s.emit("LD", f"R{spare}", f"R{ry}"); s.reg[spare] = set(s.reg[ry]); s.touch(spare)
                        else:
                            for x in lost:
                                s.emit("ST", x, f"R{ry}"); s.fresh_in_reg.discard(x); s.spills += 1
                                if s.first_spill is None: s.first_spill = f"{at}  (spills {x})"
                s.emit(OPS[i.op], f"R{ry}", s.operand(i.b)); s.define(i.dst, ry)
            s.max_live = max(s.max_live, len({x for x,(l,u) in (before[n+1] if n+1 < len(code) else {v:(True,None) for v in live_out}).items() if l and x.startswith(("t","p"))}))
            s.trace.append((at, len(s.code), " ".join(f"R{r}={{{','.join(sorted(v))}}}" for r, v in enumerate(s.reg)),
                            "  ".join(f"{x}@" + "/".join([f"R{r}" for r in range(s.k) if x in s.reg[r]] + ([] if x in s.fresh_in_reg else ["mem"])) for x in sorted({y for v in s.reg for y in v} | s.fresh_in_reg) )))
        if not code or code[-1].kind not in ("goto","if"): store_all()
def generate(code, k, exit_live=None, policy="nextuse"):
    B = blocks(code); g = Gen(k, policy)
    if exit_live is None: exit_live = {x for i in code for x in ([i.dst] if i.dst else []) if not is_temp(x)}
    program_names = {x for i in code for x in uses_of(i) + ([i.dst] if i.dst else []) if not is_temp(x)}
    _, out, _, _ = live(code, exit_live) if code else (None, [], None, (None,)*5)
    for b, (s, e) in enumerate(B):
        g.labels[f"B{s}"] = len(g.code)
        keep = set(out[b]) if code else set()
        g.block(code[s-1:e], keep, s)
    g.labels[f"B{len(code)+1}"] = len(g.code)
    return g
def naive(code):
    g = Gen(1); g.reset(); starts = {s for s, e in blocks(code)}
    for n, i in enumerate(code, 1):
        if n in starts: g.labels[f"B{n}"] = len(g.code)
        op = lambda x: f"#{x}" if isinstance(x, int) else x
        if i.kind == "goto": g.emit("JMP", f"B{i.target}")
        elif i.kind == "if":
            g.emit("LD","R0",op(i.a)); g.emit("SUB","R0",op(i.b))
            for j in {"<":["JLT"], ">":["JGT"], "==":["JEQ"], ">=":["JGT","JEQ"], "<=":["JLT","JEQ"], "!=":["JLT","JGT"]}[i.op]: g.emit(j,"R0",f"B{i.target}")
        elif i.kind == "copy": g.emit("LD","R0",op(i.a)); g.emit("ST", i.dst, "R0")
        elif i.kind == "load": g.emit("LD","R0",op(i.a)); g.emit("LD","R0",f"{i.b}(R0)"); g.emit("ST", i.dst, "R0"); g.loads += 1
        else: g.emit("LD","R0",op(i.a)); g.emit(OPS[i.op],"R0",op(i.b)); g.emit("ST", i.dst, "R0")
    g.labels[f"B{len(code)+1}"] = len(g.code); g.used = {0}; return g
def cost(ins):
    op, a, b = ins
    if op == "ST": return 2
    if op.startswith("J"): return 1
    return 1 + (0 if b.startswith(("R","#")) else 1)
def total_cost(g): return sum(map(cost, g.code))
def peephole(g):
    """(a) store then load of the same place  (b) jump to the next instruction  (c) ADD #0 / MUL #1"""
    while True:
        targets = set(g.labels.values()); drop = None
        for k, (op, a, b) in enumerate(g.code):
            if op in ("ADD","SUB") and b == "#0" or op in ("MUL","DIV") and b == "#1":
                if not (k+1 < len(g.code) and g.code[k+1][0].startswith("J") and g.code[k+1][0] != "JMP"): drop = k; break
            if op == "JMP" and g.labels[a] == k+1: drop = k; break
            if op == "ST" and k+1 < len(g.code) and k+1 not in targets and g.code[k+1][0] == "LD" and g.code[k+1][2] == a:
                if g.code[k+1][1] == b: drop = k+1; break
                g.code[k+1] = ("LD", g.code[k+1][1], b)
        if drop is None: return g
        del g.code[drop]; g.labels = {n: (p-1 if p > drop else p) for n, p in g.labels.items()}
def listing(g):
    at = {}
    for n, p in g.labels.items(): at.setdefault(p, []).append(n)
    out = []
    for k, (op, a, b) in enumerate(g.code):
        for n in at.get(k, []): out.append(n + ":")
        out.append(f"    {op:<4}{a}" + (f", {b}" if b is not None else ""))
    return "\n".join(out)
def execute(g, env, limit=200000):
    mem = dict(env); R = {}; pc = 0; count = spent = 0
    def val(x):
        if x.startswith("#"): return int(x[1:])
        if x.startswith("R") and x[1:].isdigit(): return R.get(x, 0)
        if "(" in x:
            arr, r = x[:-1].split("("); return mem[arr][R[r]//4]
        return mem.get(x, 0)
    while pc < len(g.code):
        op, a, b = g.code[pc]; spent += cost(g.code[pc]); pc += 1; count += 1
        if count > limit: raise RuntimeError("did not stop")
        if op == "LD": R[a] = val(b)
        elif op == "ST": mem[a] = val(b)
        elif op == "JMP": pc = g.labels[a]
        elif op in ("JLT","JGT","JEQ"):
            v = R[a]
            if (op == "JLT" and v < 0) or (op == "JGT" and v > 0) or (op == "JEQ" and v == 0): pc = g.labels[b]
        else: R[a] = arith({v:k for k,v in OPS.items()}[op], R.get(a,0), val(b))
    mem["#executed"] = count; mem["#cost"] = spent
    return mem
