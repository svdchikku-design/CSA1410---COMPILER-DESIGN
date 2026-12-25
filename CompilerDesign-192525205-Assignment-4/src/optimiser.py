"""Two control-flow optimisations (Task 8.4). Works on a compiler with base 0."""
from compiler import NEGATE
def is_jump(op): return op == "goto" or op.startswith(("if","unless"))
def targets(code, tables):
    s = {q[3] for q in code if is_jump(q[0])}
    for t in tables.values(): s |= set(t)
    return s
def compact(code, tables, keep):
    new_index, n = {}, 0
    for i in range(len(code)+1):
        new_index[i] = n
        if i < len(code) and keep[i]: n += 1
    for q in code:
        if is_jump(q[0]): q[3] = new_index[q[3]]
    for name in tables: tables[name] = [new_index[t] for t in tables[name]]
    return [q for i, q in enumerate(code) if keep[i]]
def thread_and_prune(code, tables):
    """1. jump-to-jump elimination, 2. removal of unreachable code and jumps to the next instruction."""
    def final(t):
        seen = set()
        while t < len(code) and code[t][0] == "goto" and t not in seen: seen.add(t); t = code[t][3]
        return t
    for q in code:
        if is_jump(q[0]): q[3] = final(q[3])
    for n in tables: tables[n] = [final(t) for t in tables[n]]
    reach, work = set(), [0]
    while work:
        i = work.pop()
        if i >= len(code) or i in reach: continue
        reach.add(i); op, a, b, r = code[i]
        if op == "goto": work.append(r); continue
        if op == "jtable": work += tables[b]; continue
        if is_jump(op): work.append(r)
        work.append(i+1)
    code = compact(code, tables, [i in reach for i in range(len(code))])
    return compact(code, tables, [not (q[0] == "goto" and q[3] == i+1) for i, q in enumerate(code)])
def invert_branches(code, tables):
    """'if c goto n+2; goto L' becomes 'ifnot c goto L' (safe: MedVM has no NaN)."""
    keep, used = [True]*len(code), targets(code, tables)
    for i in range(len(code)-1):
        op, a, b, r = code[i]
        if op.startswith("if") and r == i+2 and code[i+1][0] == "goto" and i+1 not in used:
            code[i] = ["if"+NEGATE[op[2:]], a, b, code[i+1][3]]; keep[i+1] = False
    return compact(code, tables, keep)
