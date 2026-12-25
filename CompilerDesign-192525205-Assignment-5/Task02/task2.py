"""A2: leaders, blocks, flow graph, next-use."""
import subprocess
from tac import *
from programs import SEARCH
c = parse(SEARCH)
def show(code, title):
    print(title); [print(f"  leader ({n}): " + "; ".join(r)) for n, r in leaders(code).items()]
show(c, "LEADERS")
c2 = parse(SEARCH.replace("goto (3)", "goto (4)")); show(c2, "\nLEADERS if (8) is goto (4)")
B, succ, pred = flow(c)
print("\nBLOCKS"); [print(f"  B{k+1} = ({s})-({e})   succ {[f'B{j+1}' for j in succ[k]]}   pred {[f'B{j+1}' for j in pred[k]]}") for k,(s,e) in enumerate(B)]
print("edges:", sum(map(len, succ)))
dot = "digraph G{node[shape=box,fontname=Courier];" + "".join(f'B{k+1}[label="B{k+1}{"  (loop header)" if k==1 else ""}\\l' + "".join(f"({n}) {c[n-1]}\\l" for n in range(s,e+1)) + '"];' for k,(s,e) in enumerate(B))
for k in range(len(B)):
    for j in succ[k]:
        label = ' [label="back edge",color=red]' if (k,j)==(3,1) else (' [label="loop exit",style=bold]' if (k,j) in ((1,5),(2,4)) else "")
        dot += f"B{k+1}->B{j+1}{label};"
open("flow.dot","w").write(dot+"}"); subprocess.run(["dot","-Tpng","-Gdpi=120","flow.dot","-o","outputs/flow.png"],check=True)
program_names = {"i","n","found","key","miss","pos","a"}
def table(code, first, title):
    after, _ = next_use(code, program_names)
    print(f"\n{title}   (live at exit: program variables; temporaries dead)")
    for k, i in enumerate(code):
        cells = [f"{x}: {'live' if l else 'dead'}" + (f", next use ({first+u})" if u is not None else "") for x,(l,u) in sorted(after[k].items())]
        print(f"  ({first+k}) {str(i):<28}" + " | ".join(cells))
table(c[3:6], 4, "NEXT USE (4)-(6)")
table(c[6:8], 7, "NEXT USE (7)-(8)")
table(c[3:5] + parse("t3 = t1 + t2") + c[5:6], 4, "NEXT USE (4)-(6) with t3 = t1 + t2 inserted before the test (test renumbered 7)")
