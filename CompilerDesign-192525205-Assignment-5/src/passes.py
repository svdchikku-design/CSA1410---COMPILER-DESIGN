"""Whole-program passes and the optimisation levels."""
from tac import *
from flow import *
from dag import optimise
from codegen import *
def block_opt(code, exit_live, effort):
    _, out, c, (B, *_) = live(code, exit_live, worklist=True); effort[0] += c.ops
    new, start, fresh = [], {}, [100]
    for b, (s, e) in enumerate(B):
        body = code[s-1:e]; jump = body.pop() if body and body[-1].kind in ("goto","if") else None
        start[s] = len(new)+1
        keep = set(out[b]) | set(jump.uses() if jump else [])
        new += optimise(body, keep, effort, fresh)[0] if body else []
        if jump: new.append(I(jump.kind, None, jump.a, jump.b, jump.op, jump.target))
    start[len(code)+1] = len(new)+1
    for i in new:
        if i.target: i.target = start[i.target]
    return new
def rotate(code, effort):
    """speed only: replace 'goto (header test)' with a copy of the inverted test, saving one jump per iteration"""
    inverse = {"<":">=", ">=":"<", ">":"<=", "<=":">", "==":"!=", "!=":"=="}
    out, new = [], {}
    for k, i in enumerate(code, 1):
        new[k] = len(out)+1; effort[0] += 1
        h = code[i.target-1] if i.kind == "goto" and i.target and i.target < k else None
        if h is not None and h.kind == "if":
            out.append(I("if", None, h.a, h.b, inverse[h.op], ("old", i.target+1)))
            out.append(I("goto", target=("old", h.target)))
        else: out.append(I(i.kind, i.dst, i.a, i.b, i.op, ("old", i.target) if i.target else None))
    new[len(code)+1] = len(out)+1
    for i in out:
        if i.target: i.target = new[i.target[1]]
    return out
def compile_level(code, exit_live, level, k=4, order=None):
    effort = [0]
    order = order or {"none": [], "size": ["dead","dag","dead"], "speed": ["dead","dag","dead","rotate"]}[level]
    tac = code
    for p in order:
        if p == "dead": tac = dead_code(tac, exit_live, effort)
        elif p == "dag": tac = block_opt(tac, exit_live, effort)
        elif p == "cse": tac = global_cse(tac, effort)
        elif p == "rotate": tac = rotate(tac, effort)
    if level == "none": g = naive(tac)
    else:
        g = generate(tac, k, exit_live, "nextuse"); n = len(g.code); peephole(g); effort[0] += n
    effort[0] += len(tac)
    return tac, g, effort[0]
def metrics(g): return len(g.code), total_cost(g), 2*total_cost(g)
