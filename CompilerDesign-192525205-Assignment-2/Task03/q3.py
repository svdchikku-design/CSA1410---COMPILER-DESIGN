from toolkit import *
g = Grammar('''E -> E or T | T
T -> T and F | F
F -> ( E ) | id''')
ok, rows, _ = lr_parse(g, "id or id and id".split())
print("SHIFT-REDUCE for  id or id and id"); print(fmt([r[1:] for r in rows], ["Stack","Input","Action"]))
for name, gr in (("shift/reduce:  E→E or E | id", "E -> E or E | id"), ("reduce/reduce:  S→A | B ; A→id ; B→id", "S -> A | B\nA -> id\nB -> id")):
    x = Grammar(gr); n, c = x.conflicts("slr"); print("\n"+name); print("  conflicts:", {f"state {k[0]}, lookahead {k[1]}": v for k, v in c.items()})
T = ["id","or","and","->","not","(",")","$"]
PREC = {"->":1, "or":2, "and":3, "not":4}; RIGHT = {"->","not"}
def rel(a, b):
    if a == "$": return "" if b in (")",) else ("acc" if b == "$" else "<")
    if a == "(": return "=" if b == ")" else ("" if b == "$" else "<")
    if a in ("id", ")"): return "" if b in ("id","(","not") else ">"
    if b in ("id","(","not"): return "<"
    if b in (")","$"): return ">"
    if PREC[a] != PREC[b]: return ">" if PREC[a] > PREC[b] else "<"
    return "<" if a in RIGHT else ">"
print("\nPRECEDENCE RELATION TABLE (row = terminal on stack, column = next input)")
print(fmt([[a] + [rel(a,b) or "err" for b in T] for a in T], ["a\\b"] + T))
def opp(s):
    w = s.split() + ["$"]; st = ["$"]; ops = []; i = 0; rows = []
    while True:
        top = next(x for x in reversed(st) if x in T); a = w[i]; r = rel(top, a)
        cfg = [" ".join(st), " ".join(w[i:])]
        if r == "acc": rows.append(cfg+["accept"]); return rows, st[1]
        if r in ("<","="): rows.append(cfg+[f"{top} {r} {a}: shift"]); st.append(a); i += 1; continue
        assert r == ">", cfg
        if st[-1] == "id": st[-1] = "[id]"; h = "id"
        elif st[-1] == ")": e = st[-2]; del st[-3:]; st.append(e); h = "( E )"
        elif st[-2] == "not": e = f"[not {st[-1]}]"; del st[-2:]; st.append(e); h = "not E"
        else: op = st[-2]; e = f"[{st[-3]} {op} {st[-1]}]"; del st[-3:]; st.append(e); h = f"E {op} E"
        rows.append(cfg+[f"{top} > {a}: reduce {h}"])
for s in ("id or id and id and id -> id -> id", "not id and ( id -> id ) or id"):
    rows, tree = opp(s); print("\nPARSE:", s); print(fmt(rows, ["Stack","Input","Action"])); print("Tree:", tree)
