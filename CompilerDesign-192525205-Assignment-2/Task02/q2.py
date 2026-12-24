import sys
from toolkit import *
g = Grammar('''S -> id S2
S2 -> = B | ( L ) | [ B ] = B
L -> B L2
L2 -> , L | ε
B -> A B1
B1 -> or A B1 | xor A B1 | ε
A -> N A1
A1 -> and N A1 | ε
N -> not N | ( B ) | id''')
gb = Grammar('''B -> A B1
B1 -> or A B1 | xor A B1 | ε
A -> N A1
A1 -> and N A1 | ε
N -> not N | ( B ) | id''')
src = "urgent and ( fragile or not insured ) or bulk"
KW = {"and","or","xor","not","(",")",",","[","]","=","$"}
kinds = [w if w in KW else "id" for w in src.split()]
def naive():
    depth = [0]
    def B(toks):                 # follows B -> B or A first
        depth[0] += 1; B(toks)
    try: B(["id","$"])
    except RecursionError: return depth[0]
print(f"1. NAIVE procedure on 'bulk $': RecursionError after {naive()} nested calls, 0 tokens consumed\n")
class RD:
    def __init__(s, words):
        s.w = words + ["$"]; s.i = 0; s.log = []; s.d = 0
    def peek(s):
        t = s.w[s.i]; return t if t in KW else "id"
    def say(s, m): s.log.append("  " * s.d + m)
    def eat(s, t):
        if s.peek() != t: raise SyntaxError(f"token {s.i+1}: expected {t}, found {s.w[s.i]}")
        s.say(f"match {s.w[s.i]}"); s.i += 1; return s.w[s.i-1]
    def B(s):
        s.say("B()"); s.d += 1; t = s.A()
        while s.peek() in ("or","xor"):          # B1 written as a loop: builds a left-leaning tree
            op = s.eat(s.peek()); t = (op, t, s.A())
        if s.peek() not in ("$",")",",","]"): raise SyntaxError(f"token {s.i+1}: unexpected {s.w[s.i]}")
        s.d -= 1; return t
    def A(s):
        s.say("A()"); s.d += 1; t = s.N()
        while s.peek() == "and": s.eat("and"); t = ("and", t, s.N())
        s.d -= 1; return t
    def N(s):
        s.say("N()"); s.d += 1
        if s.peek() == "not": s.eat("not"); t = ("not", s.N())
        elif s.peek() == "(": s.eat("("); t = s.B(); s.eat(")")
        else: t = s.eat("id")
        s.d -= 1; return t
p = RD(src.split()); t = p.B()
print("5. RECURSIVE DESCENT call trace for:", src, "$"); print("\n".join(p.log)); print("AST:", t)
p = RD("a or b xor c or d".split()); print("left associativity of  a or b xor c or d :", p.B())
print("\n4. FIRST iterations")
for i, d in enumerate(g.first_iter, 1): print(f" pass {i}\n" + sets(d, g))
print("FOLLOW iterations")
for i, d in enumerate(g.follow_iter, 1): print(f" pass {i}\n" + sets(d, g))
M = g.ll1()
print("\n6. LL(1) PARSING TABLE (only filled entries)")
for n in g.N:
    print(f"  {n:<3}: " + ";  ".join(f"[{a}] {n}→{' '.join(M[n,a][0]) or EPS}" for a in g.T+['$'] if (n,a) in M))
print("conflicting cells:", sum(len(v) > 1 for v in M.values()))
ok, rows = ll_parse(gb, kinds); print("\nSTACK PARSER trace (start symbol B)"); print(fmt(rows, ["Stack (top first)","Input","Action"]))
print("\n7. ERROR input: urgent and or bulk")
ok, rows = ll_parse(gb, ["id","and","or","id"]); print(fmt(rows, ["Stack (top first)","Input","Action"]))
bad = Grammar('''P -> i t P P2 | a
P2 -> e P | ε''')
print("\nNon-LL(1) example  P→ i t P P2 | a ; P2→ e P | ε   table[P2,e] =", [" ".join(b) or EPS for b in bad.ll1()["P2","e"]])
def bt(n):      # backtracking over unfactored  B -> A or B | A ,  A -> ( B ) | id
    w = ["("]*n + ["id"] + [")"]*n; calls = [0]
    def B(i):
        calls[0] += 1; j = A(i)
        if j < len(w) and w[j] == "or": return B(j+1)
        return A(i)              # backtrack: parse the same A again
    def A(i): return B(i+1) + 1 if w[i] == "(" else i + 1
    B(0); return calls[0]
print("\nBACKTRACKING calls of B for nesting depth n (predictive needs n+1)")
for n in (1,5,10,15,18): print(f"  n={n:<3} backtracking={bt(n):<8} predictive={n+1}")
