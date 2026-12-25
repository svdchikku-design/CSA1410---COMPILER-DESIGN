"""A1: costs of y = x + 1, frame layout, gcd stack."""
from codegen import cost
seqs = {"load-add-store": [("LD","R0","x"),("ADD","R0","#1"),("ST","y","R0")],
        "x already in R0, store": [("ADD","R0","#1"),("ST","y","R0")],
        "x in R0, result stays in R0": [("ADD","R0","#1")],
        "load constant first": [("LD","R0","#1"),("ADD","R0","x"),("ST","y","R0")]}
print("COSTS of y = x + 1")
for n,s in seqs.items(): print(f"  {n:<30}" + " ; ".join(f"{o} {a}, {b}" for o,a,b in s), f"  = {' + '.join(str(cost(i)) for i in s)} = {sum(map(cost,s))}")
items = ["return address","control link","return value","param a","param b","saved R0","saved R1","saved R2","temp t1"]
off, o = {}, 0
for x in items: off[x] = o; o += 2
SIZE, BASE, TOP = o, 256, 1024
print(f"\nFRAME of gcd (16-bit words): " + ", ".join(f"{x}@+{v}" for x,v in off.items()), f" size = {SIZE} bytes")
def gcd(a, b, stack, link):
    fp = BASE + SIZE*len(stack); stack.append(dict(fp=fp, a=a, b=b, link=link, ret="in main" if not stack else "in gcd", value=None))
    if b == 0:
        stack[-1]["value"] = a
        print("\nSTACK when gcd(4,0) is about to return")
        for f in reversed(stack):
            print(f"  frame at {f['fp']}..{f['fp']+SIZE-1}: gcd({f['a']},{f['b']})  return address {f['ret']}, control link {f['link']}, return value {f['value'] if f['value'] is not None else 'not yet'}, t1 = {f['a'] % f['b'] if f['b'] else 'unused'}")
        return a
    return gcd(b, a % b, stack, fp)
print("result:", gcd(12, 8, [], 0))
print(f"\nDEEPEST RECURSION: ({TOP} - {BASE}) // {SIZE} = {(TOP-BASE)//SIZE} frames")
def depth(a,b): return 1 if b == 0 else 1 + depth(b, a % b)
x, y = 1, 1
while x + y <= 32767: x, y = x + y, x
print(f"Worst case for 16-bit arguments: gcd({x},{y}) needs {depth(x,y)} frames = {depth(x,y)*SIZE} bytes")
