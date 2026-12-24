import re
from toolkit import *
G = '''Q -> select Cols from id W ;
Cols -> * | id CR
CR -> , id CR | ε
W -> where C | ε
C -> R CT
CT -> and R CT | or R CT | ε
R -> ( C ) | O relop O
O -> id | num'''
g = Grammar(G)
KW = {"select","from","where","and","or"}
def lex(s):
    out = []
    for w in re.findall(r"==|>=|<=|<>|[A-Za-z_]\w*|\d+|\S", s):
        l = w.lower()
        out.append((l if l in KW else "num" if w.isdigit() else "id" if w[0].isalpha() else "relop" if w in ("=",">","<",">=","<=","<>") else w, w))
    return out
ERR = [("missing comma","SELECT name age FROM student WHERE age > 18 ;"),("missing FROM","SELECT name student WHERE age > 18 ;"),
 ("unmatched (","SELECT name FROM student WHERE ( age > 18 ;"),("== for =","SELECT name FROM student WHERE age == 18 ;"),
 ("missing operand","SELECT name FROM student WHERE age > ;"),("misspelt SELECT","SELEC name FROM student ;"),("missing ;","SELECT name FROM student")]
M = g.ll1()
G2 = G.replace("CR -> , id CR | ε", "CR -> , id CR | id CR | ε").replace("R -> ( C ) | O relop O", "R -> ( C ) | O Op O\nOp -> relop | ==")
g2 = Grammar(G2); M2 = g2.ll1()
assert all(len(v) == 1 for v in M2.values()), "error productions must keep LL(1)"
def parse(toks, mode):
    """mode: restart | panic | phrase | errprod. returns list of (token position, message), trace"""
    g_, M_ = (g2, M2) if mode == "errprod" else (g, M)
    w = toks + [("$","end of input")]; st = ["$","Q"]; i = 0; msgs = []; tr = []; quiet = -1
    def report(m):
        nonlocal quiet
        if i != quiet: msgs.append((i+1, m)); quiet = i
    for _ in range(500):
        X, (a, lexeme) = st[-1], w[i]
        cfg = [" ".join(st[::-1]), " ".join(x[1] for x in w[i:-1])+" $"]
        if X == "$" and a == "$": return msgs, tr
        if X in g_.N and (X,a) in M_:
            b = M_[X,a][0]; st.pop(); st += b[::-1]
            if mode == "errprod" and X == "CR" and b[:1] == ("id",): report(f"missing ',' before '{lexeme}'"); quiet = -1
            if mode == "errprod" and b == ("==",): report("use '=' to compare, not '=='")
            tr.append(cfg+[f"{X} → {' '.join(b) or EPS}"]); continue
        if X == a: st.pop(); i += 1; tr.append(cfg+["match"]); continue
        exp = X if X not in g_.N else "/".join(sorted(t for n,t in M_ if n == X))
        if mode == "phrase":           # local repair chosen from (top of stack, lookahead)
            if a == "==": report("found '==', expected '='"); w[i] = ("relop","="); continue
            if X == "CR" and a == "id": report(f"missing ',' before '{lexeme}'"); w.insert(i, (",", ",")); continue
            if X == "select" or X == "Q" and a == "id": report(f"'{lexeme}' is not a keyword, did you mean SELECT?"); w[i] = ("select","SELECT"); continue
            if X == ")" : report(f"missing ')' before '{lexeme}'"); st.pop(); continue
            if X == ";" and a == "$": report("missing ';' at end of query"); st.pop(); continue
            if X == "from": report(f"expected FROM before '{lexeme}'"); w.insert(i, ("from","FROM")); continue
            if X in ("O","R") and a in (";",")"): report(f"missing value before '{lexeme}'"); w.insert(i, ("num","0")); continue
        report(f"expected {exp}, found '{lexeme}'")
        if mode == "restart":          # naive: throw the parser away and start again at the next token
            st = ["$","Q"]; i += 1; quiet = -1
            if i >= len(toks): return msgs, tr
            continue
        # panic mode
        sync = g_.FOLLOW.get(X, set()) | {";","from","where","$"}
        if X in g_.N:
            if a in sync or (X,a) in M_: st.pop(); tr.append(cfg+[f"error: pop {X} (synch)"]) 
            else: i += 1; tr.append(cfg+[f"error: skip '{lexeme}'"])
        else:
            if a in ("$",) or a in sync: st.pop(); tr.append(cfg+[f"error: pop {X}"])
            else: i += 1; tr.append(cfg+[f"error: skip '{lexeme}'"])
        if st[-1] == "$" and w[i][0] != "$": i = len(w)-1
    raise RuntimeError("no progress")
if __name__ == "__main__":
    print("LL(1) conflicts:", sum(len(v)>1 for v in M.values()), "  SLR(1) conflicts:", len(g.conflicts("slr")[1]))
    print("\nSYNCHRONISING SETS (FOLLOW ∪ { ; from where $ })")
    for n in g.N: print(f"  {n:<5}{sorted(g.FOLLOW[n] | {';','from','where','$'})}")
    print("\nDETECTION POINTS")
    rows = []
    for name, q in ERR:
        t = [k for k,_ in lex(q)]; words = [x for _,x in lex(q)]+["$"]
        def pos(r): return int(re.search(r"token (\d+)", r[-1]).group(1))
        a = ll_parse(g, t)[1][-1]; r = lr_parse(g, t)[1]
        k = 0
        for row in r[:-1][::-1]:
            if row[-1].startswith("reduce"): k += 1
            else: break
        rows.append([name, f"{pos(a)} '{words[pos(a)-1]}'", f"{pos(r[-1])} '{words[pos(r[-1])-1]}'", k])
    print(fmt(rows, ["error","LL(1) detects at","SLR(1) detects at","SLR reductions just before"]))
    print("\nRECOVERY MEASUREMENT  (messages / spurious / first message names the real mistake)")
    good = {"missing comma":",","missing FROM":"FROM","unmatched (":")","== for =":"==","missing operand":"value","misspelt SELECT":"SELECT","missing ;":";"}
    rows = []; total = {m:[0,0,0] for m in ("restart","panic","phrase","errprod")}
    for name, q in ERR:
        row = [name]
        for m in total:
            msgs,_ = parse(lex(q), m); n = len(msgs); sp = max(n-1,0); ok = good[name].lower() in msgs[0][1].lower()
            total[m][0]+=n; total[m][1]+=sp; total[m][2]+=ok; row.append(f"{n}/{sp}/{'yes' if ok else 'no'}")
        rows.append(row)
    rows.append(["TOTAL"]+[f"{a}/{b}/{c} of {len(ERR)}" for a,b,c in total.values()])
    print(fmt(rows, ["error","naive restart","panic mode","phrase-level","error productions"]))
    print("\nPHRASE-LEVEL MESSAGES")
    for name,q in ERR: print(f"  {name:<17}", parse(lex(q),"phrase")[0])
    print("\nPANIC-MODE RECOVERY TRACE:", ERR[0][1]); msgs,tr = parse(lex(ERR[0][1]),"panic"); print(fmt(tr,["Stack (top first)","Input","Action"])); print(msgs)
