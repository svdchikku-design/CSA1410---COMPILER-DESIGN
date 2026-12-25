from compiler import Compiler
from testcases import REFERENCE, error_cases
def symbols(c):
    print(f"  {'name':<8}{'type expression':<62}{'width':<7}{'offset':<8}scope")
    for e in c.globals.values(): print(f"  {e.name:<8}{(e.type.name or e.type.expr()):<62}{e.type.width:<7}{e.offset:<8}{e.scope}")
    for r in c.records.values():
        print(f"  record {r.name}: {r.expr()}  width {r.width}")
        for e in r.type if False else r.fields.values(): print(f"  {e.name:<8}{e.type.expr():<62}{e.type.width:<7}{e.offset:<8}{e.scope}")
    for p in c.procs.values():
        off = 0
        print(f"  procedure {p.name} -> {p.result.expr() if p.result else 'void'}")
        for n,t in p.params:
            w = 4 if t.kind == "array" else t.width; print(f"    {n:<8}{t.expr():<60}{w:<7}{off:<8}{p.name}"); off += w
base = Compiler(REFERENCE).compile()
print("ATTRIBUTE / OFFSET TRACE (execution order)"); print("\n".join("  "+l for l in base.decl_trace))
print("\nSYMBOL TABLES"); symbols(base); print(f"\nTOTAL global data area = {base.offset} bytes")
for label, kw in (("literal rule: float fields and variables on multiples of 8", dict(align=True)),
                  ("C-style: record size also rounded up to 8", dict(align=True, tail_pad=True))):
    c = Compiler(REFERENCE, **kw).compile()
    changed = [n for n in c.globals if c.globals[n].offset != base.globals[n].offset]
    print(f"\nALIGNMENT ({label}): total {c.offset}, changed names {len(changed)}, first {changed[0] if changed else 'none'}, padding added {c.offset-base.offset}")
    for n in changed: print(f"    {n:<7}{base.globals[n].offset:>5} -> {c.globals[n].offset}")
d = Compiler("int a; float x; int b; float y;", align=True).compile()
print("\nCONTROL CASE  int a; float x; int b; float y;  with alignment: offsets", {n:e.offset for n,e in d.globals.items()}, "padding", d.padding)
print("\nBOUNDARY TESTS")
tests = [("TC-E1", error_cases()["TC-E1"][0]), ("TC-E5", error_cases()["TC-E5"][0]), ("zero-length array", "int hr[0];"),
         ("duplicate name", "int a;\nfloat a;"), ("unknown type", "long a;"), ("empty record", "record R { };"),
         ("field named like a global", "int age; record R { int age; }; R r; r.age = 1; age = 2;")]
for name, src in tests:
    try: c = Compiler(src).compile(); print(f"  {name:<28}accepted: " + "; ".join(l.strip() for l in c.listing().split("\n")))
    except Exception as e: print(f"  {name:<28}{e}")
