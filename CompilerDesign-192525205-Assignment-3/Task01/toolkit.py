"""Small parsing toolkit: FIRST/FOLLOW, LL(1), LR(0), SLR(1), LR(1), LALR(1)."""
EPS = "ε"
class Grammar:
    def __init__(self, text):
        self.P = []
        for line in text.strip().splitlines():
            h, b = line.split("->", 1)
            for alt in b.split(" | "):
                self.P.append((h.strip(), tuple(x for x in alt.split() if x != EPS)))
        self.N = list(dict.fromkeys(h for h, _ in self.P))
        self.T = list(dict.fromkeys(s for _, b in self.P for s in b if s not in self.N))
        self.S = self.N[0]
        self.first_follow()
    def seq_first(self, seq):
        out = set()
        for s in seq:
            f = self.FIRST[s] if s in self.N else {s}
            out |= f - {EPS}
            if EPS not in f: return out
        return out | {EPS}
    def first_follow(self):
        self.FIRST = {n: set() for n in self.N}; self.first_iter = []
        while True:
            ch = False
            for h, b in self.P:
                f = self.seq_first(b)
                if not f <= self.FIRST[h]: self.FIRST[h] |= f; ch = True
            self.first_iter.append({n: set(v) for n, v in self.FIRST.items()})
            if not ch: break
        self.FOLLOW = {n: set() for n in self.N}; self.FOLLOW[self.S] = {"$"}; self.follow_iter = []
        while True:
            ch = False
            for h, b in self.P:
                for i, s in enumerate(b):
                    if s in self.N:
                        f = self.seq_first(b[i+1:])
                        new = (f - {EPS}) | (self.FOLLOW[h] if EPS in f else set())
                        if not new <= self.FOLLOW[s]: self.FOLLOW[s] |= new; ch = True
            self.follow_iter.append({n: set(v) for n, v in self.FOLLOW.items()})
            if not ch: break
    def ll1(self):
        M = {}
        for h, b in self.P:
            f = self.seq_first(b)
            for t in (f - {EPS}) | (self.FOLLOW[h] if EPS in f else set()):
                M.setdefault((h, t), []).append(b)
        return M
    # ---------- LR ----------  item = (production, dot, lookahead or None)
    def aug(self):
        return [(self.S + "'", (self.S,))] + self.P
    def closure(self, items, lr1):
        P = self.aug(); C = set(items); todo = list(items)
        while todo:
            p, d, la = todo.pop(); body = P[p][1]
            if d < len(body) and body[d] in self.N:
                las = [None]
                if lr1:
                    f = self.seq_first(body[d+1:]); las = (f - {EPS}) | ({la} if EPS in f else set())
                for q, (h, _) in enumerate(P):
                    if h == body[d]:
                        for a in las:
                            if (q, 0, a) not in C: C.add((q, 0, a)); todo.append((q, 0, a))
        return frozenset(C)
    def states(self, lr1=False):
        P = self.aug(); start = self.closure({(0, 0, "$" if lr1 else None)}, lr1)
        S = [start]; idx = {start: 0}; goto = {}; i = 0
        while i < len(S):
            syms = list(dict.fromkeys(P[p][1][d] for p, d, _ in sorted(S[i], key=str) if d < len(P[p][1])))
            for x in sorted(syms, key=lambda s: (s not in self.N, s)):
                J = self.closure({(p, d+1, a) for p, d, a in S[i] if d < len(P[p][1]) and P[p][1][d] == x}, lr1)
                if J not in idx: idx[J] = len(S); S.append(J)
                goto[i, x] = idx[J]
            i += 1
        return S, goto
    def table(self, kind="slr"):
        P = self.aug(); S, goto = self.states(kind in ("lr1", "lalr"))
        if kind == "lalr":
            core = [frozenset((p, d) for p, d, _ in s) for s in S]; ids = {}
            for c in core: ids.setdefault(c, len(ids))
            m = [ids[c] for c in core]; new = [set() for _ in ids]
            for i, s in enumerate(S): new[m[i]] |= s
            S = new; goto = {(m[i], x): m[j] for (i, x), j in goto.items()}
        A, G = {}, {}
        def add(k, v):
            A.setdefault(k, [])
            if v not in A[k]: A[k].append(v)
        for (i, x), j in goto.items():
            if x in self.N: G[i, x] = j
            else: add((i, x), f"s{j}")
        for i, s in enumerate(S):
            for p, d, la in s:
                h, b = P[p]
                if d == len(b):
                    if p == 0: add((i, "$"), "acc"); continue
                    las = {"lr0": self.T + ["$"], "slr": self.FOLLOW[h]}.get(kind, [la])
                    for a in las: add((i, a), f"r{p}")
        return S, goto, A, G
    def conflicts(self, kind):
        S, _, A, _ = self.table(kind)
        return len(S), {k: v for k, v in A.items() if len(v) > 1}
    def item(self, p, d):
        h, b = self.aug()[p]
        return f"{h} → " + " ".join(b[:d] + ("•",) + b[d:])

def lr_parse(g, toks, kind="slr"):
    """returns (accepted, rows, tree)"""
    S, goto, A, G = g.table(kind); P = g.aug()
    toks = toks + ["$"]; st = [0]; sym = []; i = 0; rows = []
    while True:
        a = toks[i]; act = A.get((st[-1], a), [None])[0]
        cfg = [" ".join(f"{s}" for s in st), " ".join(x[0] for x in sym), " ".join(toks[i:])]
        if act is None:
            rows.append(cfg + [f"ERROR at token {i+1} '{a}'"]); return False, rows, None
        if act == "acc":
            rows.append(cfg + ["accept"]); return True, rows, sym[0]
        if act[0] == "s":
            rows.append(cfg + [f"shift {act[1:]}"]); st.append(int(act[1:])); sym.append((a, [])); i += 1
        else:
            h, b = P[int(act[1:])]
            rows.append(cfg + [f"reduce {h} → {' '.join(b) or EPS}"])
            kids = sym[len(sym)-len(b):] if b else []
            if b: del st[-len(b):]; del sym[-len(b):]
            sym.append((h, kids)); st.append(G[st[-1], h])

def ll_parse(g, toks):
    M = g.ll1(); toks = toks + ["$"]; st = ["$", g.S]; i = 0; rows = []
    while True:
        X, a = st[-1], toks[i]; cfg = [" ".join(st[::-1]), " ".join(toks[i:])]
        if X == "$" and a == "$": rows.append(cfg + ["accept"]); return True, rows
        if X in g.N and (X, a) in M:
            b = M[X, a][0]; rows.append(cfg + [f"{X} → {' '.join(b) or EPS}"]); st.pop(); st += b[::-1]
        elif X == a: rows.append(cfg + [f"match {a}"]); st.pop(); i += 1
        else: rows.append(cfg + [f"ERROR at token {i+1} '{a}'"]); return False, rows

def fmt(rows, head):
    w = [max(len(str(r[i])) for r in rows + [head]) for i in range(len(head))]
    return "\n".join("  ".join(str(c).ljust(w[i]) for i, c in enumerate(r)).rstrip() for r in [head] + rows)
def sets(d, g): return "\n".join(f"  {n:<5} {{ {' '.join(sorted(d[n]))} }}" for n in g.N)
