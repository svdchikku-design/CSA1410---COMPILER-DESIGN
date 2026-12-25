"""A3: descriptors, register choice, trace, reordering."""
from tac import parse, run
from codegen import *
from programs import *
for title, src in (("ORIGINAL ORDER", BLOCK), ("REORDERED t2,t3,t4,t1,r", REORDER)):
    c = parse(src); g = generate(c, 2, {"r"}); prev = 0
    print(f"\n{title}")
    for at, end, regs, addr in g.trace:
        print(f"  {at}\n      code: " + "; ".join(f"{o} {a}, {b}" for o,a,b in g.code[prev:end]) + f"\n      registers: {regs}\n      addresses: {addr}"); prev = end
    print("  end of block: " + "; ".join(f"{o} {a}, {b}" for o,a,b in g.code[prev:]))
    print(f"  cost {total_cost(g)}, spills {g.spills}; result r = {execute(g,NUM)['r']} (three-address: {run(c,NUM)['r']})")
n = naive(parse(BLOCK)); print(f"\nNAIVE code cost {total_cost(n)}"); print(listing(n))
