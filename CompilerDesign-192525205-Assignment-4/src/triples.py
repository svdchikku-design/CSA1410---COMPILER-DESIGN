"""quadruples -> triples"""
def triples(code):
    where, out = {}, []
    ref = lambda x: f"({where[x]})" if x in where else x
    for op,a,b,r in code:
        if op == "=": out.append([op, r, ref(a)])
        else: where[r] = len(out); out.append([op, ref(a), ref(b) if b is not None else None])
    return out
