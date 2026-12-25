---
title: "Assignment 5 (CO5): Code Generation and Code Optimization"
subtitle: "Compiler Design, Unit V · SIMATS Engineering"
---


|Field|Entry|
|---|---|
|Student name|Saai Vardhan D|
|Register number|192525205|
|Nature|Individual|
|Total marks|50|
|Implementation|Python 3|

Folders: `src/` holds the compiler; `Task01`–`Task05` are A1–A5 and `Task06`–`Task09` are B1–B4. Outputs shown are copied from those runs.

# Part A. Design and pseudocode

## A1. Know the machine

### A1.1 Design choices

|Issue|Options|Choice for the controller|Reason|
|---|---|---|---|
|Input to the generator|syntax tree, DAG, three-address code|checked three-address code|easy to split into blocks and analyse|
|Target program|absolute, relocatable, assembly|absolute machine code|one small fixed memory, no linker or loader|
|Memory management|static, stack, heap|static globals plus a software stack|recursion needs a stack; no heap is needed|
|Instruction selection|template per statement, tree matching|cost-based templates that reuse registers|four instruction forms make tree matching unnecessary|
|Register allocation|none, local, graph colouring|local, next-use based; one register is the stack pointer|3 allocatable registers, small compile time|
|Evaluation order|source order, reordering|source order, reorder only independent expressions|simple and safe|

The generator may assume its input is type-checked, names are resolved and every jump target exists. The optimiser must never change the program's observable meaning: the values of live variables, the order of device outputs and calls, and any run-time fault such as division by zero.

### A1.2 Cost of y = x + 1

```
COSTS of y = x + 1
  load-add-store                LD R0, x ; ADD R0, #1 ; ST y, R0   = 2 + 1 + 2 = 5
  x already in R0, store        ADD R0, #1 ; ST y, R0   = 1 + 2 = 3
  x in R0, result stays in R0   ADD R0, #1   = 1 = 1
  load constant first           LD R0, #1 ; ADD R0, x ; ST y, R0   = 1 + 2 + 2 = 5
```

Choose ADD R0, #1 alone (cost 1) when x is already in R0, x is not needed again and y can stay in a register. Add ST y (cost 3) if y is live on exit from the block. Use load-add-store (cost 5) when x is not in a register. If x were needed later, it would first have to be copied or reloaded.

### A1.3 Run-time storage

|Region|Addresses|Use|
|---|---|---|
|Globals (static)|0–255|program globals and device state|
|Stack|256–1023|activation records, growing upward; temporaries live inside each frame|

With no hardware stack, R3 holds the current frame address, and call and return are done with jumps and explicit stores.

```
ALGORITHM LayoutFrame(Proc)
INPUT:  Proc with parameters, locals, registers used, temporaries (each with a width)
OUTPUT: offset[item] for every item, and frameSize
BEGIN
  offset_now ← 0
  items ← <returnAddress, controlLink, returnValue> + Proc.params + Proc.locals
          + Proc.savedRegisters + Proc.temporaries
  FOR each x IN items DO
      offset[x] ← offset_now
      offset_now ← offset_now + width(x)
  END FOR
  frameSize ← offset_now
  RETURN offset, frameSize
END
```

One fixed location per local cannot support recursion: the second activation of gcd would overwrite a, b and the return address of the first, which is still needed. Each call needs a fresh copy. `a mod b` is computed as a − (a / b) × b because the target has no MOD instruction.

### A1.4 gcd(12, 8)

```
FRAME of gcd (16-bit words): return address@+0, control link@+2, return value@+4, param a@+6, param b@+8, saved R0@+10, saved R1@+12, saved R2@+14, temp t1@+16  size = 18 bytes

STACK when gcd(4,0) is about to return
  frame at 292..309: gcd(4,0)  return address in gcd, control link 274, return value 4, t1 = unused
  frame at 274..291: gcd(8,4)  return address in gcd, control link 256, return value not yet, t1 = 0
  frame at 256..273: gcd(12,8)  return address in main, control link 0, return value not yet, t1 = 4
result: 4

DEEPEST RECURSION: (1024 - 256) // 18 = 42 frames
Worst case for 16-bit arguments: gcd(28657,17711) needs 22 frames = 396 bytes
```

## A2. From instruction list to flow graph

### A2.1 Leaders
Rules: the first instruction; every jump target; every instruction after a jump.

```
LEADERS
  leader (1): first instruction
  leader (3): target of the jump at (8)
  leader (4): follows the jump at (3)
  leader (7): follows the jump at (6)
  leader (9): target of the jump at (6); follows the jump at (8)
  leader (11): target of the jump at (3); follows the jump at (10)
  leader (12): target of the jump at (10)

LEADERS if (8) is goto (4)
  leader (1): first instruction
  leader (4): follows the jump at (3); target of the jump at (8)
  leader (7): follows the jump at (6)
  leader (9): target of the jump at (6); follows the jump at (8)
  leader (11): target of the jump at (3); follows the jump at (10)
  leader (12): target of the jump at (10)
```

### A2.2 Flow graph

```
ALGORITHM BuildFlowGraph(Code[1..n])
OUTPUT: list of blocks, succ[b] and pred[b] for every block
BEGIN
  IF n = 0 THEN RETURN empty graph END IF
  leaders ← {1}
  FOR i ← 1 TO n DO
      IF Code[i] is a conditional or unconditional jump THEN
          leaders ← leaders ∪ {target(Code[i])}          // if 1 ≤ target ≤ n
          IF i < n THEN leaders ← leaders ∪ {i + 1} END IF
      END IF
  END FOR
  sort leaders; block b runs from its leader to the instruction before the next leader
  FOR each block b, with last instruction L DO
      IF L is a jump AND target(L) ≤ n THEN add block_of(target(L)) to succ[b] END IF
      IF L is not an unconditional jump AND b is not the last block THEN
          add b + 1 to succ[b]                            // conditional jump or fall-through
      END IF
  END FOR
  FOR each b, FOR each s IN succ[b] DO add b to pred[s] END FOR
END
```


```
BLOCKS
  B1 = (1)-(2)   succ ['B2']   pred []
  B2 = (3)-(3)   succ ['B6', 'B3']   pred ['B1', 'B4']
  B3 = (4)-(6)   succ ['B5', 'B4']   pred ['B2']
  B4 = (7)-(8)   succ ['B2']   pred ['B3']
  B5 = (9)-(10)   succ ['B7']   pred ['B3']
  B6 = (11)-(11)   succ ['B7']   pred ['B2']
  B7 = (12)-(12)   succ []   pred ['B5', 'B6']
edges: 8
```


![](Task02/outputs/flow.png){height=6.2in}

Header: B2, instruction (3). Back edge: B4 → B2. Loop exits: B2 → B6 (to 11) and B3 → B5 (to 9). The graph has 8 edges.

### A2.3 Next use

```
ALGORITHM NextUse(Block, LiveAtExit)
BEGIN
  FOR each name x DO state[x] ← (dead, none) END FOR
  FOR each x IN LiveAtExit DO state[x] ← (live, none) END FOR
  FOR i ← last instruction of Block DOWNTO first DO
      attach to instruction i the current state of its result and operands
      IF i defines x THEN state[x] ← (dead, none) END IF      // definition first
      FOR each operand y of i DO state[y] ← (live, i) END FOR  // so x = x + 1 keeps x live
  END FOR
END
```

Program variables are treated as live at a block end because another block may read them; compiler temporaries are dead because this code creates and uses each one within a single block.

```
NEXT USE (4)-(6)   (live at exit: program variables; temporaries dead)
  (4) t1 = 4 * i                  i: live | t1: live, next use (5)
  (5) t2 = a[t1]                  t1: dead | t2: live, next use (6)
  (6) if t2 == key goto (9)       key: live | t2: dead

NEXT USE (7)-(8)   (live at exit: program variables; temporaries dead)
  (7) i = i + 1                   i: live
  (8) goto (3)                    

NEXT USE (4)-(6) with t3 = t1 + t2 inserted before the test (test renumbered 7)   (live at exit: program variables; temporaries dead)
  (4) t1 = 4 * i                  i: live | t1: live, next use (5)
  (5) t2 = a[t1]                  t1: live, next use (6) | t2: live, next use (6)
  (6) t3 = t1 + t2                t1: dead | t2: live, next use (7) | t3: dead
  (7) if t2 == key goto (9)       key: live | t2: dead
```

### A2.4 Understanding

- t1 and t2 are used only inside (4)–(6). found and i are program variables that later blocks read.
- With t3 = t1 + t2 before the test, t1 stays live after (5) with next use (6), and t2's next use moves from the test to (6), then to (7). t3 is never used, so it is dead at once.
- The flow graph shows every possible route, including the back edge. The list order hides which instruction can follow which.

## A3. A generator that tracks values

### A3.1 Tables

|Table|Records|Changes when|
|---|---|---|
|Register descriptor|names whose current value each register holds|load, operation, copy, spill|
|Address descriptor|whether each value is in registers, memory or both|load, store, redefinition|
|Next-use data|whether a name is live and where it is next used|computed backward per block|

### A3.2 Register choice

```
ALGORITHM GetReg(state, pinned)
BEGIN
  FOR r ← 0 TO k - 1 DO
      IF r ∉ pinned AND no name in Reg[r] is live THEN clear Reg[r]; RETURN r END IF
  END FOR
  C ← registers not in pinned
  choose v ∈ C by the smallest key (needsStore(v), -nextUseDistance(v), v)
  FOR each live x IN Reg[v] whose memory copy is stale DO emit ST x, Rv END FOR
  clear Reg[v]; RETURN v
END

ALGORITHM Operand(y, state, pinned)          // returns a register holding y
BEGIN
  IF y ∈ Reg[r] for some r THEN RETURN r END IF
  r ← GetReg(state, pinned); emit LD Rr, y; Reg[r] ← {y}; RETURN r
END

ALGORITHM GenerateStatement(x = y op z)
BEGIN
  ry ← Operand(y, state, {register of z})
  IF Reg[ry] holds another value that is still live THEN      // it is about to be destroyed
      IF a dead or empty register s exists THEN emit LD Rs, Rry; Reg[s] ← Reg[ry]
      ELSE store the values in Reg[ry] whose memory copy is stale
      END IF
  END IF
  emit op Rry, (register of z, or memory z, or #z)
  remove x from every register; Reg[ry] ← {x}; mark x's memory copy stale
END
```

**Rule:** give up a value that is dead or already in memory if possible, otherwise the one whose next use is farthest away, and break ties by the lowest register number.

### A3.3 and A3.4 Trace and reordering

```
ORIGINAL ORDER
  (1) t1 = a + b
      code: LD R0, a; ADD R0, b
      registers: R0={t1} R1={}
      addresses: t1@R0
  (2) t2 = c * d
      code: LD R1, c; MUL R1, d
      registers: R0={t1} R1={t2}
      addresses: t1@R0  t2@R1
  (3) t3 = e - f
      code: ST t1, R0; LD R0, e; SUB R0, f
      registers: R0={t3} R1={t2}
      addresses: t2@R1  t3@R0
  (4) t4 = t2 + t3
      code: ADD R1, R0
      registers: R0={t3} R1={t4}
      addresses: t2@  t3@R0  t4@R1
  (5) r = t4 * t1
      code: MUL R1, t1
      registers: R0={t3} R1={r}
      addresses: r@R1  t2@  t3@R0  t4@
  end of block: ST r, R1
  cost 19, spills 1; result r = 340 (three-address: 340)

REORDERED t2,t3,t4,t1,r
  (1) t2 = c * d
      code: LD R0, c; MUL R0, d
      registers: R0={t2} R1={}
      addresses: t2@R0
  (2) t3 = e - f
      code: LD R1, e; SUB R1, f
      registers: R0={t2} R1={t3}
      addresses: t2@R0  t3@R1
  (3) t4 = t2 + t3
      code: ADD R0, R1
      registers: R0={t4} R1={t3}
      addresses: t2@  t3@R1  t4@R0
  (4) t1 = a + b
      code: LD R1, a; ADD R1, b
      registers: R0={t4} R1={t1}
      addresses: t1@R1  t2@  t3@  t4@R0
  (5) r = t4 * t1
      code: MUL R0, R1
      registers: R0={r} R1={t1}
      addresses: r@R0  t1@R1  t2@  t3@  t4@
  end of block: ST r, R0
  cost 16, spills 0; result r = 340 (three-address: 340)

NAIVE code cost 30
B1:
    LD  R0, a
    ADD R0, b
    ST  t1, R0
    LD  R0, c
    MUL R0, d
    ST  t2, R0
    LD  R0, e
    SUB R0, f
    ST  t3, R0
    LD  R0, t2
    ADD R0, t3
    ST  t4, R0
    LD  R0, t4
    MUL R0, t1
    ST  r, R0
```

The original order costs 19 with one spill of t1; naive code costs 30. The order t2, t3, t4, t1, r costs 16 with no spill, because t1 is computed just before it is needed. To find such an order, the generator needs the dependency DAG and the number of registers each subtree needs (values alive at once), and must evaluate the subtree needing more first.

## A4. Safe improvement of a basic block

### A4.1 The fault

```
DropUnused deletes: ['t5 = t4 + 1', 'x = y * 2']
leaves: ['t1 = a + b', 't2 = t1 * c', 't4 = t2 * 3', 'x = t2 + 1', 'y = t1 - x']
```

`x = y * 2` is wrongly deleted: no later statement reads x, but x is live on exit. `t4 = t2 * 3` is left behind: it was checked while t5 still used it, and t5 was deleted afterwards. The method ignores live-on-exit names and works in the wrong direction.

### A4.2 DAG design

```
ALGORITHM OptimiseBlock(Block, LiveOut)
BEGIN
  current ← empty map (name → node); table ← empty map (op, children → node)
  FOR each statement x = y op z IN Block DO
      a ← current[y] or a new leaf for y;   b ← current[z] or a new leaf for z
      IF a and b are constants THEN n ← leaf(fold(a op b))
      ELSE IF (op ∈ {+,-} AND b = 0) OR (op ∈ {*,/} AND b = 1) THEN n ← a
      ELSE IF (op = + AND a = 0) OR (op = * AND a = 1) THEN n ← b
      ELSE IF (op, a, b) ∈ table (either order for + and *) THEN n ← table[(op, a, b)]
      ELSE n ← new node(op, a, b); table[(op, a, b)] ← n
      END IF
      remove x from names(current[x]); current[x] ← n; add x to names(n)
  END FOR
  needed ← nodes reached from nodes whose names meet LiveOut, and from every division
  order ← needed in creation order                     // operands are created before users
  save into a fresh temporary any entry value that is overwritten before its last reader
  FOR each operator node n IN order DO
      pick a result name: a live name of n, else a temporary (fresh if the name is still in use)
      emit name = place(left) op place(right); place[n] ← name
  END FOR
  FOR each live name x whose node's place is not x DO emit x = place[current[x]] END FOR
END
```

Instructions are written in node creation order, a topological order, so every operand is computed before it is used.

### A4.3 Results
**Block 1**

![](Task04/outputs/block1.png){width=3.2in}

**Block 2**

![](Task04/outputs/block2.png){width=3.2in}


```
BLOCK 1  live on exit ['x', 'y']
  DAG nodes: n0:a names=[]  n1:b names=[]  n2:+[0, 1] names=['t1']  n3:c names=[]  n4:*[2, 3] names=['t2']  n5:3 names=[]  n6:*[4, 5] names=['t4']  n7:1 names=[]  n8:+[6, 7] names=['t5']  n9:+[4, 7] names=[]  n10:-[2, 9] names=['y']  n11:2 names=[]  n12:*[10, 11] names=['x']
    x: strength reduction possible (y * 2 = y + y)
  optimised: t1 = a + b; t2 = t1 * c; t3 = t2 + 1; y = t1 - t3; x = y * 2   (7 -> 5 statements, 2 removed)
  same results: {'x': (-32, -32), 'y': (-16, -16)}

BLOCK 2  live on exit ['w']
  DAG nodes: n0:k names=['p1', 'p5']  n1:0 names=[]  n2:3 names=[]  n3:4 names=[]  n4:12 names=['p2']  n5:*[0, 4] names=['p3']  n6:m names=[]  n7:2 names=[]  n8:*[6, 7] names=['p4']  n9:+[5, 0] names=['w']
    p1: algebraic identity (p1 = k + 0)
    p2: constant folding -> 12
    p4: strength reduction possible (m * 2 = m + m)
    p5: algebraic identity (p5 = k + 0)
  optimised: t1 = k * 12; w = t1 + k   (6 -> 2 statements, 4 removed)
  same results: {'w': (65, 65)}
```

Steps used: algebraic identity (k + 0), constant folding (3 × 4), common sub-expression (the second k + 0), strength reduction (m × 2 → m + m, then removed) and dead code (p4). In block 1, y × 2 could become y + y, but it gains nothing under this cost model, so it is left.

**Peephole rules**

```
ST x, R ; LD R, x      ->  ST x, R                 (only if the LD is not a jump target)
ST x, R ; LD S, x      ->  ST x, R ; LD S, R
JMP L ; L:             ->  L:
ADD R, #0  or  MUL R, #1  ->  (removed)
```


```
PEEPHOLE on a sample
before
    ST  x, R0
    LD  R0, x
    ADD R0, #0
    JMP B9
B9:
    MUL R0, #1
    ST  y, R0
after
    ST  x, R0
B9:
    ST  y, R0
```

### A4.4 Pointers and calls
After `*p = 5`, any node that depends on a memory value p could point to (globals, arrays and variables whose address was taken) can no longer be shared: a later read must create a new leaf. A call does the same for globals and anything reachable through its arguments. Pure compiler temporaries are unaffected. The broken assumption is that a name's value changes only by an explicit assignment to that name.

## A5. What the whole program knows

### A5.1 Improvements to the search loop

|Source|Found in the loop?|Safe when|
|---|---|---|
|Common sub-expression|no: nothing is computed twice|operands unchanged on every path|
|Copy propagation|no copy inside the loop|neither name changes in between|
|Dead code|none|value not live afterwards, no fault or effect|
|Constant folding|none|both operands constant|
|Code motion|none: 4\*i changes each time|operands invariant; no new fault|
|Induction variable|t1 = 4\*i follows i|i changes only by i = i + 1, no overflow|

Strength reduction keeps 6 loop instructions and only swaps a multiply for an add, which the common cost model does not reward. Also replacing the test `i >= n` with `t1 >= 4n` removes i and leaves 5. This needs n unchanged in the loop, no overflow of 4n, and found recovered as t1 / 4.

```
ORIGINAL: 6 instructions in the loop
    (1) i = 0
    (2) found = -1
  * (3) if i >= n goto (11)
  * (4) t1 = 4 * i
  * (5) t2 = a[t1]
  * (6) if t2 == key goto (9)
  * (7) i = i + 1
  * (8) goto (3)
    (9) found = i
    (10) goto (12)
    (11) miss = miss + 1
    (12) pos = found + 1
  same found/miss/pos for keys 9, 3, 8, 100: yes;  executed for an absent key: 35

STRENGTH REDUCTION: 6 instructions in the loop
    (1) i = 0
    (2) t1 = 0
    (3) found = -1
  * (4) if i >= n goto (12)
  * (5) t2 = a[t1]
  * (6) if t2 == key goto (10)
  * (7) i = i + 1
  * (8) t1 = t1 + 4
  * (9) goto (4)
    (10) found = i
    (11) goto (13)
    (12) miss = miss + 1
    (13) pos = found + 1
  same found/miss/pos for keys 9, 3, 8, 100: yes;  executed for an absent key: 36

PLUS TEST REPLACEMENT (I REMOVED): 5 instructions in the loop
    (1) lim = 4 * n
    (2) t1 = 0
    (3) found = -1
  * (4) if t1 >= lim goto (11)
  * (5) t2 = a[t1]
  * (6) if t2 == key goto (9)
  * (7) t1 = t1 + 4
  * (8) goto (4)
    (9) found = t1 / 4
    (10) goto (12)
    (11) miss = miss + 1
    (12) pos = found + 1
  same found/miss/pos for keys 9, 3, 8, 100: yes;  executed for an absent key: 31
```

### A5.2 Live variables
**use[B]**: names read in B before any definition in B. **def[B]**: names assigned in B. The analysis runs backward, joins with union where paths split, starts from empty sets, and stops because the sets only grow and are bounded by the finite set of names.

```
ALGORITHM LiveVariables(Graph, LiveAtProgramExit)
BEGIN
  FOR each block b DO compute use[b], def[b]; in[b] ← ∅; out[b] ← ∅ END FOR
  REPEAT
      changed ← false
      FOR each block b DO
          out[b] ← ∪ in[s] over successors s of b
          IF control can leave the program from b THEN out[b] ← out[b] ∪ LiveAtProgramExit END IF
          newIn ← use[b] ∪ (out[b] − def[b])
          IF newIn ≠ in[b] THEN in[b] ← newIn; changed ← true END IF
      END FOR
  UNTIL changed = false
END
```

### A5.3 Iteration table (program order)

```
USE and DEF
  B1: use={} def={found,i}
  B2: use={i,n} def={}
  B3: use={i,key} def={t1,t2}
  B4: use={i} def={i}
  B5: use={i} def={found}
  B6: use={miss} def={miss}
  B7: use={found} def={pos}

ROUND 1
  B1: in={}                                 out={}
  B2: in={i,n}                              out={}
  B3: in={i,key}                            out={}
  B4: in={i,n}                              out={i,n}
  B5: in={i}                                out={}
  B6: in={miss}                             out={}
  B7: in={found,miss}                       out={found,miss}

ROUND 2
  B1: in={n}                                out={i,n}
  B2: in={i,key,miss,n}                     out={i,key,miss}
  B3: in={i,key,n}                          out={i,n}
  B4: in={i,key,miss,n}                     out={i,key,miss,n}
  B5: in={i,miss}                           out={found,miss}
  B6: in={found,miss}                       out={found,miss}
  B7: in={found,miss}                       out={found,miss}

ROUND 3
  B1: in={key,miss,n}                       out={i,key,miss,n}
  B2: in={found,i,key,miss,n}               out={found,i,key,miss,n}
  B3: in={i,key,miss,n}                     out={i,key,miss,n}
  B4: in={found,i,key,miss,n}               out={found,i,key,miss,n}
  B5: in={i,miss}                           out={found,miss}
  B6: in={found,miss}                       out={found,miss}
  B7: in={found,miss}                       out={found,miss}

ROUND 4
  B1: in={key,miss,n}                       out={found,i,key,miss,n}
  B2: in={found,i,key,miss,n}               out={found,i,key,miss,n}
  B3: in={found,i,key,miss,n}               out={found,i,key,miss,n}
  B4: in={found,i,key,miss,n}               out={found,i,key,miss,n}
  B5: in={i,miss}                           out={found,miss}
  B6: in={found,miss}                       out={found,miss}
  B7: in={found,miss}                       out={found,miss}

ROUND 5
  B1: in={key,miss,n}                       out={found,i,key,miss,n}
  B2: in={found,i,key,miss,n}               out={found,i,key,miss,n}
  B3: in={found,i,key,miss,n}               out={found,i,key,miss,n}
  B4: in={found,i,key,miss,n}               out={found,i,key,miss,n}
  B5: in={i,miss}                           out={found,miss}
  B6: in={found,miss}                       out={found,miss}
  B7: in={found,miss}                       out={found,miss}

5 rounds (the last one changes nothing)
found live on entry to header B2: True
```

found is live into the loop header, so statement (2) `found = -1` is **not** dead: on the path (3) → (11) its value is still needed, both by (12) and at the end of the code. (If only found and miss are live at the end, then `pos` in statement (12) is not needed afterwards, but found still is.)

### A5.4 Other analyses

|Analysis|Direction|Join|Start|
|---|---|---|---|
|Live variables|backward|union|empty|
|Reaching definitions|forward|union|empty|
|Available expressions|forward|intersection|all expressions, except empty at entry|

Available expressions is conservative because it requires the expression on every path in the graph, including paths that can never execute. The optimiser then recomputes a value it could have reused (shown in B3.2).

# Part B. Programming and experimental study

## B1. Build and measure the code generator

Sources: `tac.py` (blocks, next-use, interpreter) and `codegen.py` (generator, peephole, target interpreter). Indexed load `LD R, a(Ri)` was added for `a[t1]`, since the common instruction set cannot index an array.

### B1.1 Correctness

```
CORRECTNESS (three-address result vs generated code, k = 2)
  PASS  search, key present        expected {'found': 2, 'miss': 0, 'pos': 3} got {'found': 2, 'miss': 0, 'pos': 3}   catches: loop, both exits, indexed load
  PASS  search, key absent         expected {'found': -1, 'miss': 1, 'pos': 0} got {'found': -1, 'miss': 1, 'pos': 0}   catches: exit through the bound test
  PASS  self update x = y - x      expected {'x': 7} got {'x': 7}   catches: old value of x must be read before x is redefined
  PASS  jump to last instruction   expected {'r': 2, 's': 1} got {'r': 2, 's': 1}   catches: block boundaries and a one-instruction block
  PASS  empty program              expected {} got {}   catches: no blocks must not crash
  PASS  register pressure          expected {'w': 830} got {'w': 830}   catches: forces spills and victim choice
```


```
RANDOM TEST: 6000 random programs, 66000 compiled executions, all agree with the three-address code
```

### B1.2 Design versus program

1. **Copy before a destructive operation.** OP overwrites its register, so a live left operand must be copied or stored first. My first pseudocode did not say this.
2. **Branch operands.** Random testing found that loading the left operand of a branch could overwrite a temporary that held the right operand. The branch now passes the true live state to GetReg and pins that register.
3. **Program exit.** Random testing also found liveness lost when a block can both fall through and jump past the last instruction. The exit values are now joined into such blocks.
4. **Block end.** Live values are stored before the jump, not after it.

### B1.3 Two policies
Version 1 gives up the least recently used register. Version 2 gives up a value already in memory first, then the one used farthest ahead. I expected version 2 to need fewer stores and reloads, because a value already in memory costs nothing to drop.

### B1.4 Measurements

```
MEASUREMENTS: search, key present   blocks=7 edges=8
  k  version   instr  loads  stores  spills  regs  cost  executed
  2  1 LRU     26     7      6       0       2     41    45
  2  2 next-use26     7      6       0       2     41    45
  3  1 LRU     26     7      6       0       2     41    45
  3  2 next-use26     7      6       0       2     41    45
  4  1 LRU     26     7      6       0       2     41    45
  4  2 next-use26     7      6       0       2     41    45
  6  1 LRU     26     7      6       0       2     41    45
  6  2 next-use26     7      6       0       2     41    45

MEASUREMENTS: register pressure   blocks=1 edges=0
  k  version   instr  loads  stores  spills  regs  cost  executed
  2  1 LRU     17     5      4       3       2     33    17
  2  2 next-use16     4      4       3       2     31    16
  3  1 LRU     15     4      3       2       3     28    15
  3  2 next-use15     4      3       2       3     28    15
  4  1 LRU     14     4      2       1       4     25    14
  4  2 next-use14     4      2       1       4     25    14
  6  1 LRU     14     4      1       0       5     23    14
  6  2 next-use14     4      1       0       5     23    14
```

**Interpretation.** The search program has very short live ranges, so no register is ever given up and both versions are identical for every k. On the pressure block both versions spill the **same number** of times (3, 2, 1, 0 for k = 2, 3, 4, 6). Version 2 is better only at k = 2, with one reload fewer (cost 31 against 33). From k = 3 the two give the same result. My expectation was only partly right.

**Target code for the search program**

```
TARGET CODE for the search program (k = 2)
B1:
    LD  R0, #0
    LD  R1, #-1
    ST  found, R1
    ST  i, R0
B3:
    LD  R0, i
    SUB R0, n
    JGT R0, B11
    JEQ R0, B11
B4:
    LD  R0, #4
    MUL R0, i
    LD  R0, a(R0)
    SUB R0, key
    JEQ R0, B9
B7:
    LD  R0, i
    ADD R0, #1
    ST  i, R0
    JMP B3
B9:
    LD  R0, i
    ST  found, R0
    JMP B12
B11:
    LD  R0, miss
    ADD R0, #1
    ST  miss, R0
B12:
    LD  R0, found
    ADD R0, #1
    ST  pos, R0
```

## B2. Same expression, different order

```
PREDICTION (made before running)
  smallest k with no spill: Order 1 = 4, Order 2 = 3
  k=2: Order 1 first spills at t3 (t1, t2 occupy both registers); Order 2 at t4 (t5 and t3 occupy both)
  k=3: Order 1 first spills at t4; Order 2 no spill.   k=4: no spill in either

Order 1: t1 = a + b; t2 = c + d; t3 = e + f; t4 = g + h; t5 = t1 * t2; t6 = t3 * t4; r = t5 - t6
  maximum temporaries alive at once: 4
  k=2: loads=6 stores=4 spills=3 cost=32 first spill: (3) t3 = e + f  (spills t1)
  k=3: loads=5 stores=2 spills=1 cost=25 first spill: (4) t4 = g + h  (spills t3)
  k=4: loads=4 stores=1 spills=0 cost=21 first spill: none

Order 2: t1 = a + b; t2 = c + d; t5 = t1 * t2; t3 = e + f; t4 = g + h; t6 = t3 * t4; r = t5 - t6
  maximum temporaries alive at once: 3
  k=2: loads=5 stores=2 spills=1 cost=25 first spill: (5) t4 = g + h  (spills t5)
  k=3: loads=4 stores=1 spills=0 cost=21 first spill: none
  k=4: loads=4 stores=1 spills=0 cost=21 first spill: none

Own chain expression: t1 = a + b; t2 = t1 * c; t3 = t2 - d; t4 = t3 + e; t5 = t4 * f; t6 = t5 - g; r = t6 + h
  maximum temporaries alive at once: 1
  k=1: loads=1 stores=1 spills=0 cost=18 first spill: none
  k=2: loads=1 stores=1 spills=0 cost=18 first spill: none
  k=3: loads=1 stores=1 spills=0 cost=18 first spill: none
```

**Comparison with the prediction.** The no-spill needs (4 and 3) and the first-spill statements all matched. For k = 3 on Order 1 the value spilled at t4 was t3.

**Why.** Order 1 finishes all four sums before using any, so four values are alive. Order 2 consumes a pair of sums early, so at most three are alive. The expression is a balanced tree: a node needs one more register than its children when both need the same number, so balanced trees need the most. A left-leaning chain needs the fewest, because every right operand is a plain variable that stays in memory: the seven-operation chain above runs in **one** register.

## B3. Whole-program analysis

Version 1 sweeps all blocks in program order. Version 2 keeps a pending set; for liveness (backward) it takes the highest-numbered block so that successors are usually done first, and for available expressions (forward) the lowest-numbered so predecessors are done first.

### B3.1 Small programs

|Program|Facts by hand|Facts by program|Same?|
|---|---|---|---|
|1 straight line|live-in {a,b}; available {}|identical|yes|
|2 if/else|a+b available in B2–B4|identical|yes|
|3 loop|nothing available at the header|identical|yes|


```
PROGRAM 1: x = a + b; y = a + b; z = x * y; a = z + 1; w = a + b
  live-in  by hand [['a', 'b']]
  live-in  program [['a', 'b']]   same: True
  avail-in by hand [[]]
  avail-in program [[]]   same: True
  optimised: u1 = a + b; x = u1; y = u1; z = x * y; a = z + 1; u1 = a + b; w = u1
  same output before and after for 3 inputs: True

PROGRAM 2: x = a + b; if a > b goto (5); y = x * 2; goto (6); y = x - 1; z = a + b
  live-in  by hand [['a', 'b'], ['a', 'b', 'x'], ['a', 'b', 'x'], ['a', 'b', 'y']]
  live-in  program [['a', 'b'], ['a', 'b', 'x'], ['a', 'b', 'x'], ['a', 'b', 'y']]   same: True
  avail-in by hand [[], ['a+b'], ['a+b'], ['a+b']]
  avail-in program [[], ['a+b'], ['a+b'], ['a+b']]   same: True
  optimised: u1 = a + b; x = u1; if a > b goto (6); y = x * 2; goto (7); y = x - 1; z = u1
  same output before and after for 3 inputs: True

PROGRAM 3: s = 0; i = 0; if i >= n goto (8); t1 = k * 2; s = s + t1; i = i + 1; goto (3); r = s + 0
  live-in  by hand [['k', 'n'], ['i', 'k', 'n', 's'], ['i', 'k', 'n', 's'], ['s']]
  live-in  program [['k', 'n'], ['i', 'k', 'n', 's'], ['i', 'k', 'n', 's'], ['s']]   same: True
  avail-in by hand [[], [], [], []]
  avail-in program [[], [], [], []]   same: True
  optimised: s = 0; i = 0; if i >= n goto (8); t1 = k * 2; s = s + t1; i = i + 1; goto (3); r = s + 0
  same output before and after for 3 inputs: True
```

### B3.2 Cautious and unsafe cases

```
CAUTIOUS CASE
  (1) if p > 0 goto (3)
  (2) goto (4)
  (3) u = a + b
  (4) if p <= 0 goto (6)
  (5) goto (7)
  (6) v = a + b
  (7) w = a + b
  blocks: [(1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6), (7, 7)] 
  available at entry of the last block (7): nothing
  optimised w is still recomputed: True
  real runs: p=1 executes (3) then (7); p=-1 executes (6) then (7). The path B1->B2->B3(4)->B(7) skipping (3) and (6) exists only in the graph.

UNSAFE TRANSFORMATIONS
  reuse across a change of a: correct y=4, transformed y=3
  division moved above its guard (d=0): original s=1, transformed code: DIVISION BY ZERO
```

### B3.3 Growth

```
GROWTH  (live + available together; set ops = bit-vector operations)
  loops depth blocks exprs names sweeps V1 visits V2 set ops V1 set ops V2 V1/V2  blocks x sweeps ms V2
  1     1     4      5     9     4+2       11        96         46         2.1    24              0.0
  1     2     7      6     10    6+2       20        232        86         2.7    56              0.1
  1     4     13     8     12    10+2      50        660        220        3.0    156             0.1
  1     8     25     12    16    18+2      158       2140       704        3.0    500             0.3
  2     2     13     10    14    6+2       38        440        166        2.7    104             0.1
  4     2     25     18    22    6+2       74        856        326        2.6    200             0.2
  8     2     49     34    38    6+2       146       1688       646        2.6    392             0.6
  16    2     97     66    70    6+2       290       3352       1286       2.6    776             2.0
  32    2     193    130   134   6+2       578       6680       2566       2.6    1544            6.8
  64    2     385    258   262   6+2       1154      13336      5126       2.6    3080            26.9
  128   2     769    514   518   6+2       2306      26648      10246      2.6    6152            101.7
  32    4     385    194   198   10+2      1538      20004      6854       2.9    4620            24.1
```

**Against the A5.2 estimate.** Version 1 set operations are close to 4 × blocks × sweeps (26,648 against 6,152 at 769 blocks), and each operation works on a vector as long as the number of names or expressions, so the bit work is sweeps × blocks × vector length, as predicted.

### B3.4 Judgement

- The worklist saved a factor of about 2 to 3 in set operations.
- Sweeps depend on **nesting depth** (10 at depth 4, 18 at depth 8), not on the number of sequential loops (constant at depth 2).
- I assume a budget of 50 ms per function, so that a build of many functions still feels immediate to a developer. On this machine the worklist took about 27 ms at 385 blocks and about 100 ms at 769 blocks. I would therefore skip global analysis above roughly **500 blocks**. Times grow faster than operation counts because the bit vectors and my graph construction also grow. The limit is specific to this Python prototype.

## B4. Optimisation levels

### B4.1 Levels

|Level|Passes in order|
|---|---|
|none|load, operate, store for every statement|
|size|global dead code → DAG per block → global dead code → next-use register allocation (k = 4) → peephole|
|speed|size passes plus loop rotation before code generation|

**Why the order matters.** Dead-code removal first gives the DAG less to build. The DAG leaves temporaries that the second dead-code pass removes. Peephole runs last because store-load pairs and jumps to the next instruction appear only in target code. Global common sub-expression elimination was built but **left out**, on the evidence in B4.2.

```
LEVELS
  program   level           TAC in  TAC out target  cost  bytes  executed  run cost   effort
  search    none            12      12      30      49    98     99        162        12
  search    size            12      12      26      41    82     79        122        199
  search    speed           12      13      27      42    84     64        101        213
  sensor    none            10      10      29      53    106    29        53         10
  sensor    size            10      6       13      21    42     13        21         100
  sensor    speed           10      6       13      21    42     13        21         106
  sum loop  none            8       8       21      34    68     711       1167       8
  sum loop  size            8       8       19      30    60     660       1016       124
  sum loop  speed           8       9       19      30    60     509       814        134
```

Bytes are 2 per instruction word (cost × 2). Effort counts statements processed and bit-vector operations.

### B4.2 Counter-cases
- **Speed larger than size:** the search program is 42 cost units at speed against 41 at size, although it executes fewer instructions (64 against 79). The sensor program has no loop, so speed gives no improvement.
- **Pass order and CSE:** on the sensor program, adding global CSE makes the code worse (22 or 23 against 21) and costs more effort. In this cost model saving and reloading a shared value is no cheaper than recomputing an addition.

```
COUNTER-CASE 1: global CSE and pass order (size level variants)
  program   level           TAC in  TAC out target  cost  bytes  executed  run cost   effort
  search    dead,dag,dead       TAC 12   target 26   cost 41   effort 199
  sensor    dead,dag,dead       TAC 6    target 13   cost 21   effort 100
  sum loop  dead,dag,dead       TAC 8    target 19   cost 30   effort 124
  search    dead,dag,cse,dead   TAC 12   target 26   cost 41   effort 257
  sensor    dead,dag,cse,dead   TAC 7    target 14   cost 22   effort 127
  sum loop  dead,dag,cse,dead   TAC 8    target 19   cost 30   effort 161
  search    dead,cse,dag,dead   TAC 12   target 26   cost 41   effort 257
  sensor    dead,cse,dag,dead   TAC 6    target 14   cost 23   effort 132
  sum loop  dead,cse,dag,dead   TAC 8    target 19   cost 30   effort 161
```

### B4.3 Decision note

- **Default: size.** Both models must fit their memory, developers compile often, and on the test programs size is never larger than speed. **Speed** is on request, typically for the 32 KB model with loop-heavy code.
- **Guaranteed:** every level keeps the program's meaning for the features tested. **Not guaranteed:** the smallest or fastest possible code.
- **New target:** write a new instruction table, cost function and register count. The code generator and peephole rules must be kept separate from the three-address optimisations so that only they change.
- **Large functions:** above about 500 blocks (measured here), skip the global passes and keep block-local optimisation.
- **Before changing the default:** compare code size and executed cost on real firmware programs, compile time, whether each still fits 2 KB, and that all correctness tests pass. Battery use follows executed cost only roughly, so it should be measured on the device.

# Appendix. Source code

**src/tac.py**

```
"""Three-address code: parser, interpreter, leaders, blocks, flow graph, next-use."""
import re
OPS = {"+":"ADD", "-":"SUB", "*":"MUL", "/":"DIV"}
REL = {"<":lambda a,b:a<b, ">":lambda a,b:a>b, "==":lambda a,b:a==b, "<=":lambda a,b:a<=b, ">=":lambda a,b:a>=b, "!=":lambda a,b:a!=b}
class I:
    """kind: bin(dst,op,a,b) copy(dst,a) load(dst,arr,a) goto(target) if(a,op,b,target)"""
    def __init__(s, kind, dst=None, a=None, b=None, op=None, target=None):
        s.kind, s.dst, s.a, s.b, s.op, s.target = kind, dst, a, b, op, target
    def uses(s):
        return [x for x in (s.a, s.b) if isinstance(x, str)]
    def __str__(s):
        if s.kind == "bin": return f"{s.dst} = {s.a} {s.op} {s.b}"
        if s.kind == "copy": return f"{s.dst} = {s.a}"
        if s.kind == "load": return f"{s.dst} = {s.b}[{s.a}]"
        if s.kind == "goto": return f"goto ({s.target})"
        return f"if {s.a} {s.op} {s.b} goto ({s.target})"
def atom(w): return int(w) if re.fullmatch(r"-?\d+", w) else w
def parse(text):
    out = []
    for line in [l.strip() for l in text.strip().split("\n") if l.strip()]:
        line = re.sub(r"^\(\d+\)\s*", "", line)
        if m := re.fullmatch(r"goto \((\d+)\)", line): out.append(I("goto", target=int(m[1])))
        elif m := re.fullmatch(r"if (\S+) (\S+) (\S+) goto \((\d+)\)", line): out.append(I("if", a=atom(m[1]), op=m[2], b=atom(m[3]), target=int(m[4])))
        elif m := re.fullmatch(r"(\w+) = (\w+)\[(\w+)\]", line): out.append(I("load", m[1], atom(m[3]), None, None)); out[-1].b = m[2]
        elif m := re.fullmatch(r"(\w+) = (-?\w+) ([-+*/]) (-?\w+)", line): out.append(I("bin", m[1], atom(m[2]), atom(m[4]), m[3]))
        elif m := re.fullmatch(r"(\w+) = (-?\w+)", line): out.append(I("copy", m[1], atom(m[2])))
        else: raise ValueError("bad instruction: " + line)
    return out
def arith(op, a, b):
    if op == "/":
        if b == 0: raise ZeroDivisionError
        q = abs(a)//abs(b); return q if (a >= 0) == (b > 0) else -q
    return a+b if op == "+" else a-b if op == "-" else a*b
def uses_of(i): return [i.a] if i.kind == "load" and isinstance(i.a, str) else ([] if i.kind == "load" else i.uses())
def run(code, env, limit=100000):
    """arrays are Python lists addressed in bytes (element = 4 bytes). Returns final memory."""
    env = dict(env); pc = 1; count = 0
    val = lambda x: x if isinstance(x, int) else env.get(x, 0)
    while 1 <= pc <= len(code):
        i = code[pc-1]; pc += 1; count += 1
        if count > limit: raise RuntimeError("did not stop")
        if i.kind == "bin": env[i.dst] = arith(i.op, val(i.a), val(i.b))
        elif i.kind == "copy": env[i.dst] = val(i.a)
        elif i.kind == "load": env[i.dst] = env[i.b][val(i.a)//4]
        elif i.kind == "goto": pc = i.target
        elif REL[i.op](val(i.a), val(i.b)): pc = i.target
    env["#executed"] = count
    return env
def leaders(code):
    why = {}
    def mark(n, r):
        if 1 <= n <= len(code): why.setdefault(n, []).append(r)
    mark(1, "first instruction")
    for n, i in enumerate(code, 1):
        if i.kind in ("goto","if"):
            mark(i.target, f"target of the jump at ({n})"); mark(n+1, f"follows the jump at ({n})")
    return dict(sorted(why.items()))
def blocks(code):
    L = list(leaders(code)); return [(s, (L[k+1]-1 if k+1 < len(L) else len(code))) for k, s in enumerate(L)]
def flow(code):
    B = blocks(code); of = {s: k for k, (s, e) in enumerate(B)}
    succ = [[] for _ in B]
    for k, (s, e) in enumerate(B):
        last = code[e-1]
        if last.kind in ("goto","if") and last.target in of: succ[k].append(of[last.target])
        if last.kind != "goto" and k+1 < len(B) and k+1 not in succ[k]: succ[k].append(k+1)
    pred = [[j for j in range(len(B)) if k in succ[j]] for k in range(len(B))]
    return B, succ, pred
def is_temp(x): return bool(re.fullmatch(r"t\d+", str(x)))
def next_use(block, live_exit):
    """backward scan. returns for each instruction {name: (live, next use index)} valid AFTER it, and the state before it."""
    state = {n: (True, None) for n in live_exit}; after, before = [None]*len(block), [None]*len(block)
    for k in range(len(block)-1, -1, -1):
        i = block[k]; names = set(uses_of(i)) | ({i.dst} if i.dst else set())
        after[k] = {n: state.get(n, (False, None)) for n in names}
        if i.dst: state[i.dst] = (False, None)
        for n in uses_of(i): state[n] = (True, k)
        before[k] = dict(state)
    return after, before
```

**src/flow.py**

```
"""Bit-vector data-flow analysis: live variables and available expressions, sweeps and worklist."""
from tac import *
class Counter:
    def __init__(s): s.ops = s.visits = s.sweeps = 0
def variables(code): return sorted({x for i in code for x in uses_of(i) + ([i.dst] if i.dst else [])})
def expressions(code): return sorted({(i.op, str(i.a), str(i.b)) for i in code if i.kind == "bin"})
def use_def(code, B, V):
    bit = {v: 1 << k for k, v in enumerate(V)}; use, deff = [], []
    for s, e in B:
        u = d = 0
        for i in code[s-1:e]:
            for x in uses_of(i):
                if not d & bit[x]: u |= bit[x]
            if i.dst: d |= bit[i.dst]
        use.append(u); deff.append(d)
    return use, deff, bit
def gen_kill(code, B, E):
    bit = {e: 1 << k for k, e in enumerate(E)}
    touching = {}
    for e in E:
        for x in e[1:]: touching[x] = touching.get(x, 0) | bit[e]
    gen, kill = [], []
    for s, e in B:
        g = k = 0
        for i in code[s-1:e]:
            if i.kind == "bin": x = bit[i.op, str(i.a), str(i.b)]; g |= x; k &= ~x
            if i.dst: g &= ~touching.get(i.dst, 0); k |= touching.get(i.dst, 0)
        gen.append(g); kill.append(k)
    return gen, kill, bit
def solve(n, succ, pred, gen, kill, backward, union, full, boundary, worklist, trace=None, exits=()):
    """backward: live variables. forward with intersection: available expressions."""
    c = Counter()
    near, far = (succ, pred) if backward else (pred, succ)
    IN = [0]*n; OUT = [0 if union else full for _ in range(n)]     # IN = joined side, OUT = transferred side
    def visit(b):
        c.visits += 1
        if backward: at_boundary = not near[b]
        else: at_boundary = b == 0
        if at_boundary: join = boundary
        else:
            join = 0 if union else full
            if backward and b in exits: join |= boundary        # a way out besides the successor blocks
            for j in near[b]:
                join = (join | OUT[j]) if union else (join & OUT[j]); c.ops += 1
        IN[b] = join
        new = gen[b] | (join & ~kill[b]); c.ops += 3
        changed = new != OUT[b]; OUT[b] = new; return changed
    if worklist:
        pending = set(range(n))
        while pending:
            b = max(pending) if backward else min(pending); pending.remove(b)
            if visit(b): pending |= set(far[b])
    else:
        changed = True
        while changed:
            c.sweeps += 1; changed = False
            for b in range(n): changed |= visit(b)
            if trace is not None: trace.append([(IN[b], OUT[b]) for b in range(n)])
    return IN, OUT, c
def exit_blocks(code, B):
    """blocks from which control can leave the program: jump past the end, or fall off the end"""
    n = len(code)
    return {b for b, (s, e) in enumerate(B) if (code[e-1].target or 0) > n or (e == n and code[e-1].kind != "goto")}
def live(code, exit_live, worklist=False, trace=None):
    B, succ, pred = flow(code); V = sorted(set(variables(code)) | set(exit_live))
    use, deff, bit = use_def(code, B, V)
    boundary = sum(bit[x] for x in exit_live)
    out_, in_, c = solve(len(B), succ, pred, use, deff, True, True, 0, boundary, worklist, trace, exit_blocks(code, B))
    names = lambda m: {v for v in V if m & bit[v]}
    return [names(x) for x in in_], [names(x) for x in out_], c, (B, V, use, deff, names)
def available(code, worklist=False):
    B, succ, pred = flow(code); E = expressions(code)
    gen, kill, bit = gen_kill(code, B, E)
    IN, OUT, c = solve(len(B), succ, pred, gen, kill, False, False, (1 << len(E))-1, 0, worklist)
    names = lambda m: {e for e in E if m & bit[e]}
    return [names(x) for x in IN], [names(x) for x in OUT], c
def remove(code, keep):
    """delete instructions and renumber jump targets"""
    new, n = {}, 1
    for k in range(1, len(code)+2):
        new[k] = n
        if k <= len(code) and keep[k-1]: n += 1
    out = []
    for k, i in enumerate(code):
        if keep[k]:
            j = I(i.kind, i.dst, i.a, i.b, i.op, new[i.target] if i.target else None); out.append(j)
    return out
def dead_code(code, exit_live, effort=None):
    while True:
        _, out, c, (B, V, *_) = live(code, exit_live, worklist=True)
        if effort is not None: effort[0] += c.ops + len(code)
        keep = [True]*len(code)
        for b, (s, e) in enumerate(B):
            alive = set(out[b])
            for k in range(e, s-1, -1):
                i = code[k-1]
                if i.dst and i.dst not in alive and not (i.kind == "bin" and i.op == "/"): keep[k-1] = False; continue
                if i.dst: alive.discard(i.dst)
                alive |= set(uses_of(i))
        if all(keep): return code
        code = remove(code, keep)
def global_cse(code, effort=None):
    IN, _, c = available(code, worklist=True); B, _, _ = flow(code)
    if effort is not None: effort[0] += c.ops + 2*len(code)
    redundant = {}
    for b, (s, e) in enumerate(B):
        have = set(IN[b])
        for k in range(s, e+1):
            i = code[k-1]
            if i.kind == "bin":
                key = (i.op, str(i.a), str(i.b))
                if key in have: redundant[k] = key
                have.add(key)
            if i.dst: have = {x for x in have if i.dst not in x[1:]}
    if not redundant: return code
    name = {key: f"u{n}" for n, key in enumerate(sorted(set(redundant.values())), 1)}
    out, new = [], {}
    for k, i in enumerate(code, 1):
        new[k] = len(out)+1
        key = (i.op, str(i.a), str(i.b)) if i.kind == "bin" else None
        if k in redundant: out.append(I("copy", i.dst, name[key]))
        elif key in name:
            out.append(I("bin", name[key], i.a, i.b, i.op)); out.append(I("copy", i.dst, name[key]))
        else: out.append(I(i.kind, i.dst, i.a, i.b, i.op, i.target))
    new[len(code)+1] = len(out)+1
    for i in out:
        if i.target: i.target = new[i.target]
    return out
```

**src/dag.py**

```
"""DAG of a basic block: value numbering, identities, folding, dead-node removal."""
from tac import *
class Node:
    def __init__(s, op, kids=(), leaf=None): s.op, s.kids, s.leaf, s.names = op, list(kids), leaf, []
def build(block, effort=None):
    nodes, table, cur, log = [], {}, {}, []
    def leaf(x):
        if isinstance(x, int): key = ("const", x)
        else:
            if x in cur: return cur[x]
            key = ("var", x)
        if key not in table: table[key] = Node(key[0], leaf=x); nodes.append(table[key])
        return table[key]
    def const(n): return n.leaf if n.op == "const" else None
    for i in block:
        if effort is not None: effort[0] += 1
        if i.kind == "copy": n = leaf(i.a)
        else:
            op = "[]" if i.kind == "load" else i.op
            x = leaf(i.b) if i.kind == "load" else leaf(i.a)
            y = leaf(i.a) if i.kind == "load" else leaf(i.b)
            a, b = const(x), const(y)
            if op in OPS and a is not None and b is not None and not (op == "/" and b == 0): n = leaf(arith(op, a, b)); log.append(f"{i.dst}: constant folding -> {n.leaf}")
            elif (op in "+-" and b == 0) or (op in "*/" and b == 1): n = x; log.append(f"{i.dst}: algebraic identity ({i})")
            elif (op == "+" and a == 0) or (op == "*" and a == 1): n = y; log.append(f"{i.dst}: algebraic identity ({i})")
            else:
                if op == "*" and b == 2: log.append(f"{i.dst}: strength reduction possible ({i.a} * 2 = {i.a} + {i.a})")
                ids = (id(x), id(y))
                if op in ("+","*"): ids = tuple(sorted(ids))
                key = (op,) + ids
                if key in table: n = table[key]; log.append(f"{i.dst}: common sub-expression ({i})")
                else: n = table[key] = Node(op, [x, y]); nodes.append(n)
        old = cur.get(i.dst)
        if old and i.dst in old.names: old.names.remove(i.dst)
        cur[i.dst] = n; n.names.append(i.dst)
    return nodes, cur, log
def optimise(block, live_out, effort=None, fresh=None):
    nodes, cur, log = build(block, effort)
    needed, order = set(), []
    def visit(n):                        # operands first: a valid topological order
        if id(n) in needed: return
        needed.add(id(n))
        for k in n.kids: visit(k)
        order.append(n)
    for n in nodes:                      # creation order keeps the source order where possible
        if any(x in live_out for x in n.names) or n.op == "/": visit(n)
    order.sort(key=nodes.index)
    fresh = fresh or [0]
    used = {x for i in block for x in uses_of(i) + [i.dst] if x}
    place = {}
    def new_temp():
        while True:
            fresh[0] += 1; t = f"t{fresh[0]}"
            if t not in used: return t
    out, copies = [], []
    # a variable's entry value that is still needed must be saved before the variable is overwritten
    targets = {x for x in live_out if x in cur}
    for n in order:
        if n.op != "var" or n.leaf not in targets or cur[n.leaf] is n: continue
        new = cur[n.leaf]
        read_later = new.op not in ("var","const") and any(n in m.kids for m in order[order.index(new)+1:])
        if read_later or any(y in live_out for y in n.names):
            t = new_temp(); out.append(I("copy", t, n.leaf)); place[id(n)] = t
    for n in order:
        if n.op in ("var","const"): place.setdefault(id(n), n.leaf); continue
        names = [x for x in n.names if x in live_out]
        name = names[0] if names else (next((x for x in n.names if is_temp(x)), None) or new_temp())
        # the chosen name must not hold another value that is still to be read
        later = order[order.index(n)+1:]
        if any(m.op == "var" and m.leaf == name and place.get(id(m)) == name and (any(m in q.kids for q in later) or any(y in live_out for y in m.names)) for m in order): name = new_temp()
        a, b = (place[id(k)] for k in n.kids)
        out.append(I("load", name, b, a) if n.op == "[]" else I("bin", name, a, b, n.op)); place[id(n)] = name
    for n in order:
        for x in n.names:
            if x in live_out and place[id(n)] != x: out.append(I("copy", x, place[id(n)]))
    removed = len(block) - len(out)
    return out, log, nodes, removed
```

**src/codegen.py**

```
"""Simple code generator with register and address descriptors, plus target interpreter."""
from tac import *
from flow import live
class Gen:
    def __init__(s, k, policy="nextuse"):
        s.k, s.policy = k, policy
        s.code, s.labels, s.trace = [], {}, []
        s.loads = s.stores = s.spills = 0; s.used = set(); s.clock = 0; s.first_spill = None; s.max_live = 0
    def emit(s, op, a=None, b=None):
        s.code.append((op, a, b))
        if op == "LD" and isinstance(b, str) and not b.startswith(("#","R")): s.loads += 1
        if op == "ST": s.stores += 1
    # ---- descriptors ----
    def reset(s): s.reg = [set() for _ in range(s.k)]; s.fresh_in_reg = set(); s.stamp = [0]*s.k
    def where(s, x):
        return next((r for r in range(s.k) if x in s.reg[r]), None)
    def touch(s, r): s.clock += 1; s.stamp[r] = s.clock; s.used.add(r)
    def needs_store(s, r, state):
        return [x for x in s.reg[r] if x in s.fresh_in_reg and state.get(x, (False, None))[0]]
    def free(s, x):
        for r in s.reg: r.discard(x)
    def get_reg(s, state, pinned, at):
        for r in range(s.k):
            if r not in pinned and not any(state.get(x, (False, None))[0] for x in s.reg[r]):
                s.reg[r].clear(); return r
        cand = [r for r in range(s.k) if r not in pinned]
        if not cand: raise RuntimeError("not enough registers")
        if s.policy == "lru": victim = min(cand, key=lambda r: s.stamp[r])
        else:
            def rank(r):
                dist = min((state[x][1] if state.get(x, (False,None))[1] is not None else 10**6) for x in s.reg[r] if state.get(x,(False,None))[0])
                return (bool(s.needs_store(r, state)), -dist, r)   # in memory first, then farthest use, then lowest number
            victim = min(cand, key=rank)
        for x in s.needs_store(victim, state):
            s.emit("ST", x, f"R{victim}"); s.fresh_in_reg.discard(x); s.spills += 1
            if s.first_spill is None: s.first_spill = f"{at}  (spills {x})"
        s.reg[victim].clear(); return victim
    def operand(s, x):
        if isinstance(x, int): return f"#{x}"
        r = s.where(x); return f"R{r}" if r is not None else x
    def load(s, x, state, pinned, at):
        r = s.where(x) if isinstance(x, str) else None
        if r is None:
            r = s.get_reg(state, pinned, at); s.emit("LD", f"R{r}", s.operand(x))
            if isinstance(x, str): s.reg[r] = {x}
        s.touch(r); return r
    def define(s, x, r, new_register=True):
        s.free(x)
        if new_register: s.reg[r] = {x}
        else: s.reg[r].add(x)
        s.fresh_in_reg.add(x); s.touch(r)
    # ---- one block ----
    def block(s, code, live_out, first):
        s.reset(); after, before = next_use(code, live_out)
        def store_all():
            for x in sorted(live_out):
                if x in s.fresh_in_reg and s.where(x) is not None:
                    s.emit("ST", x, f"R{s.where(x)}"); s.fresh_in_reg.discard(x)
        for n, i in enumerate(code):
            state = dict(before[n]); at = f"({first+n}) {i}"
            def nxt(x):
                if x in state and state[x][0]: return
            if i.kind in ("goto","if"):
                store_all()
                if i.kind == "goto": s.emit("JMP", f"B{i.target}")
                else:
                    r = s.where(i.a) if isinstance(i.a, str) else None
                    if r is None:
                        r = s.get_reg(state, {s.where(i.b)} - {None} if isinstance(i.b, str) and s.k > 1 else set(), at); s.emit("LD", f"R{r}", s.operand(i.a))
                    s.used.add(r); other = s.operand(i.b); s.emit("SUB", f"R{r}", other); s.reg[r] = set()
                    for j in {"<":["JLT"], ">":["JGT"], "==":["JEQ"], ">=":["JGT","JEQ"], "<=":["JLT","JEQ"], "!=":["JLT","JGT"]}[i.op]:
                        s.emit(j, f"R{r}", f"B{i.target}")
            elif i.kind == "copy":
                if isinstance(i.a, str):
                    r = s.load(i.a, state, set(), at); s.define(i.dst, r, new_register=False)
                else:
                    s.free(i.dst); r = s.get_reg(state, set(), at); s.emit("LD", f"R{r}", f"#{i.a}"); s.define(i.dst, r)
            elif i.kind == "load":
                ri = s.load(i.a, state, set(), at)
                live_after = after[n]
                st = dict(state); 
                if not live_after.get(i.a, (False,None))[0]: st[i.a] = (False, None)
                r = s.get_reg(st, set(), at) if live_after.get(i.a,(False,None))[0] else ri
                s.emit("LD", f"R{r}", f"{i.b}(R{ri})"); s.loads += 1; s.define(i.dst, r)
            else:
                pinned = {s.where(i.b)} - {None} if isinstance(i.b, str) and s.k > 1 else set()
                ry = s.load(i.a, state, pinned, at)
                keep = [x for x in s.reg[ry] if x != i.dst and after[n].get(x, state.get(x, (False,None)))[0]]
                if keep:                                   # the register will be overwritten
                    lost = [x for x in keep if x in s.fresh_in_reg]
                    if lost:
                        spare = next((r for r in range(s.k) if r != ry and r not in pinned and not any(state.get(x,(False,None))[0] for x in s.reg[r])), None)
                        if spare is not None:
                            s.emit("LD", f"R{spare}", f"R{ry}"); s.reg[spare] = set(s.reg[ry]); s.touch(spare)
                        else:
                            for x in lost:
                                s.emit("ST", x, f"R{ry}"); s.fresh_in_reg.discard(x); s.spills += 1
                                if s.first_spill is None: s.first_spill = f"{at}  (spills {x})"
                s.emit(OPS[i.op], f"R{ry}", s.operand(i.b)); s.define(i.dst, ry)
            s.max_live = max(s.max_live, len({x for x,(l,u) in (before[n+1] if n+1 < len(code) else {v:(True,None) for v in live_out}).items() if l and x.startswith(("t","p"))}))
            s.trace.append((at, len(s.code), " ".join(f"R{r}={{{','.join(sorted(v))}}}" for r, v in enumerate(s.reg)),
                            "  ".join(f"{x}@" + "/".join([f"R{r}" for r in range(s.k) if x in s.reg[r]] + ([] if x in s.fresh_in_reg else ["mem"])) for x in sorted({y for v in s.reg for y in v} | s.fresh_in_reg) )))
        if not code or code[-1].kind not in ("goto","if"): store_all()
def generate(code, k, exit_live=None, policy="nextuse"):
    B = blocks(code); g = Gen(k, policy)
    if exit_live is None: exit_live = {x for i in code for x in ([i.dst] if i.dst else []) if not is_temp(x)}
    program_names = {x for i in code for x in uses_of(i) + ([i.dst] if i.dst else []) if not is_temp(x)}
    _, out, _, _ = live(code, exit_live) if code else (None, [], None, (None,)*5)
    for b, (s, e) in enumerate(B):
        g.labels[f"B{s}"] = len(g.code)
        keep = set(out[b]) if code else set()
        g.block(code[s-1:e], keep, s)
    g.labels[f"B{len(code)+1}"] = len(g.code)
    return g
def naive(code):
    g = Gen(1); g.reset(); starts = {s for s, e in blocks(code)}
    for n, i in enumerate(code, 1):
        if n in starts: g.labels[f"B{n}"] = len(g.code)
        op = lambda x: f"#{x}" if isinstance(x, int) else x
        if i.kind == "goto": g.emit("JMP", f"B{i.target}")
        elif i.kind == "if":
            g.emit("LD","R0",op(i.a)); g.emit("SUB","R0",op(i.b))
            for j in {"<":["JLT"], ">":["JGT"], "==":["JEQ"], ">=":["JGT","JEQ"], "<=":["JLT","JEQ"], "!=":["JLT","JGT"]}[i.op]: g.emit(j,"R0",f"B{i.target}")
        elif i.kind == "copy": g.emit("LD","R0",op(i.a)); g.emit("ST", i.dst, "R0")
        elif i.kind == "load": g.emit("LD","R0",op(i.a)); g.emit("LD","R0",f"{i.b}(R0)"); g.emit("ST", i.dst, "R0"); g.loads += 1
        else: g.emit("LD","R0",op(i.a)); g.emit(OPS[i.op],"R0",op(i.b)); g.emit("ST", i.dst, "R0")
    g.labels[f"B{len(code)+1}"] = len(g.code); g.used = {0}; return g
def cost(ins):
    op, a, b = ins
    if op == "ST": return 2
    if op.startswith("J"): return 1
    return 1 + (0 if b.startswith(("R","#")) else 1)
def total_cost(g): return sum(map(cost, g.code))
def peephole(g):
    """(a) store then load of the same place  (b) jump to the next instruction  (c) ADD #0 / MUL #1"""
    while True:
        targets = set(g.labels.values()); drop = None
        for k, (op, a, b) in enumerate(g.code):
            if op in ("ADD","SUB") and b == "#0" or op in ("MUL","DIV") and b == "#1":
                if not (k+1 < len(g.code) and g.code[k+1][0].startswith("J") and g.code[k+1][0] != "JMP"): drop = k; break
            if op == "JMP" and g.labels[a] == k+1: drop = k; break
            if op == "ST" and k+1 < len(g.code) and k+1 not in targets and g.code[k+1][0] == "LD" and g.code[k+1][2] == a:
                if g.code[k+1][1] == b: drop = k+1; break
                g.code[k+1] = ("LD", g.code[k+1][1], b)
        if drop is None: return g
        del g.code[drop]; g.labels = {n: (p-1 if p > drop else p) for n, p in g.labels.items()}
def listing(g):
    at = {}
    for n, p in g.labels.items(): at.setdefault(p, []).append(n)
    out = []
    for k, (op, a, b) in enumerate(g.code):
        for n in at.get(k, []): out.append(n + ":")
        out.append(f"    {op:<4}{a}" + (f", {b}" if b is not None else ""))
    return "\n".join(out)
def execute(g, env, limit=200000):
    mem = dict(env); R = {}; pc = 0; count = spent = 0
    def val(x):
        if x.startswith("#"): return int(x[1:])
        if x.startswith("R") and x[1:].isdigit(): return R.get(x, 0)
        if "(" in x:
            arr, r = x[:-1].split("("); return mem[arr][R[r]//4]
        return mem.get(x, 0)
    while pc < len(g.code):
        op, a, b = g.code[pc]; spent += cost(g.code[pc]); pc += 1; count += 1
        if count > limit: raise RuntimeError("did not stop")
        if op == "LD": R[a] = val(b)
        elif op == "ST": mem[a] = val(b)
        elif op == "JMP": pc = g.labels[a]
        elif op in ("JLT","JGT","JEQ"):
            v = R[a]
            if (op == "JLT" and v < 0) or (op == "JGT" and v > 0) or (op == "JEQ" and v == 0): pc = g.labels[b]
        else: R[a] = arith({v:k for k,v in OPS.items()}[op], R.get(a,0), val(b))
    mem["#executed"] = count; mem["#cost"] = spent
    return mem
```

**src/passes.py**

```
"""Whole-program passes and the optimisation levels."""
from tac import *
from flow import *
from dag import optimise
from codegen import *
def block_opt(code, exit_live, effort):
    _, out, c, (B, *_) = live(code, exit_live, worklist=True); effort[0] += c.ops
    new, start, fresh = [], {}, [100]
    for b, (s, e) in enumerate(B):
        body = code[s-1:e]; jump = body.pop() if body and body[-1].kind in ("goto","if") else None
        start[s] = len(new)+1
        keep = set(out[b]) | set(jump.uses() if jump else [])
        new += optimise(body, keep, effort, fresh)[0] if body else []
        if jump: new.append(I(jump.kind, None, jump.a, jump.b, jump.op, jump.target))
    start[len(code)+1] = len(new)+1
    for i in new:
        if i.target: i.target = start[i.target]
    return new
def rotate(code, effort):
    """speed only: replace 'goto (header test)' with a copy of the inverted test, saving one jump per iteration"""
    inverse = {"<":">=", ">=":"<", ">":"<=", "<=":">", "==":"!=", "!=":"=="}
    out, new = [], {}
    for k, i in enumerate(code, 1):
        new[k] = len(out)+1; effort[0] += 1
        h = code[i.target-1] if i.kind == "goto" and i.target and i.target < k else None
        if h is not None and h.kind == "if":
            out.append(I("if", None, h.a, h.b, inverse[h.op], ("old", i.target+1)))
            out.append(I("goto", target=("old", h.target)))
        else: out.append(I(i.kind, i.dst, i.a, i.b, i.op, ("old", i.target) if i.target else None))
    new[len(code)+1] = len(out)+1
    for i in out:
        if i.target: i.target = new[i.target[1]]
    return out
def compile_level(code, exit_live, level, k=4, order=None):
    effort = [0]
    order = order or {"none": [], "size": ["dead","dag","dead"], "speed": ["dead","dag","dead","rotate"]}[level]
    tac = code
    for p in order:
        if p == "dead": tac = dead_code(tac, exit_live, effort)
        elif p == "dag": tac = block_opt(tac, exit_live, effort)
        elif p == "cse": tac = global_cse(tac, effort)
        elif p == "rotate": tac = rotate(tac, effort)
    if level == "none": g = naive(tac)
    else:
        g = generate(tac, k, exit_live, "nextuse"); n = len(g.code); peephole(g); effort[0] += n
    effort[0] += len(tac)
    return tac, g, effort[0]
def metrics(g): return len(g.code), total_cost(g), 2*total_cost(g)
```

**src/programs.py**

```
from tac import parse
SEARCH = """i = 0
found = -1
if i >= n goto (11)
t1 = 4 * i
t2 = a[t1]
if t2 == key goto (9)
i = i + 1
goto (3)
found = i
goto (12)
miss = miss + 1
pos = found + 1"""
BLOCK = "t1 = a + b\nt2 = c * d\nt3 = e - f\nt4 = t2 + t3\nr = t4 * t1"
REORDER = "t2 = c * d\nt3 = e - f\nt4 = t2 + t3\nt1 = a + b\nr = t4 * t1"
INPUT = dict(a=[5,9,7,3,8], n=5, miss=0)
NUM = dict(a=7, b=3, c=4, d=5, e=20, f=6)
```

**src/fuzz.py**

```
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
```

