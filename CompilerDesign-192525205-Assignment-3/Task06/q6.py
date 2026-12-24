import re
from toolkit import Grammar, lr_parse
from engine import *
M = Grammar('''D -> T M L
T -> int | float
M -> ε
L -> L , id | id''')
print("LALR(1) conflicts in marker grammar:", len(M.conflicts("lalr")[1]))
def stack_trace(src):
    toks = [(w if w in ("int","float",",") else "id", w) for w in re.findall(r"\w+|,", src)]
    ok, rows, _ = lr_parse(M, [k for k,_ in toks], "lalr"); assert ok
    val, i, table = [], 0, {}
    print(f"  {'stack (symbol{attribute})':<40}{'input':<14}action")
    for _, _, rest, action in rows:
        cfg = " ".join(s + (f"{{{a}}}" if a else "") for s,a in val) or "-"
        words = " ".join(w for _,w in toks[i:]) + " $"; note = action
        if action.startswith("shift"):
            val.append((toks[i][1] if toks[i][0] != "id" else "id", toks[i][1] if toks[i][0]=="id" else "")); i += 1; note = "shift"
        elif action.startswith("reduce"):
            h, body = action[7:].split(" → "); n = 0 if body == "ε" else len(body.split()); a = ""
            if h == "T": a = {"int":"integer","float":"real"}[body]
            elif h == "M": a = val[-1][1]; note += f"   M.in = val[top] = {a}"
            elif h == "L":
                marker = val[-n-1]; assert marker[0] == "M"
                name = val[-1][1]; table[name] = marker[1]; note += f"   addType({name}, val[top-{n}].in = {marker[1]})"
            if n: del val[-n:]
            val.append((h, a))
        print(f"  {cfg:<40}{words:<14}{note}")
    print("  symbol table:", table)
print("\nSTACK for int x , y"); stack_trace("int x , y")
print("\nWHEN IT FAILS: right-recursive L -> id , L | id  (position of T below the handle)")
for n in (1,2,3,5):
    print(f"  {n} identifier(s): first reduction L -> id happens with T {2*n-1} slot(s) below the top -> depth depends on input")
g = Grammar('''S -> a A C | b A B C
A -> x
B -> y
C -> c''')
print("\n  S -> a A C | b A B C ; C.s = f(A.s): A is at top-1 in one context and top-2 in the other.")
m = Grammar('''L -> L , id | M id
M -> ε''')
r = Grammar('''S -> M a b | N a c
M -> ε
N -> ε''')
print("  marker-induced conflict example  S -> M a b | N a c :", len(r.conflicts("lalr")[1]), "conflicting cell(s)")
# ---- three-address code ----
E = Grammar('''S -> id = E
E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( E ) | id''')
def tac(src):
    toks = [("id" if w.isalnum() else w, w) for w in re.findall(r"\w+|\S", src)]
    count = [0]
    def newTemp(): count[0] += 1; return f"t{count[0]}"
    t = parse(E, toks)
    def post(n):
        for k in n.kids: post(k)
        if n.prod is None: return
        h, b = E.P[n.prod]; k = n.kids
        if h == "S": n.val["code"] = k[2].val["code"] + [f"{k[0].lex} = {k[2].val['addr']}"]
        elif len(b) == 3 and b[1] in "+-*/":
            n.val["addr"] = newTemp()
            n.val["code"] = k[0].val["code"] + k[2].val["code"] + [f"{n.val['addr']} = {k[0].val['addr']} {b[1]} {k[2].val['addr']}"]
        elif b == ("id",): n.val["addr"], n.val["code"] = k[0].lex, []
        else:
            c = k[1] if b[0] == "(" else k[0]; n.val["addr"], n.val["code"] = c.val["addr"], c.val["code"]
    post(t); return t, t.val["code"]
t, code = tac("x = a + b * c - d"); print("\nTHREE-ADDRESS CODE  x = a + b * c - d"); print("\n".join("  "+c for c in code))
for n in walk(t): n.val.pop("code", None)
draw(t, "tac_tree")
def if_else(cond, s1, s2):
    n = [0]
    def newLabel(): n[0] += 1; return f"L{n[0]}"
    snext = newLabel(); btrue, bfalse = newLabel(), newLabel()     # all three are passed DOWN
    bcode = [f"if {cond} goto {btrue}", f"goto {bfalse}"]
    return snext, btrue, bfalse, bcode + [f"{btrue}:"] + tac(s1)[1] + [f"goto {snext}", f"{bfalse}:"] + tac(s2)[1] + [f"{snext}:"]
sn, bt, bf, code = if_else("a < b", "x = y + z", "x = w")
print(f"\nIF-ELSE  if (a < b) x = y + z; else x = w;    S.next={sn} B.true={bt} B.false={bf}"); print("\n".join("  "+c for c in code))
print("\nCONCATENATION ORDER: executing the code with a=2 b=3 c=4 d=1")
good = tac("x = a + b * c - d")[1]
for label, seq in (("correct order", good), ("first two lines swapped", [good[1], good[0]] + good[2:])):
    env = dict(a=2,b=3,c=4,d=1)
    try:
        for line in seq: exec(line, {}, env)
        print(f"  {label:<26} x = {env['x']}")
    except NameError as e: print(f"  {label:<26} fails: {e}")
