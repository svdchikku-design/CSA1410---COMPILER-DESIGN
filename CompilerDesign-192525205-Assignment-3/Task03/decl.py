from engine import *
G = Grammar('''D -> T L
T -> int | float
L -> L , id | id''')
TYPE = {"int": "integer", "float": "real"}
def rules(table, log):
    def add(name, typ):
        if name in table: log.append(f"error: '{name}' redeclared"); return "duplicate"
        table[name] = typ; log.append(f"addType({name},{typ})"); return "added"
    P = {b if h != "L" else (h,)+b: i for i, (h, b) in enumerate(G.P)}
    return {P[("T","L")]: [(2,"in",[(1,"type")], lambda t: t)],
            P[("int",)]:   [(0,"type",[], lambda: "integer")],
            P[("float",)]: [(0,"type",[], lambda: "real")],
            P[("L","L",",","id")]: [(1,"in",[(0,"in")], lambda t: t), (3,"entry",[(3,"lexval"),(0,"in")], add)],
            P[("L","id")]: [(1,"entry",[(1,"lexval"),(0,"in")], add)]}
def lex(s):
    return [(w if w in ("int","float",",") else "id", w) for w in s.replace(",", " , ").split()]
def run(s, table=None):
    table = {} if table is None else table; log = []
    t = parse(G, lex(s)); r = rules(table, log)
    # source order among ready attributes, so names are inserted left to right
    nodes, edges, order = evaluate(t, r)
    return t, table, log, nodes, edges, order
