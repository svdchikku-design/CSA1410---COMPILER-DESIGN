import sys, time, random, tracemalloc
from toolkit import *
from redesign import parse, BINARY
g = Grammar('''B -> A B1
B1 -> or A B1 | xor A B1 | ε
A -> N A1
A1 -> and N A1 | ε
N -> not N | ( B ) | id''')
M = g.ll1()
def original(t):                      # Q2 recursive descent, recogniser
    t = t + ["$"]; i = 0
    def eat(x):
        nonlocal i
        if t[i] != x: raise SyntaxError(i)
        i += 1
    def B():
        A()
        while t[i] in ("or","xor"): eat(t[i]); A()
    def A():
        N()
        while t[i] == "and": eat("and"); N()
    def N():
        if t[i] == "not": eat("not"); N()
        elif t[i] == "(": eat("("); B(); eat(")")
        else: eat("id")
    B()
    if t[i] != "$": raise SyntaxError(i)
def table(t):                         # Q2 table-driven LL(1), explicit stack
    t = t + ["$"]; st = ["$","B"]; i = 0; d = 0
    while st:
        X = st.pop(); a = t[i]
        if X in g.N: st += M[X,a][0][::-1]
        else:
            assert X == a; i += 1
        if len(st) > d: d = len(st)
    return d
def nested(n): return ["(", "id", "or"]*n + ["id"] + [")"]*n
print("A. DIAGNOSIS")
lo, hi = 1, 5000
while lo < hi:
    mid = (lo+hi+1)//2
    try: original(nested(mid)); lo = mid
    except RecursionError: hi = mid-1
print(f"  recursive descent: deepest nesting parsed = {lo} (Python recursion limit {sys.getrecursionlimit()}, 3 frames per level); required 100000")
print(f"  LL(1) table parser at depth 100000: maximum stack {table(nested(100000))} entries")
def measure(f, t):
    best = 1e9
    for _ in range(5):
        a = time.perf_counter(); f(t); best = min(best, time.perf_counter()-a)
    tracemalloc.start(); f(t); peak = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
    return best*1000, peak/1e6
print("\nE. DEPTH, TIME AND PARSER MEMORY (best of 5; memory excludes the input token list)")
rows = []
for n in (100, 300, 1000, 10000, 100000):
    t = nested(n); row = [n, len(t)]
    for f in (original, table, parse):
        try: ms, mb = measure(f, t); row.append(f"{ms:.2f} ms / {mb:.2f} MB")
        except RecursionError: row.append("CRASH")
    row.append(parse(t)[2]); rows.append(row)
print(fmt(rows, ["depth","tokens","recursive descent","LL(1) table","redesign","redesign stack"]))
def restart(t):                       # LL(1) with naive restart after each error
    w = t + ["$"]; st = ["$","B"]; i = 0; errs = []
    while i < len(w):
        X = st[-1]; a = w[i]
        if X == "$" and a == "$": break
        if X in g.N and (X,a) in M: st.pop(); st += M[X,a][0][::-1]
        elif X == a: st.pop(); i += 1
        else: errs.append((i, "syntax error")); st = ["$","B"]; i += 1
    return errs
def first_only(t):
    try: original(t); return []
    except SyntaxError as e: return [(e.args[0], "syntax error")]
def make(rng, k):
    t = []
    for c in range(40):                 # 40 clauses joined by and/or
        if c: t.append(rng.choice(["and","or","xor"]))
        t += rng.choice([["id"], ["not","id"], ["(","id","or","id",")"]])
    assert not parse(t)[1]
    marks = []; spots = sorted(rng.sample(range(2, 38), k), reverse=True)
    starts = [0]; d = 0
    for i, x in enumerate(t):
        d += x == "("; d -= x == ")"
        if d == 0 and x in ("and","or","xor"): starts.append(i+1)
    for c in spots:
        s = starts[c]; e = starts[c+1]-1
        kind = rng.choice(["del_operand","del_operator","extra_close","del_close"])
        j = next(q for q in range(s, e) if t[q] == "id")
        if kind == "del_close" and ")" not in t[s:e]: kind = "extra_close"
        before = len(t)
        if kind == "del_operand": del t[j]; p = j
        elif kind == "del_operator": del t[s-1]; p = s-1
        elif kind == "extra_close": t.insert(e, ")"); p = e
        else: p = s + t[s:e].index(")"); del t[p]
        delta = len(t)-before
        marks = [(q+delta, kk) for q, kk in marks] + [(p, kind)]
    return t, marks
def score(msgs, marks):
    free = list(marks); spurious = 0
    for pos, text in msgs:
        hit = next((m for m in free if abs(m[0]-pos) <= 3), None)
        if hit is None and "never closed" in text: hit = next((m for m in free if m[1] == "del_close"), None)
        if hit: free.remove(hit)
        else: spurious += 1
    return len(marks)-len(free), spurious
print("\nE. ERROR REPORTING: 1000 files, 3 injected mistakes each (seed 2026)")
rows = []
for name, f in (("original (stops at first)", first_only), ("LL(1) naive restart", restart), ("redesign", lambda t: parse(t)[1])):
    rng = random.Random(2026); msgs = found = sp = worst = 0
    for _ in range(1000):
        t, marks = make(rng, 3); m = f(t); a, b = score(m, marks); msgs += len(m); found += a; sp += b; worst = max(worst, b)
    rows.append([name, msgs, f"{found}/3000 ({found/30:.1f}%)", sp, f"{sp/3000:.3f}", worst])
print(fmt(rows, ["parser","messages","genuine mistakes found","spurious","spurious per mistake","worst file"]))
print("\nPLUG-IN TEST: add 'implies' with one table row")
ext = dict(BINARY); ext["implies"] = (0.5, True)
print("  postfix of a implies b implies c or d :", parse("a implies b implies c or d".split(), binary=ext)[0])
print("  postfix of a or b xor c and not d     :", parse("a or b xor c and not d".split())[0])
print("\nSAME TREES: ", end="")
def post(t):
    p = 0
    def B():
        nonlocal p
        r = A()
        while p < len(t) and t[p] in ("or","xor"): o = t[p]; p += 1; r = r + A() + [o]
        return r
    def A():
        nonlocal p
        r = N()
        while p < len(t) and t[p] == "and": p += 1; r = r + N() + ["and"]
        return r
    def N():
        nonlocal p
        x = t[p]; p += 1
        if x == "not": return N() + ["not"]
        if x == "(": r = B(); p += 1; return r
        return [x]
    return B()
rng = random.Random(7); same = sum(parse(t)[0] == post(t) for t in (make(rng, 0)[0] for _ in range(500)))
print(f"{same}/500 random valid filters give identical postfix in both designs")
ms = measure(parse, nested(100000))[0]
print(f"\nTHROUGHPUT: budget at 50,000 files/hour = 72.0 ms per file per core; worst-case file = {ms:.1f} ms -> {ms/72:.1f} cores if every file were worst case")
