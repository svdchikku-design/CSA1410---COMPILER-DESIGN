import re
from toolkit import Grammar, lr_parse
from exprsdd import OPS
LG = Grammar('''E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( E ) | id''')
def lex(s): return [("id" if w.isalnum() else w, w) for w in re.findall(r"\w+|\S", s)]
def translate(s, log=False):
    """postfix SDT run by the LALR parser: each action fires at its reduction."""
    toks = lex(s); ok, rows, _ = lr_parse(LG, [k for k,_ in toks], "lalr")
    if not ok: raise SyntaxError(rows[-1][-1])
    out, acts, i, trace = [], 0, 0, []
    for r in rows:
        stack, syms, rest, action = r
        if action.startswith("shift"): i += 1
        elif action.startswith("reduce"):
            h, body = action[7:].split(" → "); b = body.split(); emit = None
            if len(b) == 3 and b[1] in OPS: emit = b[1]
            elif b == ["id"]: emit = toks[i-1][1]
            if emit: out.append(emit); acts += 1
            if log: trace.append(f"  reduce {action[7:]:<12} {'{ print ' + emit + ' }' if emit else '(no output)':<14} output: {' '.join(out)}")
    return " ".join(out), acts, sum(1 for k,_ in toks if k in OPS), trace
def value_order(s):
    """operators in the order the Q1 S-attributed evaluation combines them (post-order)."""
    from engine import parse, walk
    def post(n):
        for k in n.kids: yield from post(k)
        yield n
    return " ".join(n.kids[1].sym for n in post(parse(LG, lex(s))) if len(n.kids) == 3 and n.kids[1].sym in OPS)
def topdown(s, mid=False):
    """E -> T X ; X -> + T {print +} X   (mid=True moves the print before T)"""
    t = [w for w in re.findall(r"\w+|\S", s)] + ["$"]; out = []; i = 0
    def nxt():
        nonlocal i; i += 1; return t[i-1]
    def chain(sub, ops):
        sub()
        while t[i] in ops:
            op = nxt()
            if mid: out.append(op); sub()
            else: sub(); out.append(op)
    def E(): chain(T, "+-")
    def T(): chain(F, "*/")
    def F():
        x = nxt()
        if x == "(": E(); nxt()
        else: out.append(x)
    E(); return " ".join(out)
EXPECT = [("a+b*(c-d)","a b c d - * +"),("a+b","a b +"),("2+3*4","2 3 4 * +"),("(a+b)*c","a b + c *"),("a-b-c","a b - c -"),
 ("a/b*c","a b / c *"),("a-(b-c)","a b c - -"),("((a))","a"),("a*b+c*d-e/f","a b * c d * + e f / -")]
print("ACTION SEQUENCE for a + b * (c - d)"); print("\n".join(translate("a+b*(c-d)", True)[3]))
print("\nVERIFICATION")
print(f"  {'infix':<14}{'postfix':<26}{'expected':<26}{'actions':<9}{'operators':<11}result")
for e, exp in EXPECT:
    p, a, ops, _ = translate(e); print(f"  {e:<14}{p:<26}{exp:<26}{a:<9}{ops:<11}{'PASS' if p==exp else 'FAIL'}")
for bad in ("a+", "a b", "(a+b"):
    try: translate(bad); print("  accepted", bad)
    except SyntaxError as e: print(f"  {bad:<14}rejected: {e}")
print("\nACTIONS vs SIZE (a+a+...+a)")
for n in (2,4,8,16,32,64):
    p,a,ops,_ = translate("+".join("a"*n)); print(f"  operands={n:<4} operators={ops:<4} actions={a}")
print("\nSAME ORDER AS Q1 EVALUATION")
for e in ("a+b*(c-d)","a*b+c*d-e/f"):
    p = translate(e)[0]; print(f"  {e}: operators in postfix = {' '.join(x for x in p.split() if x in OPS)} ; order of val combinations = {value_order(e)}")
print("\nRIGHT-RECURSIVE (top-down) scheme and MID-PRODUCTION action")
for e in ("a+b","a-b-c","a+b*(c-d)"):
    print(f"  {e:<12} action after T: {topdown(e):<18} action before T: {topdown(e, True)}")

print("\nPARSE TREE WITH ACTION NODES for a + b * (c - d)  (#k = execution order)")
from engine import parse, walk, text, Node
t = parse(LG, lex("a+b*(c-d)")); k = [0]
def add(n):
    for c in list(n.kids): add(c)
    if len(n.kids) == 3 and n.kids[1].sym in OPS: what = n.kids[1].sym
    elif len(n.kids) == 1 and n.kids[0].sym == "id": what = n.kids[0].lex
    else: return
    k[0] += 1; n.kids.append(Node("{print " + what + "} #" + str(k[0])))
add(t); print(text(t))
