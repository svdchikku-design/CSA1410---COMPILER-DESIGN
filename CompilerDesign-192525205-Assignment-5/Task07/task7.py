"""B2: evaluation order and register need."""
from tac import *
from codegen import *
O1 = "t1 = a + b\nt2 = c + d\nt3 = e + f\nt4 = g + h\nt5 = t1 * t2\nt6 = t3 * t4\nr = t5 - t6"
O2 = "t1 = a + b\nt2 = c + d\nt5 = t1 * t2\nt3 = e + f\nt4 = g + h\nt6 = t3 * t4\nr = t5 - t6"
OWN = "t1 = a + b\nt2 = t1 * c\nt3 = t2 - d\nt4 = t3 + e\nt5 = t4 * f\nt6 = t5 - g\nr = t6 + h"
env = dict(a=1,b=2,c=3,d=4,e=5,f=6,g=7,h=8)
print("""PREDICTION (made before running)
  smallest k with no spill: Order 1 = 4, Order 2 = 3
  k=2: Order 1 first spills at t3 (t1, t2 occupy both registers); Order 2 at t4 (t5 and t3 occupy both)
  k=3: Order 1 first spills at t4; Order 2 no spill.   k=4: no spill in either""")
def max_live(code):
    after, before = next_use(code, {"r"})
    return max(sum(1 for x,(l,_) in st.items() if l and x.startswith("t")) for st in before)
for name, src, ks in (("Order 1", O1, (2,3,4)), ("Order 2", O2, (2,3,4)), ("Own chain expression", OWN, (1,2,3))):
    c = parse(src); print(f"\n{name}: {src.replace(chr(10),'; ')}")
    print(f"  maximum temporaries alive at once: {max_live(c)}")
    for k in ks:
        g = generate(c,k,{"r"}); assert execute(g,env)["r"] == run(c,env)["r"]
        print(f"  k={k}: loads={g.loads} stores={g.stores} spills={g.spills} cost={total_cost(g)} first spill: {g.first_spill or 'none'}")
