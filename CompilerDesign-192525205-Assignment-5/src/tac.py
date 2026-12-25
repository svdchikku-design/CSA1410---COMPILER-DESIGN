"""Three-address code: parser, interpreter, leaders, blocks, flow graph, next-use."""
import re
OPS = {"+":"ADD", "-":"SUB", "*":"MUL", "/":"DIV"}
REL = {"<":lambda a,b:a<b, ">":lambda a,b:a>b, "==":lambda a,b:a==b, "<=":lambda a,b:a<=b, ">=":lambda a,b:a>=b, "!=":lambda a,b:a!=b}
class I:
    """kind: bin(dst,op,a,b) copy(dst,a) load(dst,arr,a) goto(target) if(a,op,b,target)"""
    def __init__(s, kind, dst=None, a=None, b=None, op=None, target=None):
        s.kind, s.dst, s.a, s.b, s.op, s.target = kind, dst, a, b, op, target
    def uses(s):
        return [x for x in (s.a, s.b) if isinstance(x, str)]
    def __str__(s):
        if s.kind == "bin": return f"{s.dst} = {s.a} {s.op} {s.b}"
        if s.kind == "copy": return f"{s.dst} = {s.a}"
        if s.kind == "load": return f"{s.dst} = {s.b}[{s.a}]"
        if s.kind == "goto": return f"goto ({s.target})"
        return f"if {s.a} {s.op} {s.b} goto ({s.target})"
def atom(w): return int(w) if re.fullmatch(r"-?\d+", w) else w
def parse(text):
    out = []
    for line in [l.strip() for l in text.strip().split("\n") if l.strip()]:
        line = re.sub(r"^\(\d+\)\s*", "", line)
        if m := re.fullmatch(r"goto \((\d+)\)", line): out.append(I("goto", target=int(m[1])))
        elif m := re.fullmatch(r"if (\S+) (\S+) (\S+) goto \((\d+)\)", line): out.append(I("if", a=atom(m[1]), op=m[2], b=atom(m[3]), target=int(m[4])))
        elif m := re.fullmatch(r"(\w+) = (\w+)\[(\w+)\]", line): out.append(I("load", m[1], atom(m[3]), None, None)); out[-1].b = m[2]
        elif m := re.fullmatch(r"(\w+) = (-?\w+) ([-+*/]) (-?\w+)", line): out.append(I("bin", m[1], atom(m[2]), atom(m[4]), m[3]))
        elif m := re.fullmatch(r"(\w+) = (-?\w+)", line): out.append(I("copy", m[1], atom(m[2])))
        else: raise ValueError("bad instruction: " + line)
    return out
def arith(op, a, b):
    if op == "/":
        if b == 0: raise ZeroDivisionError
        q = abs(a)//abs(b); return q if (a >= 0) == (b > 0) else -q
    return a+b if op == "+" else a-b if op == "-" else a*b
def uses_of(i): return [i.a] if i.kind == "load" and isinstance(i.a, str) else ([] if i.kind == "load" else i.uses())
def run(code, env, limit=100000):
    """arrays are Python lists addressed in bytes (element = 4 bytes). Returns final memory."""
    env = dict(env); pc = 1; count = 0
    val = lambda x: x if isinstance(x, int) else env.get(x, 0)
    while 1 <= pc <= len(code):
        i = code[pc-1]; pc += 1; count += 1
        if count > limit: raise RuntimeError("did not stop")
        if i.kind == "bin": env[i.dst] = arith(i.op, val(i.a), val(i.b))
        elif i.kind == "copy": env[i.dst] = val(i.a)
        elif i.kind == "load": env[i.dst] = env[i.b][val(i.a)//4]
        elif i.kind == "goto": pc = i.target
        elif REL[i.op](val(i.a), val(i.b)): pc = i.target
    env["#executed"] = count
    return env
def leaders(code):
    why = {}
    def mark(n, r):
        if 1 <= n <= len(code): why.setdefault(n, []).append(r)
    mark(1, "first instruction")
    for n, i in enumerate(code, 1):
        if i.kind in ("goto","if"):
            mark(i.target, f"target of the jump at ({n})"); mark(n+1, f"follows the jump at ({n})")
    return dict(sorted(why.items()))
def blocks(code):
    L = list(leaders(code)); return [(s, (L[k+1]-1 if k+1 < len(L) else len(code))) for k, s in enumerate(L)]
def flow(code):
    B = blocks(code); of = {s: k for k, (s, e) in enumerate(B)}
    succ = [[] for _ in B]
    for k, (s, e) in enumerate(B):
        last = code[e-1]
        if last.kind in ("goto","if") and last.target in of: succ[k].append(of[last.target])
        if last.kind != "goto" and k+1 < len(B) and k+1 not in succ[k]: succ[k].append(k+1)
    pred = [[j for j in range(len(B)) if k in succ[j]] for k in range(len(B))]
    return B, succ, pred
def is_temp(x): return bool(re.fullmatch(r"t\d+", str(x)))
def next_use(block, live_exit):
    """backward scan. returns for each instruction {name: (live, next use index)} valid AFTER it, and the state before it."""
    state = {n: (True, None) for n in live_exit}; after, before = [None]*len(block), [None]*len(block)
    for k in range(len(block)-1, -1, -1):
        i = block[k]; names = set(uses_of(i)) | ({i.dst} if i.dst else set())
        after[k] = {n: state.get(n, (False, None)) for n in names}
        if i.dst: state[i.dst] = (False, None)
        for n in uses_of(i): state[n] = (True, k)
        before[k] = dict(state)
    return after, before
