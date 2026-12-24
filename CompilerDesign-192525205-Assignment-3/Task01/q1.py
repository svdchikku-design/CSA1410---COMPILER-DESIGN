import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from exprsdd import *
MAIN = "3*(4+5)-6/2"
t, v, h, nn, ev = run(MAIN)
print(f"ANNOTATED PARSE TREE  {MAIN}   value={v} height={h} nodes={nn} val-evaluations={ev}"); print(text(t)); draw(t, "tree")
print("\nVALIDATION (hand value worked before running)")
rows = [["expression","hand","program","height","tree nodes","val evals","result"]]
for e, hand in [("7",7),("1+2*3",7),("(1+2)*3",9),("9-4-2",3),("8/4/2",1),("2*(3+4)-5",9),("((2+3)*(4-1))/5",3),("6/2+3*4-1",14),(MAIN,24),("1+",None),("(3+4",None),("2a",None)]:
    try: _, v, h, nn, ev = run(e); rows.append([e,hand,v,h,nn,ev,"PASS" if v==hand else "FAIL"])
    except SyntaxError: rows.append([e,"reject","reject","-","-","-","PASS" if hand is None else "FAIL"])
def show(r): 
    w=[max(len(str(x[i])) for x in r) for i in range(len(r[0]))]
    print("\n".join("  ".join(str(c).ljust(w[i]) for i,c in enumerate(x)) for x in r))
show(rows)
print("\nCHAIN 1+1+...  : growth with number of terms n")
rows = [["n","tokens","L height","L nodes","L evals","R height","R nodes"]]; data = []
for n in (1,2,3,4,5,6,8,10,20,40):
    e = "+".join(str(i%9+1) for i in range(n)); a = run(e); b = run(e, True)
    assert a[1] == b[1]; data.append((n,a[2],b[2],a[3],b[3]))
    rows.append([n, 2*n-1, a[2], a[3], a[4], b[2], b[3]])
show(rows)
print("\nLEFT vs RIGHT recursive grammar, same expressions")
rows = [["expression","value L/R","height L/R","nodes L/R"]]
for e in ("7","1+2*3","(1+2)*3","9-4-2","8/4/2","2*(3+4)-5",MAIN):
    a = run(e); b = run(e, True); rows.append([e, f"{a[1]}/{b[1]}", f"{a[2]}/{b[2]}", f"{a[3]}/{b[3]}"])
show(rows)
n,lh,rh,ln,rn = zip(*data)
fig,(x,y) = plt.subplots(1,2,figsize=(8,3))
x.plot(n,lh,"o-",label="left-recursive"); x.plot(n,rh,"s--",label="right-recursive"); x.set_title("height"); x.set_xlabel("terms"); x.legend()
y.plot(n,ln,"o-",label="left-recursive"); y.plot(n,rn,"s--",label="right-recursive"); y.set_title("parse-tree nodes"); y.set_xlabel("terms"); y.legend()
plt.tight_layout(); plt.savefig("outputs/height.png",dpi=150)
