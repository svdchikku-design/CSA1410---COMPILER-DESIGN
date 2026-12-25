"""Output module: printing of quadruples."""
def format_quad(i, q, tables=None):
    op, a, b, r = q
    target = "_" if r is None else r
    if op == "goto": s = f"goto {target}"
    elif op.startswith("if"): s = f"if {a} {op[2:]} {b} goto {target}"
    elif op.startswith("unless"): s = f"ifnot {a} {op[6:]} {b} goto {target}"
    elif op == "jtable": s = f"goto {b}[{a}]   {b} = {(tables or {}).get(b) if len((tables or {}).get(b, [])) <= 8 else str(len(tables[b])) + ' entries'}"
    elif op == "=": s = f"{r} = {a}"
    elif op == "=[]": s = f"{r} = {a}[{b}]"
    elif op == "[]=": s = f"{r}[{b}] = {a}"
    elif op == "param": s = f"param {a}"
    elif op == "call": s = (f"{r} = " if r else "") + f"call {a}, {b}"
    elif op in ("inttofloat","uminus","not","&"): s = f"{r} = {op} {a}"
    else: s = f"{r} = {a} {op} {b}"
    return f"{i:>4}: {s}"
