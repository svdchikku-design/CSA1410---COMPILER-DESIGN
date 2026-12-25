"""Random programs: generated and optimised code must agree with the three-address code."""
import random
from tac import *
from codegen import *
from dag import optimise
from passes import *
V = list("abcde") + ["t1","t2","t3","t4"]
def straight(r, n, defined):
    out = []
    for _ in range(n):
        d = r.choice(V); pick = lambda: r.choice(defined + [r.randint(0,3)]) 
        x = r.choice(defined)
        if r.random() < .15: out.append(f"{d} = {pick()}")
        else: out.append(f"{d} = {x} {r.choice('+-*')} {pick()}")
        if d not in defined: defined.append(d)
    return out
def program(r):
    d = list("abcde"); a = straight(r, r.randint(1,5), d)
    d0 = list(d); body1 = straight(r, r.randint(1,4), list(d0)); body2 = straight(r, r.randint(1,5), list(d0))
    n = len(a); els = n + 2 + len(body1) + 1
    lines = a + [f"if {r.choice(d0)} {r.choice(['<','>','==','>=','<=','!='])} {r.choice(d0+[2])} goto ({els})", ]
    lines += body1
    end = n + 1 + len(body1) + 1 + len(body2) + 1
    els = n + 1 + len(body1) + 2
    lines[n] = lines[n].rsplit("(",1)[0] + f"({els})"
    lines += [f"goto ({end})"] + body2 + straight(r, r.randint(1,4), list(d0))
    return "\n".join(lines)
def check(trials=6000, seed=5):
    r = random.Random(seed); runs = 0
    for t in range(trials):
        src = program(r); code = parse(src); exit_live = {"a","b","c","d","e"}
        env = {v: r.randint(-4,4) for v in "abcde"}; want = run(code, env)
        for k in (1,2,3,4):
            for policy in ("lru","nextuse"):
                g = generate(code, k, exit_live, policy); got = execute(peephole(g), env); runs += 1
                assert all(got.get(v,0) == want.get(v,0) for v in exit_live), (src, k, policy, env, listing(g))
        for level in ("none","size","speed"):
            tac, g, _ = compile_level(code, exit_live, level); got = execute(g, env); runs += 1
            assert all(got.get(v,0) == want.get(v,0) for v in exit_live), (src, level, env, [str(i) for i in tac], listing(g))
    return trials, runs
if __name__ == "__main__":
    t, n = check(); print(f"{t} random programs, {n} compiled executions, all agree with the three-address code")
