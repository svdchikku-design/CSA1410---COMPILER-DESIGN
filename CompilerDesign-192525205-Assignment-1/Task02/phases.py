#!/usr/bin/env python3
"""Teaching demo: carries the sample mission through every compiler phase."""
import subprocess, re
out = subprocess.run(["./scanner","sample.ds"],capture_output=True,text=True).stdout
toks = [(l.split(None,3)[2], l.split(None,3)[3]) for l in out.splitlines() if l.startswith("line")]
pos = 0
def take(*kinds):
    global pos
    k,v = toks[pos]
    if k not in kinds: raise SystemExit(f"syntax error: expected {kinds}, got {k} {v}")
    pos += 1; return v
print("PHASE 1 - LEXICAL ANALYSIS (token stream)")
print(" ".join(f"<{k},{v}>" for k,v in toks))
take("MISSION"); name = take("IDENTIFIER"); take("IF")
conds = []
while True:
    conds.append((take("IDENTIFIER"), take("RELOP"), take("INTEGER","TIME","DECIMAL")))
    if toks[pos][0] != "AND": break
    take("AND")
take("THEN"); take("GOTO"); lat=take("DECIMAL"); lon=take("DECIMAL"); take("ALT"); alt=take("INTEGER")
take("LOG"); msg=take("STRING"); take("SEMI")
print("\nPHASE 2 - SYNTAX ANALYSIS (syntax tree)")
print(f"Mission({name})\n|-- If\n|   |-- AND")
for a,o,b in conds: print(f"|   |   |-- {o}({a}, {b})")
print(f"|-- Then\n    |-- Goto(lat={lat}, lon={lon})\n    |-- Alt({alt})\n    |-- Log({msg})")
print("\nPHASE 3 - SEMANTIC ANALYSIS")
types = {"battery":"int percent","wind":"int km/h","time":"time of day"}
def check(label, ok):
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
    if not ok: raise SystemExit("mission rejected")
for a,o,b in conds:
    check(f"{a} is declared ({types.get(a)})", a in types)
    check(f"{a} {o} {b} has compatible types", (a=="time") == (":" in b))
check("battery threshold within 0..100", all(0<=int(b)<=100 for a,o,b in conds if a=="battery"))
check("latitude within -90..90", -90<=float(lat)<=90)
check("longitude within -180..180", -180<=float(lon)<=180)
check("altitude within 0..120 m", 0<=int(alt)<=120)
def mins(v): return int(v[:2])*60+int(v[3:]) if ":" in v else int(v)
print("\nPHASE 4 - INTERMEDIATE CODE (three-address code)")
for i,(a,o,b) in enumerate(conds,1): print(f"  t{i} = {a} {o} {b}")
print("  t4 = t1 && t2\n  t5 = t4 && t3\n  ifFalse t5 goto L1")
print(f"  goto_wp {lat}, {lon}\n  set_alt {alt}\n  log {msg}\nL1:")
print("\nPHASE 5 - OPTIMISATION (short-circuit jumps, no temporaries, time folded to minutes)")
for a,o,b in conds: print(f"  ifFalse {a} {o} {mins(b)} goto L1")
print(f"  goto_wp {lat}, {lon}\n  set_alt {alt}\n  log {msg}\nL1:")
print("\nPHASE 6 - CODE GENERATION (illustrative flight-controller bytecode)")
neg = {">=":"JLT","<":"JGE","<=":"JGT",">":"JLE"}
for a,o,b in conds: print(f"  LOAD  {a.upper()}\n  CMPI  {mins(b)}\n  {neg[o]:<5} END")
print(f"  WAYPT {lat} {lon}\n  ALT   {alt}\n  LOG   {msg}\nEND:\n  HALT")
print("\nSYMBOL TABLE\n  name      kind        type")
print(f"  {name:<9} mission     -")
for a,o,b in conds: print(f"  {a:<9} sensor      {types[a]}")
print("\nERROR HANDLER: receives lexical, syntax and semantic errors with line numbers; this mission has none.")
