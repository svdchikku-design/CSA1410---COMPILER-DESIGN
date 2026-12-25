from compiler import Compiler, format_quad
from testcases import *
from suite import run_case
from triples import triples
def decls(): return REFERENCE[:REFERENCE.index("// ---------------- rule body")]
L = lines()
stmts = {"line 19": L[18], "line 22": "sum = sum + hr[(head + i) % 8];", "line 26 then-part": "avgHr = sum / valid;",
         "line 27": L[26], "line 28 arithmetic": "shock = hr[(head + 7) % 8] / sbp;"}
for ver in ("v1","v2"):
    print(f"\n===== CODE UNDER {ver}")
    for name, s in stmts.items():
        c = Compiler(decls()+s, version=ver).compile(); T = triples(c.code)
        print(f"\n{name}: {s}\n  quadruples"); print(c.listing())
        print("  triples:", "  ".join(f"({i}) {o} {a} {'' if b is None else b};" for i,(o,a,b) in enumerate(T)))
        print("  indirect list:", " ".join(f"[{i}]->({i})" for i in range(len(T))), "  temporaries in order:", ", ".join(c.temps) or "none")
print("\n===== v1 versus v2 ON THE FULL RULE")
for tc in ("TC-02","TC-05"):
    for ver in ("v1","v2"):
        c = Compiler(REFERENCE, version=ver).compile(); r = run_case(c, tc); m = r["memory"]
        print(f"  {tc} {ver}: avgHr={m['avgHr']} map={m['map']:.3f} level={m['level']} actions={r['actions'] or 'none'}")
for ver in ("v1","v2"):
    c = Compiler(decls()+L[27], version=ver).compile()
    print(f"\nline 28 under {ver} (TC-02: hr=95, sbp=100)"); print(c.listing())
    s,_ = state("TC-02"); import medvm; r = medvm.run(c, s)
    print("  temporaries:", {k:v for k,v in r["memory"].items() if isinstance(k,str) and k.startswith("t") and k!="temp"})
print("\nMAP PROOF CHECK: exhaustive over dbp,sbp in 0..250")
diff = [(s,d) for s in range(251) for d in range(251) if (d+int((s-d)/3) < 65) != (d+(s-d)/3 < 65)]
print(f"  {len(diff)} inputs give a different (map < 65) decision; all have sbp < dbp: {all(s<d for s,d in diff)}; examples (sbp,dbp): {diff[:3]}  (0,97): {(0,97) in diff}")
print("\n===== ADDRESS TRACES")
import medvm
for label, s, st in (("hr[(head+i)%8] head=3 i=6", "sum = hr[(head + i) % 8];", {"head":3,"i":6}), ("shock = ecg[2][i]*0.5, i=10", "shock = ecg[2][i] * 0.5;", {"i":10})):
    c = Compiler(decls()+s).compile(); r = medvm.run(c, st)
    print(f"\n{label}\n{c.listing()}")
    print("  values:", {k:v for k,v in r["memory"].items() if isinstance(k,str) and k.startswith("t")})
    off = next(r["memory"][b] for op,a,b,_ in c.code if op=="=[]"); arr = next(a for op,a,b,_ in c.code if op=="=[]")
    print(f"  base({arr}) = {c.globals[arr].offset}, byte offset = {off}, element address = {c.globals[arr].offset + off}")
