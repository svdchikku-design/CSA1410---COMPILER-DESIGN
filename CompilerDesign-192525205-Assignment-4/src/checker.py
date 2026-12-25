"""Jump-consistency checker (Task 5.3)."""
def jumps(code, tables):
    for i, (op, a, b, r) in enumerate(code):
        if op == "goto" or op.startswith(("if","unless")): yield i, r
        elif op == "jtable":
            for t in tables[b]: yield i, t
def check(c):
    problems = []
    for i, target in jumps(c.code, c.tables):
        src = c.base + i
        if target is None: problems.append(f"{src}: unresolved jump target '_'")
        elif not c.base <= target <= c.base + len(c.code): problems.append(f"{src}: target {target} out of range")
        else:
            for lo, hi in c.cond_spans:
                if lo < target < hi and not lo <= src < hi:
                    problems.append(f"{src}: jumps into the middle of the condition {lo}..{hi-1}")
    return problems
