"""A5: loop improvements, live variables round by round, other analyses."""
from tac import *
from flow import *
from programs import *
c = parse(SEARCH)
IV = parse("i = 0\nt1 = 0\nfound = -1\nif i >= n goto (12)\nt2 = a[t1]\nif t2 == key goto (10)\ni = i + 1\nt1 = t1 + 4\ngoto (4)\nfound = i\ngoto (13)\nmiss = miss + 1\npos = found + 1")
LT = parse("lim = 4 * n\nt1 = 0\nfound = -1\nif t1 >= lim goto (11)\nt2 = a[t1]\nif t2 == key goto (9)\nt1 = t1 + 4\ngoto (4)\nfound = t1 / 4\ngoto (12)\nmiss = miss + 1\npos = found + 1")
for name, code, loop in (("original",c,(3,8)),("strength reduction",IV,(4,9)),("plus test replacement (i removed)",LT,(4,8))):
    print(f"\n{name.upper()}: {loop[1]-loop[0]+1} instructions in the loop")
    for n,i in enumerate(code,1): print(f"  {'*' if loop[0]<=n<=loop[1] else ' '} ({n}) {i}")
    for key in (9,3,8,100):
        x, y = run(c, dict(INPUT,key=key)), run(code, dict(INPUT,key=key))
        assert all(x.get(v)==y.get(v) for v in ("found","miss","pos")), (name,key)
    print("  same found/miss/pos for keys 9, 3, 8, 100: yes;  executed for an absent key:", run(code, dict(INPUT,key=100))["#executed"])
trace = []
_, _, counter, (B,V,use,deff,names) = live(c, {"found","miss"}, trace=trace)
s = lambda m: "{" + ",".join(sorted(names(m))) + "}"
print("\nUSE and DEF"); [print(f"  B{k+1}: use={s(use[k])} def={s(deff[k])}") for k in range(len(B))]
for r, row in enumerate(trace, 1):
    print(f"\nROUND {r}")
    for k,(OUT,IN) in enumerate(row): print(f"  B{k+1}: in={s(IN):<34} out={s(OUT)}")
print(f"\n{len(trace)} rounds (the last one changes nothing)")
print("found live on entry to header B2:", "found" in names(trace[-1][1][1]))
