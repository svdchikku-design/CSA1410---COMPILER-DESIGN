---
title: "Assignment 4 (CO4): Intermediate Code Generation for VitalScript"
subtitle: "Compiler Design, Unit IV · SIMATS Engineering"
---


|Field|Entry|
|---|---|
|Student name|Saai Vardhan D|
|Register number|192525205|
|Nature|Individual|
|Total marks|100|
|Implementation|Python 3, hand-written recursive-descent parser with semantic actions|

Folders: `src/` holds the compiler modules and MedVM; `Task01`–`Task08` hold each task's script and output. Outputs below are copied from those runs.

# Task 1. Requirement modelling and IR design (10)

## 1.1 Problem model

|Item|Model|
|---|---|
|Input|VitalScript source; declarations build the symbol information|
|Output|quadruples (index, op, arg1, arg2, result)|
|Translator state|nextquad, temporary counter, offset, symbol / record / procedure tables, stack of break lists, v1/v2 switch|
|Run-time limits|200 executed instructions; HALT on zero divisor; read() consumes a sample; HR −1 = lead-off; SBP 0 = cuff off|


|Constraint|Phase that must respect it|Why not leave it to the monitor|
|---|---|---|
|Division by zero halts|Boolean translation (jumping code)|the monitor has no guard; only the emitted order protects it|
|Division result type|type checking (widening)|MedVM executes whatever types it gets|
|read() side effect|Boolean translation, argument order, optimiser|an extra or missing read shifts the sample stream|
|200-instruction budget|statement and case translation|there is no optimiser on the monitor|
|Lead-off, cuff-off codes|rule logic; translator preserves the guards|they are clinical meaning, which a compiler must not invent|
|Unexpected alarm level|case translation (default)|a missing branch is silent at run time|

## 1.2 One computation four ways

**Syntax tree**

![](Task01/outputs/tree.png){width=5.8in}

**DAG** (the shared node `sbp - dbp` is shaded)

![](Task01/outputs/dag.png){width=4in}

```
SOURCE: risk = (sbp - dbp) * (sbp - dbp) + hr[(head + 7) % 8] / (sbp - dbp);

POSTFIX: sbp dbp - sbp dbp - * inttofloat hr head 7 + 8 % [] inttofloat sbp dbp - inttofloat / + risk =

QUADRUPLES (from the syntax tree)
  #   op          arg1   arg2   result
  0   -           sbp    dbp    t1
  1   -           sbp    dbp    t2
  2   *           t1     t2     t3
  3   +           head   7      t4
  4   %           t4     8      t5
  5   *           t5     4      t6
  6   =[]         hr     t6     t7
  7   -           sbp    dbp    t8
  8   inttofloat  t7            t9
  9   inttofloat  t8            t10
  10  /           t9     t10    t11
  11  inttofloat  t3            t12
  12  +           t12    t11    t13
  13  =           t13           risk

TRIPLES
  (0)  -           sbp  dbp
  (1)  -           sbp  dbp
  (2)  *           (0)  (1)
  (3)  +           head  7
  (4)  %           (3)  8
  (5)  *           (4)  4
  (6)  =[]         hr  (5)
  (7)  -           sbp  dbp
  (8)  inttofloat  (6)  
  (9)  inttofloat  (7)  
  (10)  /           (8)  (9)
  (11)  inttofloat  (2)  
  (12)  +           (11)  (10)
  (13)  =           risk  (12)

INDIRECT TRIPLES: statement list -> triple
  [35]->(0)  [36]->(1)  [37]->(2)  [38]->(3)  [39]->(4)  [40]->(5)  [41]->(6)  [42]->(7)  [43]->(8)  [44]->(9)  [45]->(10)  [46]->(11)  [47]->(12)  [48]->(13)

QUADRUPLES FROM THE DAG (shared nodes computed once)
  #   op          arg1   arg2   result
  0   -           sbp    dbp    t1
  1   *           t1     t1     t3
  2   +           head   7      t4
  3   %           t4     8      t5
  4   *           t5     4      t6
  5   =[]         hr     t6     t7
  6   inttofloat  t7            t9
  7   inttofloat  t1            t10
  8   /           t9     t10    t11
  9   inttofloat  t3            t12
  10  +           t12    t11    t13
  11  =           t13           risk

TEMPORARIES: syntax-tree quadruples 13, DAG quadruples 11, triples 0 (results are referred to by position)

MOVE EXPERIMENT: move instruction 1 to the front
  quadruples       : 1 instruction moved, 0 operands rewritten (results are names)
  triples          : 2 operand references must be renumbered
  indirect triples : statement list reordered, 0 operands rewritten

MEMORY with 4-byte fields: quadruples 224 B; triples 168 B; indirect triples 224 B (12 B triple + 4 B pointer)
```

## 1.3 Choice of IR

**Decision: MedVM should accept quadruples.** Moving one instruction rewrote 0 operands in quadruples and indirect triples but 2 in triples. Triples are smallest (168 B against 224 B), but their position-based references break under code motion. Indirect triples cost the same 224 B as quadruples here and add an indirection on the monitor. Quadruples name their temporaries, so a loop-invariant instruction can be moved directly; jump targets must still be renumbered.

# Task 2. Declarations, symbol table and storage (12)

## 2.1 Scheme

```
TRANSLATION SCHEME Declarations
GRAMMAR:
  P -> D*          D -> M0 T Ids ;  |  record id { F* } ;  |  proc T? id ( Params ) ;
  T -> int | float | char | boolean | id | T *
  Ids -> Ids , id Dims  |  id Dims          Dims -> [ num ] Dims | ε
ATTRIBUTES:
  T.type, T.width (synthesized); Ids.t, Ids.w (inherited, from marker M0)
  Dims.type, Dims.width (synthesized)
GLOBAL STATE:
  offset <- 0; table <- empty hash table; records <- {}; procs <- {}
BEGIN
  T -> int     { T.type <- integer; T.width <- 4 }
  T -> float   { T.type <- float;   T.width <- 8 }
  T -> char | boolean { T.width <- 1 }
  T -> T1 *    { T.type <- pointer(T1.type); T.width <- 4 }
  T -> id      { IF records[id.name] = NIL THEN ERROR 'unknown type name' END IF
                 T.type <- records[id.name]; T.width <- records[id.name].width }
  M0 -> ε      { t <- T.type; w <- T.width }          // passed to Ids
  Dims -> ε    { Dims.type <- t; Dims.width <- w }
  Dims -> [ num ] Dims1
               { IF num.value <= 0 THEN ERROR 'array size must be positive' END IF
                 Dims.type <- array(num.value, Dims1.type); Dims.width <- num.value * Dims1.width }
  Ids -> id Dims (and Ids , id Dims)
               { IF lookup(id.name) != NIL THEN ERROR 'duplicate declaration' END IF
                 IF aligned AND element(Dims.type) = float AND offset MOD 8 != 0 THEN
                     offset <- offset + 8 - offset MOD 8 END IF
                 enter(id.name, Dims.type, offset); offset <- offset + Dims.width }
  D -> record id { { save table, offset; table <- empty; offset <- 0 }
        F* }     { IF table is empty THEN ERROR 'record has no fields' END IF
                   IF records[id.name] != NIL THEN ERROR 'duplicate record type' END IF
                   records[id.name] <- record(table) with width offset; restore table, offset }
  D -> proc T id ( Params ) ;
               { IF id.name already declared THEN ERROR 'duplicate declaration' END IF
                 procs[id.name] <- (parameter types of Params, T.type or void) }
END
```

## 2.2 Trace and symbol tables

The total is 6120 bytes, matching the check value.

```
ATTRIBUTE / OFFSET TRACE (execution order)
  T -> int: t = integer, w = 4
  enter(id, integer, 0) in record Patient; offset 0 -> 4
  T -> int: t = integer, w = 4
  enter(age, integer, 4) in record Patient; offset 4 -> 8
  T -> float: t = float, w = 8
  enter(weight, float, 8) in record Patient; offset 8 -> 16
  T -> int: t = integer, w = 4
  enter(bed, integer, 16) in record Patient; offset 16 -> 20
  record Patient: width 20
  T -> Patient: t = Patient, w = 20
  enter(p, Patient, 0) in global; offset 0 -> 20
  T -> int: t = integer, w = 4
  enter(hr, array(8, integer), 20) in global; offset 20 -> 52
  T -> int: t = integer, w = 4
  enter(head, integer, 52) in global; offset 52 -> 56
  T -> int: t = integer, w = 4
  enter(sbp, integer, 56) in global; offset 56 -> 60
  enter(dbp, integer, 60) in global; offset 60 -> 64
  T -> float: t = float, w = 8
  enter(temp, float, 64) in global; offset 64 -> 72
  enter(spo2, float, 72) in global; offset 72 -> 80
  T -> float: t = float, w = 8
  enter(avgHr, float, 80) in global; offset 80 -> 88
  enter(shock, float, 88) in global; offset 88 -> 96
  enter(map, float, 96) in global; offset 96 -> 104
  T -> int: t = integer, w = 4
  enter(i, integer, 104) in global; offset 104 -> 108
  enter(sum, integer, 108) in global; offset 108 -> 112
  enter(valid, integer, 112) in global; offset 112 -> 116
  enter(level, integer, 116) in global; offset 116 -> 120
  T -> float: t = float, w = 8
  enter(ecg, array(3, array(250, float)), 120) in global; offset 120 -> 6120
  T -> float: t = float, w = 8
  T -> int: t = integer, w = 4
  T -> int: t = integer, w = 4
  enter procedure average(array(8, integer), integer) -> float
  T -> int: t = integer, w = 4
  T -> int: t = integer, w = 4
  enter procedure oncall(integer) -> integer
  T -> int: t = integer, w = 4
  T -> int: t = integer, w = 4
  enter procedure notify(integer, integer) -> void
  T -> int: t = integer, w = 4
  T -> int: t = integer, w = 4
  enter procedure page(integer, integer) -> void
  T -> float: t = float, w = 8
  T -> int: t = integer, w = 4
  enter procedure read(integer) -> float

SYMBOL TABLES
  name    type expression                                               width  offset  scope
  p       Patient                                                       20     0       global
  hr      array(8, integer)                                             32     20      global
  head    integer                                                       4      52      global
  sbp     integer                                                       4      56      global
  dbp     integer                                                       4      60      global
  temp    float                                                         8      64      global
  spo2    float                                                         8      72      global
  avgHr   float                                                         8      80      global
  shock   float                                                         8      88      global
  map     float                                                         8      96      global
  i       integer                                                       4      104     global
  sum     integer                                                       4      108     global
  valid   integer                                                       4      112     global
  level   integer                                                       4      116     global
  ecg     array(3, array(250, float))                                   6000   120     global
  record Patient: record(id: integer, age: integer, weight: float, bed: integer)  width 20
  id      integer                                                       4      0       record Patient
  age     integer                                                       4      4       record Patient
  weight  float                                                         8      8       record Patient
  bed     integer                                                       4      16      record Patient
  procedure average -> float
    a       array(8, integer)                                           4      0       average
    k       integer                                                     4      4       average
  procedure oncall -> integer
    bed     integer                                                     4      0       oncall
  procedure notify -> void
    station integer                                                     4      0       notify
    lvl     integer                                                     4      4       notify
  procedure page -> void
    doctor  integer                                                     4      0       page
    lvl     integer                                                     4      4       page
  procedure read -> float
    sensor  integer                                                     4      0       read

TOTAL global data area = 6120 bytes
```

## 2.3 Alignment

**Prediction (worked from the offsets before running):** under the stated rule no name moves, 0 padding bytes, total 6120, because `temp` falls at 64, `ecg` at 120 and `weight` at record offset 8, all multiples of 8.

**Result and explanation:** my first implementation also rounded the record size from 20 to 24, as C does, and reported 6128. The assignment only requires floats to start on multiples of 8, so the literal rule confirms the prediction. Both are shown; the control case proves that padding is inserted when needed.

```
ALIGNMENT (literal rule: float fields and variables on multiples of 8): total 6120, changed names 0, first none, padding added 0

ALIGNMENT (C-style: record size also rounded up to 8): total 6128, changed names 14, first hr, padding added 8
    hr        20 -> 24
    head      52 -> 56
    sbp       56 -> 60
    dbp       60 -> 64
    temp      64 -> 72
    spo2      72 -> 80
    avgHr     80 -> 88
    shock     88 -> 96
    map       96 -> 104
    i        104 -> 112
    sum      108 -> 116
    valid    112 -> 120
    level    116 -> 124
    ecg      120 -> 128

CONTROL CASE  int a; float x; int b; float y;  with alignment: offsets {'a': 0, 'x': 8, 'b': 16, 'y': 24} padding 8
```

## 2.4 Boundary tests

My own case is a record field with the same name as a global, because a processor using one shared table would wrongly reject it. `int hr[0]` and others are also covered. Limitation: field access is supported one level deep only, so nested record access (`a.b.c`) is not.

```
BOUNDARY TESTS
  TC-E1                       line 22: undeclared identifier 'sums'
  TC-E5                       line 31: record has no field 'height'
  zero-length array           line 1: array size must be positive
  duplicate name              line 2: duplicate declaration of 'a'
  unknown type                line 1: unknown type name 'long'
  empty record                line 1: record 'R' has no fields
  field named like a global   accepted: 0: r[0] = 1; 1: age = 2
```

# Task 3. Assignments and type conversion (14)

## 3.1 Scheme

```
TRANSLATION SCHEME Assignment
GRAMMAR:
  S -> L = E ;        L -> id | id . id | id [ E ] | id [ E ] [ E ]
  E -> E + E | E - E | E * E | E / E | E % E | - E | ( E ) | L | num | id ( Elist )
ATTRIBUTES: E.place, E.type (synthesized); L.base, L.offset, L.type (synthesized)
GLOBAL STATE: version IN {v1, v2}; nextquad; tempCount; symbol table
BEGIN
  L -> id         { p <- lookup(id.name); IF p = NIL THEN ERROR 'undeclared identifier' END IF
                    L.base <- p; L.offset <- NIL; L.type <- p.type }
  L -> id1 . id2  { f <- field(id1.type, id2.name); IF f = NIL THEN ERROR 'record has no field' END IF
                    L.base <- id1; L.offset <- f.offset; L.type <- f.type }
  L -> id [ E1 ]  { IF E1.type != integer THEN ERROR 'subscript must be int' END IF
                    t <- newtemp(); emit(t = E1.place * elemwidth); L.base <- id; L.offset <- t }
  L -> id [ E1 ] [ E2 ]
                  { a <- newtemp(); emit(a = E1.place * n2)
                    b <- newtemp(); emit(b = a + E2.place)
                    t <- newtemp(); emit(t = b * elemwidth); L.base <- id; L.offset <- t }
  E -> L          { IF L.offset = NIL THEN E.place <- L.base
                    ELSE E.place <- newtemp(); emit(E.place = L.base[L.offset]) END IF; E.type <- L.type }
  E -> E1 op E2   { IF op = '%' THEN
                        IF E1.type != integer OR E2.type != integer THEN ERROR '% needs int' END IF
                        r <- integer
                    ELSE IF op = '/' AND version = v2 THEN r <- float          // <- CR-17
                    ELSE IF E1.type = float OR E2.type = float THEN r <- float
                    ELSE r <- integer END IF
                    IF r = float AND E1.type = integer THEN E1.place <- widen(E1.place, integer, float) END IF
                    IF r = float AND E2.type = integer THEN E2.place <- widen(E2.place, integer, float) END IF
                    E.place <- newtemp(); E.type <- r; emit(E.place = E1.place op E2.place) }
  E -> - E1       { E.place <- newtemp(); E.type <- E1.type; emit(E.place = uminus E1.place) }
  E -> ( E1 )     { E.place <- E1.place; E.type <- E1.type }
  E -> num        { E.place <- num.value; E.type <- num.type }
  S -> L = E ;    { IF L.type = integer AND E.type = float THEN ERROR 'float assigned to int' END IF
                    IF L.type = float AND E.type = integer THEN E.place <- widen(E.place, integer, float) END IF
                    IF L.offset = NIL THEN emit(L.base = E.place) ELSE emit(L.base[L.offset] = E.place) END IF }
END
```

## 3.2 Generated code (v1 and v2) and 3.3 defect

```
===== CODE UNDER v1

line 19: level = 0; sum = 0; valid = 0; i = 0;
  quadruples
   0: level = 0
   1: sum = 0
   2: valid = 0
   3: i = 0
  triples: (0) = level 0;  (1) = sum 0;  (2) = valid 0;  (3) = i 0;
  indirect list: [0]->(0) [1]->(1) [2]->(2) [3]->(3)   temporaries in order: none

line 22: sum = sum + hr[(head + i) % 8];
  quadruples
   0: t1 = head + i
   1: t2 = t1 % 8
   2: t3 = t2 * 4
   3: t4 = hr[t3]
   4: t5 = sum + t4
   5: sum = t5
  triples: (0) + head i;  (1) % (0) 8;  (2) * (1) 4;  (3) =[] hr (2);  (4) + sum (3);  (5) = sum (4);
  indirect list: [0]->(0) [1]->(1) [2]->(2) [3]->(3) [4]->(4) [5]->(5)   temporaries in order: t1, t2, t3, t4, t5

line 26 then-part: avgHr = sum / valid;
  quadruples
   0: t1 = sum / valid
   1: t2 = inttofloat t1
   2: avgHr = t2
  triples: (0) / sum valid;  (1) inttofloat (0) ;  (2) = avgHr (1);
  indirect list: [0]->(0) [1]->(1) [2]->(2)   temporaries in order: t1, t2

line 27: map = dbp + (sbp - dbp) / 3;
  quadruples
   0: t1 = sbp - dbp
   1: t2 = t1 / 3
   2: t3 = dbp + t2
   3: t4 = inttofloat t3
   4: map = t4
  triples: (0) - sbp dbp;  (1) / (0) 3;  (2) + dbp (1);  (3) inttofloat (2) ;  (4) = map (3);
  indirect list: [0]->(0) [1]->(1) [2]->(2) [3]->(3) [4]->(4)   temporaries in order: t1, t2, t3, t4

line 28 arithmetic: shock = hr[(head + 7) % 8] / sbp;
  quadruples
   0: t1 = head + 7
   1: t2 = t1 % 8
   2: t3 = t2 * 4
   3: t4 = hr[t3]
   4: t5 = t4 / sbp
   5: t6 = inttofloat t5
   6: shock = t6
  triples: (0) + head 7;  (1) % (0) 8;  (2) * (1) 4;  (3) =[] hr (2);  (4) / (3) sbp;  (5) inttofloat (4) ;  (6) = shock (5);
  indirect list: [0]->(0) [1]->(1) [2]->(2) [3]->(3) [4]->(4) [5]->(5) [6]->(6)   temporaries in order: t1, t2, t3, t4, t5, t6

===== CODE UNDER v2

line 19: level = 0; sum = 0; valid = 0; i = 0;
  quadruples
   0: level = 0
   1: sum = 0
   2: valid = 0
   3: i = 0
  triples: (0) = level 0;  (1) = sum 0;  (2) = valid 0;  (3) = i 0;
  indirect list: [0]->(0) [1]->(1) [2]->(2) [3]->(3)   temporaries in order: none

line 22: sum = sum + hr[(head + i) % 8];
  quadruples
   0: t1 = head + i
   1: t2 = t1 % 8
   2: t3 = t2 * 4
   3: t4 = hr[t3]
   4: t5 = sum + t4
   5: sum = t5
  triples: (0) + head i;  (1) % (0) 8;  (2) * (1) 4;  (3) =[] hr (2);  (4) + sum (3);  (5) = sum (4);
  indirect list: [0]->(0) [1]->(1) [2]->(2) [3]->(3) [4]->(4) [5]->(5)   temporaries in order: t1, t2, t3, t4, t5

line 26 then-part: avgHr = sum / valid;
  quadruples
   0: t1 = inttofloat sum
   1: t2 = inttofloat valid
   2: t3 = t1 / t2
   3: avgHr = t3
  triples: (0) inttofloat sum ;  (1) inttofloat valid ;  (2) / (0) (1);  (3) = avgHr (2);
  indirect list: [0]->(0) [1]->(1) [2]->(2) [3]->(3)   temporaries in order: t1, t2, t3

line 27: map = dbp + (sbp - dbp) / 3;
  quadruples
   0: t1 = sbp - dbp
   1: t2 = inttofloat t1
   2: t3 = inttofloat 3
   3: t4 = t2 / t3
   4: t5 = inttofloat dbp
   5: t6 = t5 + t4
   6: map = t6
  triples: (0) - sbp dbp;  (1) inttofloat (0) ;  (2) inttofloat 3 ;  (3) / (1) (2);  (4) inttofloat dbp ;  (5) + (4) (3);  (6) = map (5);
  indirect list: [0]->(0) [1]->(1) [2]->(2) [3]->(3) [4]->(4) [5]->(5) [6]->(6)   temporaries in order: t1, t2, t3, t4, t5, t6

line 28 arithmetic: shock = hr[(head + 7) % 8] / sbp;
  quadruples
   0: t1 = head + 7
   1: t2 = t1 % 8
   2: t3 = t2 * 4
   3: t4 = hr[t3]
   4: t5 = inttofloat t4
   5: t6 = inttofloat sbp
   6: t7 = t5 / t6
   7: shock = t7
  triples: (0) + head 7;  (1) % (0) 8;  (2) * (1) 4;  (3) =[] hr (2);  (4) inttofloat (3) ;  (5) inttofloat sbp ;  (6) / (4) (5);  (7) = shock (6);
  indirect list: [0]->(0) [1]->(1) [2]->(2) [3]->(3) [4]->(4) [5]->(5) [6]->(6) [7]->(7)   temporaries in order: t1, t2, t3, t4, t5, t6, t7

===== v1 versus v2 ON THE FULL RULE
  TC-02 v1: avgHr=95.0 map=80.000 level=0 actions=none
  TC-02 v2: avgHr=95.0 map=80.000 level=2 actions=['notify(1,2)', 'page(107,2)']
  TC-05 v1: avgHr=130.0 map=110.000 level=0 actions=none
  TC-05 v2: avgHr=130.75 map=110.000 level=3 actions=['page(107,3)']

line 28 under v1 (TC-02: hr=95, sbp=100)
   0: if sbp != 0 goto 2
   1: goto 11
   2: t1 = head + 7
   3: t2 = t1 % 8
   4: t3 = t2 * 4
   5: t4 = hr[t3]
   6: t5 = t4 / sbp
   7: t6 = inttofloat t5
   8: if t6 > 0.9 goto 10
   9: goto 11
  10: level = 2
  temporaries: {'t1': 7, 't2': 7, 't3': 28, 't4': 95, 't5': 0, 't6': 0.0}

line 28 under v2 (TC-02: hr=95, sbp=100)
   0: if sbp != 0 goto 2
   1: goto 12
   2: t1 = head + 7
   3: t2 = t1 % 8
   4: t3 = t2 * 4
   5: t4 = hr[t3]
   6: t5 = inttofloat t4
   7: t6 = inttofloat sbp
   8: t7 = t5 / t6
   9: if t7 > 0.9 goto 11
  10: goto 12
  11: level = 2
  temporaries: {'t1': 7, 't2': 7, 't3': 28, 't4': 95, 't5': 95.0, 't6': 100.0, 't7': 0.95}

MAP PROOF CHECK: exhaustive over dbp,sbp in 0..250
  65 inputs give a different (map < 65) decision; all have sbp < dbp: True; examples (sbp,dbp): [(0, 97), (1, 96), (2, 96)]  (0,97): True
```

**Levels.** TC-02 and TC-05 give level 0 under v1 and levels 2 and 3 under v2, so both patients are missed by v1.

**First wrong instruction.** TC-02: in line 28, the integer division `t = hr / sbp` computes 95/100 = 0 instead of 0.95. TC-05: the first departure is earlier, in line 26, `t1 = sum / valid`, giving 130 instead of 130.75; `avgHr > 130.0` then fails.

**The change** is the single condition `op = '/' AND version = v2` in the scheme.

**Proof for line 27.** Let d = sbp − dbp and n = 65 − dbp (an integer). v1 tests trunc(d/3) < n and v2 tests d/3 < n. For d ≥ 0, trunc = floor, and floor(x) < n exactly when x < n, so the decisions agree. For d < 0, truncation rounds up, so they differ when n−1 < d/3 < n. Counterexample: sbp = 0, dbp = 97 gives v2 map = 64.67 (< 65, true) but v1 map = 97 − 32 = 65 (false). So v1 **can** differ, but only when sbp < dbp, which is physiologically a sensor fault such as a disconnected cuff.

## 3.4 Address computation

Element address = base + index × width; for `ecg[i1][i2]` it is base + (i1 × 250 + i2) × 8. The ring index is reduced by % 8 **before** multiplying by 4: otherwise 3 + 6 = 9 would address byte 36, outside the 32-byte array, and taking % 8 after scaling could only ever give byte 0 or 4, so it cannot select all eight elements.

```
===== ADDRESS TRACES

hr[(head+i)%8] head=3 i=6
   0: t1 = head + i
   1: t2 = t1 % 8
   2: t3 = t2 * 4
   3: t4 = hr[t3]
   4: sum = t4
  values: {'t1': 9, 't2': 1, 't3': 4, 't4': 0}
  base(hr) = 20, byte offset = 4, element address = 24

shock = ecg[2][i]*0.5, i=10
   0: t1 = 2 * 250
   1: t2 = t1 + i
   2: t3 = t2 * 8
   3: t4 = ecg[t3]
   4: t5 = t4 * 0.5
   5: shock = t5
  values: {'t1': 500, 't2': 510, 't3': 4080, 't4': 0, 't5': 0.0}
  base(ecg) = 120, byte offset = 4080, element address = 4200
```

# Task 4. Boolean expressions and short-circuit safety (14)

## 4.1 Scheme

```
TRANSLATION SCHEME BooleanBackpatching
GRAMMAR: B -> B1 or M B2 | B1 and M B2 | not B1 | ( B1 ) | E1 relop E2 | true | false      M -> ε
ATTRIBUTES: B.truelist, B.falselist (synthesized); M.quad (synthesized)
GLOBAL STATE: nextquad
BEGIN
  M -> ε              { M.quad <- nextquad }
  B -> B1 or M B2     { backpatch(B1.falselist, M.quad)
                        B.truelist <- merge(B1.truelist, B2.truelist); B.falselist <- B2.falselist }
  B -> B1 and M B2    { backpatch(B1.truelist, M.quad)
                        B.truelist <- B2.truelist; B.falselist <- merge(B1.falselist, B2.falselist) }
  B -> not B1         { B.truelist <- B1.falselist; B.falselist <- B1.truelist }
  B -> ( B1 )         { B.truelist <- B1.truelist; B.falselist <- B1.falselist }
  B -> E1 relop E2    { IF E1.type = integer AND E2.type = float THEN E1.place <- widen(E1.place, integer, float) END IF
                        IF E1.type = float AND E2.type = integer THEN E2.place <- widen(E2.place, integer, float) END IF
                        B.truelist <- makelist(nextquad); B.falselist <- makelist(nextquad + 1)
                        emit(if E1.place relop E2.place goto _); emit(goto _) }
  B -> true           { B.truelist <- makelist(nextquad); B.falselist <- empty; emit(goto _) }
  B -> false          { B.falselist <- makelist(nextquad); B.truelist <- empty; emit(goto _) }
END
```

## 4.2 Lines 28, 30, 31 from quad 100

```
========== LINE 28: if (sbp != 0 and hr[(head + 7) % 8] / sbp > 0.9) level = 2; // shock index
B -> E1 != E2                  truelist=[100] falselist=[101]
B -> E1 > E2                   truelist=[109] falselist=[110]
B -> B1 and M B2  (M.quad=102) truelist=[109] falselist=[101, 110]

backpatch([100], 102)   [and: B1 true]
 before:
 100: if sbp != 0 goto _
 101: goto _
 102: t1 = head + 7
 103: t2 = t1 % 8
 104: t3 = t2 * 4
 105: t4 = hr[t3]
 106: t5 = inttofloat t4
 107: t6 = inttofloat sbp
 108: t7 = t5 / t6
 109: if t7 > 0.9 goto _
 110: goto _
 after:
 100: if sbp != 0 goto 102
 101: goto _
 102: t1 = head + 7
 103: t2 = t1 % 8
 104: t3 = t2 * 4
 105: t4 = hr[t3]
 106: t5 = inttofloat t4
 107: t6 = inttofloat sbp
 108: t7 = t5 / t6
 109: if t7 > 0.9 goto _
 110: goto _

backpatch([109], 111)   [if true]
 before:
 100: if sbp != 0 goto 102
 101: goto _
 102: t1 = head + 7
 103: t2 = t1 % 8
 104: t3 = t2 * 4
 105: t4 = hr[t3]
 106: t5 = inttofloat t4
 107: t6 = inttofloat sbp
 108: t7 = t5 / t6
 109: if t7 > 0.9 goto _
 110: goto _
 111: level = 2
 after:
 100: if sbp != 0 goto 102
 101: goto _
 102: t1 = head + 7
 103: t2 = t1 % 8
 104: t3 = t2 * 4
 105: t4 = hr[t3]
 106: t5 = inttofloat t4
 107: t6 = inttofloat sbp
 108: t7 = t5 / t6
 109: if t7 > 0.9 goto 111
 110: goto _
 111: level = 2

backpatch([101, 110], 112)   [end of rule]
 before:
 100: if sbp != 0 goto 102
 101: goto _
 102: t1 = head + 7
 103: t2 = t1 % 8
 104: t3 = t2 * 4
 105: t4 = hr[t3]
 106: t5 = inttofloat t4
 107: t6 = inttofloat sbp
 108: t7 = t5 / t6
 109: if t7 > 0.9 goto 111
 110: goto _
 111: level = 2
 after:
 100: if sbp != 0 goto 102
 101: goto 112
 102: t1 = head + 7
 103: t2 = t1 % 8
 104: t3 = t2 * 4
 105: t4 = hr[t3]
 106: t5 = inttofloat t4
 107: t6 = inttofloat sbp
 108: t7 = t5 / t6
 109: if t7 > 0.9 goto 111
 110: goto 112
 111: level = 2

final listing
 100: if sbp != 0 goto 102
 101: goto 112
 102: t1 = head + 7
 103: t2 = t1 % 8
 104: t3 = t2 * 4
 105: t4 = hr[t3]
 106: t5 = inttofloat t4
 107: t6 = inttofloat sbp
 108: t7 = t5 / t6
 109: if t7 > 0.9 goto 111
 110: goto 112
 111: level = 2

========== LINE 30: if (spo2 < 90.0 or read(SPO2) < 92.0 and temp > 38.5) level = level + 1;
B -> E1 < E2                   truelist=[100] falselist=[101]
B -> E1 < E2                   truelist=[104] falselist=[105]
B -> E1 > E2                   truelist=[106] falselist=[107]
B -> B1 and M B2  (M.quad=106) truelist=[106] falselist=[105, 107]
B -> B1 or M B2   (M.quad=102) truelist=[100, 106] falselist=[105, 107]

backpatch([104], 106)   [and: B1 true]
 before:
 100: if spo2 < 90.0 goto _
 101: goto _
 102: param 2
 103: t1 = call read, 1
 104: if t1 < 92.0 goto _
 105: goto _
 106: if temp > 38.5 goto _
 107: goto _
 after:
 100: if spo2 < 90.0 goto _
 101: goto _
 102: param 2
 103: t1 = call read, 1
 104: if t1 < 92.0 goto 106
 105: goto _
 106: if temp > 38.5 goto _
 107: goto _

backpatch([101], 102)   [or: B1 false]
 before:
 100: if spo2 < 90.0 goto _
 101: goto _
 102: param 2
 103: t1 = call read, 1
 104: if t1 < 92.0 goto 106
 105: goto _
 106: if temp > 38.5 goto _
 107: goto _
 after:
 100: if spo2 < 90.0 goto _
 101: goto 102
 102: param 2
 103: t1 = call read, 1
 104: if t1 < 92.0 goto 106
 105: goto _
 106: if temp > 38.5 goto _
 107: goto _

backpatch([100, 106], 108)   [if true]
 before:
 100: if spo2 < 90.0 goto _
 101: goto 102
 102: param 2
 103: t1 = call read, 1
 104: if t1 < 92.0 goto 106
 105: goto _
 106: if temp > 38.5 goto _
 107: goto _
 108: t2 = level + 1
 109: level = t2
 after:
 100: if spo2 < 90.0 goto 108
 101: goto 102
 102: param 2
 103: t1 = call read, 1
 104: if t1 < 92.0 goto 106
 105: goto _
 106: if temp > 38.5 goto 108
 107: goto _
 108: t2 = level + 1
 109: level = t2

backpatch([105, 107], 110)   [end of rule]
 before:
 100: if spo2 < 90.0 goto 108
 101: goto 102
 102: param 2
 103: t1 = call read, 1
 104: if t1 < 92.0 goto 106
 105: goto _
 106: if temp > 38.5 goto 108
 107: goto _
 108: t2 = level + 1
 109: level = t2
 after:
 100: if spo2 < 90.0 goto 108
 101: goto 102
 102: param 2
 103: t1 = call read, 1
 104: if t1 < 92.0 goto 106
 105: goto 110
 106: if temp > 38.5 goto 108
 107: goto 110
 108: t2 = level + 1
 109: level = t2

final listing
 100: if spo2 < 90.0 goto 108
 101: goto 102
 102: param 2
 103: t1 = call read, 1
 104: if t1 < 92.0 goto 106
 105: goto 110
 106: if temp > 38.5 goto 108
 107: goto 110
 108: t2 = level + 1
 109: level = t2
first read below 90: executed [100, 108, 109] ; skipped [101, 102, 103, 104, 105, 106, 107]

========== LINE 31: if ((map < 65.0 or avgHr > 130.0) and not (p.age < 18)) level = 3;
B -> E1 < E2                   truelist=[100] falselist=[101]
B -> E1 > E2                   truelist=[102] falselist=[103]
B -> B1 or M B2   (M.quad=102) truelist=[100, 102] falselist=[103]
B -> E1 < E2                   truelist=[105] falselist=[106]
B -> not B1                    truelist=[106] falselist=[105]
B -> B1 and M B2  (M.quad=104) truelist=[106] falselist=[103, 105]

backpatch([101], 102)   [or: B1 false]
 before:
 100: if map < 65.0 goto _
 101: goto _
 102: if avgHr > 130.0 goto _
 103: goto _
 after:
 100: if map < 65.0 goto _
 101: goto 102
 102: if avgHr > 130.0 goto _
 103: goto _

backpatch([100, 102], 104)   [and: B1 true]
 before:
 100: if map < 65.0 goto _
 101: goto 102
 102: if avgHr > 130.0 goto _
 103: goto _
 104: t1 = p[4]
 105: if t1 < 18 goto _
 106: goto _
 after:
 100: if map < 65.0 goto 104
 101: goto 102
 102: if avgHr > 130.0 goto 104
 103: goto _
 104: t1 = p[4]
 105: if t1 < 18 goto _
 106: goto _

backpatch([106], 107)   [if true]
 before:
 100: if map < 65.0 goto 104
 101: goto 102
 102: if avgHr > 130.0 goto 104
 103: goto _
 104: t1 = p[4]
 105: if t1 < 18 goto _
 106: goto _
 107: level = 3
 after:
 100: if map < 65.0 goto 104
 101: goto 102
 102: if avgHr > 130.0 goto 104
 103: goto _
 104: t1 = p[4]
 105: if t1 < 18 goto _
 106: goto 107
 107: level = 3

backpatch([103, 105], 108)   [end of rule]
 before:
 100: if map < 65.0 goto 104
 101: goto 102
 102: if avgHr > 130.0 goto 104
 103: goto _
 104: t1 = p[4]
 105: if t1 < 18 goto _
 106: goto 107
 107: level = 3
 after:
 100: if map < 65.0 goto 104
 101: goto 102
 102: if avgHr > 130.0 goto 104
 103: goto 108
 104: t1 = p[4]
 105: if t1 < 18 goto 108
 106: goto 107
 107: level = 3

final listing
 100: if map < 65.0 goto 104
 101: goto 102
 102: if avgHr > 130.0 goto 104
 103: goto 108
 104: t1 = p[4]
 105: if t1 < 18 goto 108
 106: goto 107
 107: level = 3
```

## 4.3 Numerical against jumping code

```
========== NUMERIC versus JUMPING, line 28 on TC-03 (sbp = 0)

sbp != 0 and X; jumping code
   0: if sbp != 0 goto 2
   1: goto 12
   2: t1 = head + 7
   3: t2 = t1 % 8
   4: t3 = t2 * 4
   5: t4 = hr[t3]
   6: t5 = inttofloat t4
   7: t6 = inttofloat sbp
   8: t7 = t5 / t6
   9: if t7 > 0.9 goto 11
  10: goto 12
  11: level = 2
  -> ok, instructions executed 2

sbp != 0 and X; numeric code
   0: t1 = sbp != 0
   1: t2 = head + 7
   2: t3 = t2 % 8
   3: t4 = t3 * 4
   4: t5 = hr[t4]
   5: t6 = inttofloat t5
   6: t7 = inttofloat sbp
   7: t8 = t6 / t7
   8: t9 = t8 > 0.9
   9: t10 = t1 and t9
  10: if t10 != 0 goto 12
  11: goto 13
  12: level = 2
  -> HALT: division by zero, instructions executed 8

X and sbp != 0 (reordered); jumping code
   0: t1 = head + 7
   1: t2 = t1 % 8
   2: t3 = t2 * 4
   3: t4 = hr[t3]
   4: t5 = inttofloat t4
   5: t6 = inttofloat sbp
   6: t7 = t5 / t6
   7: if t7 > 0.9 goto 9
   8: goto 12
   9: if sbp != 0 goto 11
  10: goto 12
  11: level = 2
  -> HALT: division by zero, instructions executed 7

X and sbp != 0 (reordered); numeric code
   0: t1 = head + 7
   1: t2 = t1 % 8
   2: t3 = t2 * 4
   3: t4 = hr[t3]
   4: t5 = inttofloat t4
   5: t6 = inttofloat sbp
   6: t7 = t5 / t6
   7: t8 = t7 > 0.9
   8: t9 = sbp != 0
   9: t10 = t8 and t9
  10: if t10 != 0 goto 12
  11: goto 13
  12: level = 2
  -> HALT: division by zero, instructions executed 7

FULL RULE, NUMERIC TRANSLATION
TC     expected level/samples/actions          actual level/samples/actions            shock  instr result
TC-01  0/2/none                                0/2/none                                0.650  218   PASS
TC-02  2/2/notify(1,2);page(107,2)             2/2/notify(1,2);page(107,2)             0.950  229   PASS
TC-03  3/2/page(107,3)                         HALT: division by zero                  -      189   FAIL
TC-04  1/1/notify(1,1)                         1/2/notify(1,1)                         0.818  109   FAIL
TC-05  3/2/page(107,3)                         3/2/page(107,3)                         0.873  227   PASS
TC-06  3/2/page(107,3)                         3/2/page(107,3)                         1.500  228   PASS
TC-07  0/2/none                                0/2/none                                -0.008 204   PASS
TC-08  0/2/none                                0/2/none                                0.750  62    PASS
TC-09  1/2/notify(1,1)                         1/2/notify(1,1)                         0.680  223   PASS
TC-10  1/1/notify(1,1)                         1/2/notify(1,1)                         0.680  223   FAIL
TC-11  0/2/none                                0/2/none                                0.900  218   PASS
TC-12  3/2/page(107,3)                         3/2/page(107,3)                         1.087  227   PASS
9/12 passed
```

Jumping code is safe because `and` patches B1.truelist to the start of B2, so B2 is reached only when `sbp != 0` is true. The numerical version always computes the division and halts. Reordering to `hr/sbp > 0.9 and sbp != 0` is **not** safe: the division becomes B1 and runs first.

## 4.4 Side effects

**Prediction:** TC-09 consumes 2 samples, level 1, nothing left of the listed stream; TC-10 consumes 1, level 1, and the next cycle reads 80.0 first.

```
========== SIDE EFFECTS (predicted: TC-09 consumes 2, level 1, FIFO then empty; TC-10 consumes 1, level 1, next read 80.0)
  TC-09: consumed 2, level 1, left in FIFO []
  TC-10: consumed 1, level 1, left in FIFO [80.0]
  hoisted second read, TC-04: consumed 2 (original 1), left []
  hoisted second read, TC-10: consumed 2 (original 1), left []
```

The prediction held. Hoisting the second read to the top of the rule would always consume two samples, so the next cycle would see a different sample.

## 4.5 De Morgan rewrite

**Prediction:** `not` exchanges the truelist and falselist of the whole inner `or`; the instruction count is unchanged; no outcome changes.

```
========== DE MORGAN (predicted: truelist/falselist exchanged by 'not', same number of instructions, no outcome change)
rewritten
 100: if map >= 65.0 goto 102
 101: goto 104
 102: if avgHr <= 130.0 goto 108
 103: goto 104
 104: t1 = p[4]
 105: if t1 < 18 goto 108
 106: goto 107
 107: level = 3
B -> E1 >= E2                  truelist=[100] falselist=[101]
B -> E1 <= E2                  truelist=[102] falselist=[103]
B -> B1 and M B2  (M.quad=102) truelist=[102] falselist=[101, 103]
B -> E1 < E2                   truelist=[105] falselist=[106]
B -> B1 or M B2   (M.quad=104) truelist=[102, 105] falselist=[106]
B -> not B1                    truelist=[106] falselist=[102, 105]
instructions: original 8, rewritten 8
all 12 cases give the same level, actions and consumption: True
```

All three parts held.

# Task 5. Flow of control (14)

## 5.1 Scheme

```
TRANSLATION SCHEME ControlFlow
GRAMMAR:
  S -> if ( B ) M S1 | if ( B ) M1 S1 N else M2 S2 | while M1 ( B ) M2 S1
     | for ( A1 ; M1 B ; M2 A2 ) N M3 S1 | { Ls } | break ;          Ls -> Ls M S | S
ATTRIBUTES: S.nextlist, Ls.nextlist, N.nextlist (synthesized); M.quad
GLOBAL STATE: nextquad; context <- empty stack of breaklists
BEGIN
  M -> ε   { M.quad <- nextquad }
  N -> ε   { N.nextlist <- makelist(nextquad); emit(goto _) }
  S -> if ( B ) M S1
           { backpatch(B.truelist, M.quad); S.nextlist <- merge(B.falselist, S1.nextlist) }
  S -> if ( B ) M1 S1 N else M2 S2
           { backpatch(B.truelist, M1.quad); backpatch(B.falselist, M2.quad)
             S.nextlist <- merge(S1.nextlist, merge(N.nextlist, S2.nextlist)) }
  S -> while M1 ( B ) M2 { PUSH empty list on context } S1
           { brk <- POP context
             backpatch(B.truelist, M2.quad); backpatch(S1.nextlist, M1.quad)
             emit(goto M1.quad); S.nextlist <- merge(B.falselist, brk) }
  S -> for ( A1 ; M1 B ; M2 A2 ) N M3 { PUSH } S1
           { brk <- POP context; emit is ordered as: B, A2, goto M1 (that goto is N), S1
             backpatch(B.truelist, M3.quad); backpatch(S1.nextlist, M2.quad)
             emit(goto M2.quad); S.nextlist <- merge(B.falselist, brk) }
  S -> break ;   { IF context is empty THEN ERROR 'break outside loop / switch' END IF
                   ADD nextquad to TOP(context); emit(goto _); S.nextlist <- empty }
  Ls -> Ls1 M S  { backpatch(Ls1.nextlist, M.quad); Ls.nextlist <- S.nextlist }
  Ls -> S        { Ls.nextlist <- S.nextlist }
  P -> Ls M      { backpatch(Ls.nextlist, M.quad) }
END
// In the for-loop the goto back to M1 is emitted immediately after A2; the body follows it.
```

## 5.2 and 5.3 Backpatching and checker

The `break` jump is kept on the context stack and patched when the whole `while` is finished, through the loop's S.nextlist. The normal exit is B.falselist. Both reach the same instruction, but they are collected differently: the break is inside the body and must not be patched to the loop test as S1.nextlist is.

```
========== BACKPATCHING, lines 19-26

backpatch([110], 112)   [if true]
 before:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto _
 105: goto _
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto _
 111: goto _
 112: goto _
 after:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto _
 105: goto _
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto _
 112: goto _

backpatch([111], 113)   [statement list]
 before:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto _
 105: goto _
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto _
 112: goto _
 after:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto _
 105: goto _
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto _

backpatch([104], 106)   [while true]
 before:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto _
 105: goto _
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto _
 113: t5 = head + i
 114: t6 = t5 % 8
 115: t7 = t6 * 4
 116: t8 = hr[t7]
 117: t9 = sum + t8
 118: sum = t9
 119: t10 = valid + 1
 120: valid = t10
 121: t11 = i + 1
 122: i = t11
 after:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto 106
 105: goto _
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto _
 113: t5 = head + i
 114: t6 = t5 % 8
 115: t7 = t6 * 4
 116: t8 = hr[t7]
 117: t9 = sum + t8
 118: sum = t9
 119: t10 = valid + 1
 120: valid = t10
 121: t11 = i + 1
 122: i = t11

backpatch([105, 112], 124)   [statement list]
 before:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto 106
 105: goto _
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto _
 113: t5 = head + i
 114: t6 = t5 % 8
 115: t7 = t6 * 4
 116: t8 = hr[t7]
 117: t9 = sum + t8
 118: sum = t9
 119: t10 = valid + 1
 120: valid = t10
 121: t11 = i + 1
 122: i = t11
 123: goto 104
 after:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto 106
 105: goto 124
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto 124
 113: t5 = head + i
 114: t6 = t5 % 8
 115: t7 = t6 * 4
 116: t8 = hr[t7]
 117: t9 = sum + t8
 118: sum = t9
 119: t10 = valid + 1
 120: valid = t10
 121: t11 = i + 1
 122: i = t11
 123: goto 104

backpatch([124], 126)   [if true]
 before:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto 106
 105: goto 124
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto 124
 113: t5 = head + i
 114: t6 = t5 % 8
 115: t7 = t6 * 4
 116: t8 = hr[t7]
 117: t9 = sum + t8
 118: sum = t9
 119: t10 = valid + 1
 120: valid = t10
 121: t11 = i + 1
 122: i = t11
 123: goto 104
 124: if valid != 0 goto _
 125: goto _
 126: t12 = inttofloat sum
 127: t13 = inttofloat valid
 128: t14 = t12 / t13
 129: avgHr = t14
 130: goto _
 131: t15 = inttofloat 0
 132: avgHr = t15
 after:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto 106
 105: goto 124
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto 124
 113: t5 = head + i
 114: t6 = t5 % 8
 115: t7 = t6 * 4
 116: t8 = hr[t7]
 117: t9 = sum + t8
 118: sum = t9
 119: t10 = valid + 1
 120: valid = t10
 121: t11 = i + 1
 122: i = t11
 123: goto 104
 124: if valid != 0 goto 126
 125: goto _
 126: t12 = inttofloat sum
 127: t13 = inttofloat valid
 128: t14 = t12 / t13
 129: avgHr = t14
 130: goto _
 131: t15 = inttofloat 0
 132: avgHr = t15

backpatch([125], 131)   [if false]
 before:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto 106
 105: goto 124
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto 124
 113: t5 = head + i
 114: t6 = t5 % 8
 115: t7 = t6 * 4
 116: t8 = hr[t7]
 117: t9 = sum + t8
 118: sum = t9
 119: t10 = valid + 1
 120: valid = t10
 121: t11 = i + 1
 122: i = t11
 123: goto 104
 124: if valid != 0 goto 126
 125: goto _
 126: t12 = inttofloat sum
 127: t13 = inttofloat valid
 128: t14 = t12 / t13
 129: avgHr = t14
 130: goto _
 131: t15 = inttofloat 0
 132: avgHr = t15
 after:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto 106
 105: goto 124
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto 124
 113: t5 = head + i
 114: t6 = t5 % 8
 115: t7 = t6 * 4
 116: t8 = hr[t7]
 117: t9 = sum + t8
 118: sum = t9
 119: t10 = valid + 1
 120: valid = t10
 121: t11 = i + 1
 122: i = t11
 123: goto 104
 124: if valid != 0 goto 126
 125: goto 131
 126: t12 = inttofloat sum
 127: t13 = inttofloat valid
 128: t14 = t12 / t13
 129: avgHr = t14
 130: goto _
 131: t15 = inttofloat 0
 132: avgHr = t15

backpatch([130], 133)   [end of rule]
 before:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto 106
 105: goto 124
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto 124
 113: t5 = head + i
 114: t6 = t5 % 8
 115: t7 = t6 * 4
 116: t8 = hr[t7]
 117: t9 = sum + t8
 118: sum = t9
 119: t10 = valid + 1
 120: valid = t10
 121: t11 = i + 1
 122: i = t11
 123: goto 104
 124: if valid != 0 goto 126
 125: goto 131
 126: t12 = inttofloat sum
 127: t13 = inttofloat valid
 128: t14 = t12 / t13
 129: avgHr = t14
 130: goto _
 131: t15 = inttofloat 0
 132: avgHr = t15
 after:
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto 106
 105: goto 124
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto 124
 113: t5 = head + i
 114: t6 = t5 % 8
 115: t7 = t6 * 4
 116: t8 = hr[t7]
 117: t9 = sum + t8
 118: sum = t9
 119: t10 = valid + 1
 120: valid = t10
 121: t11 = i + 1
 122: i = t11
 123: goto 104
 124: if valid != 0 goto 126
 125: goto 131
 126: t12 = inttofloat sum
 127: t13 = inttofloat valid
 128: t14 = t12 / t13
 129: avgHr = t14
 130: goto 133
 131: t15 = inttofloat 0
 132: avgHr = t15

FINAL CODE
 100: level = 0
 101: sum = 0
 102: valid = 0
 103: i = 0
 104: if i < 8 goto 106
 105: goto 124
 106: t1 = head + i
 107: t2 = t1 % 8
 108: t3 = t2 * 4
 109: t4 = hr[t3]
 110: if t4 < 0 goto 112
 111: goto 113
 112: goto 124
 113: t5 = head + i
 114: t6 = t5 % 8
 115: t7 = t6 * 4
 116: t8 = hr[t7]
 117: t9 = sum + t8
 118: sum = t9
 119: t10 = valid + 1
 120: valid = t10
 121: t11 = i + 1
 122: i = t11
 123: goto 104
 124: if valid != 0 goto 126
 125: goto 131
 126: t12 = inttofloat sum
 127: t13 = inttofloat valid
 128: t14 = t12 / t13
 129: avgHr = t14
 130: goto 133
 131: t15 = inttofloat 0
 132: avgHr = t15
checker: no problems

========== DELIBERATELY SKIPPED BACKPATCH ('while true')
checker: ["4: unresolved jump target '_'"]

========== FOR LOOP AND BREAK
   0: s = 0
   1: i = 0
   2: if i < 10 goto 7
   3: goto 13
   4: t1 = i + 1
   5: i = t1
   6: goto 2
   7: if i == 4 goto 9
   8: goto 10
   9: goto 13
  10: t2 = s + i
  11: s = t2
  12: goto 4
s = 6 i = 4 checker: no problems
```

With `while true` left unpatched, the downloaded code would hold `goto _`, a jump with no target: MedVM could not execute it, and the monitor would fault or behave unpredictably instead of scanning heart rate.

## 5.4 Cycle budget

```
========== CYCLE BUDGET (200)
  TC-01: 190
  TC-04: 88
  TC-08: 49
  worst case found over 20000 generated inputs: 204 instructions, inputs {'hr': 140, 'age': 40, 'fifo': [91.0, 85.0], 'head': 3, 'sbp': 150, 'dbp': 60, 'temp': 39.0}, level 3, actions ['page(107,3)']
  of which the scan loop (quads 4-23) executes 146 (72%)
  same input after branch inversion and jump threading: 192
```

**The unoptimised rule does not fit.** The worst case found is 204, and TC-02 (201) and TC-05 (202) also exceed 200 (Task 8). The scan loop dominates. Branch inversion (`if c goto next+2; goto L` becomes `ifnot c goto L`) and jump threading bring the worst case found to 192 without changing the rule. The search was random, not exhaustive, so 204 and 192 are observed maxima, not proofs.

## 5.5 Forensics

Defects: (1) B.truelist is patched to M1, the condition, instead of M2, the body; (2) S1.nextlist is patched to M2 instead of M1, so a body that ends by jumping skips the test; (3) S.nextlist omits the break list, leaving `goto _`.

Repair:

```
S -> while M1 ( B ) M2 { PUSH } S1
     { brk <- POP
       backpatch(B.truelist, M2.quad); backpatch(S1.nextlist, M1.quad)
       emit(goto M1.quad); S.nextlist <- merge(B.falselist, brk) }
```


```
========== FORENSICS: the colleague's while production

smallest failing input: int i; i = 0; while (i < 1) i = i + 1;   [faulty]
   0: i = 0
   1: if i < 1 goto 1
   2: goto 6
   3: t1 = i + 1
   4: i = t1
   5: goto 1
  checker: ok
  -> DID NOT TERMINATE, executed 200, i = 0, first quads run [0, 1, 1, 1, 1, 1, 1, 1]

smallest failing input: int i; i = 0; while (i < 1) i = i + 1;   [repaired]
   0: i = 0
   1: if i < 1 goto 3
   2: goto 6
   3: t1 = i + 1
   4: i = t1
   5: goto 1
  checker: ok
  -> ok, executed 7, i = 1, first quads run [0, 1, 3, 4, 5, 1, 2]

regression input (condition false at entry): int i; i = 5; while (i < 1) i = i + 1;   [faulty]
   0: i = 5
   1: if i < 1 goto 1
   2: goto 6
   3: t1 = i + 1
   4: i = t1
   5: goto 1
  checker: ok
  -> ok, executed 3, i = 5, first quads run [0, 1, 2]

regression input (condition false at entry): int i; i = 5; while (i < 1) i = i + 1;   [repaired]
   0: i = 5
   1: if i < 1 goto 3
   2: goto 6
   3: t1 = i + 1
   4: i = t1
   5: goto 1
  checker: ok
  -> ok, executed 3, i = 5, first quads run [0, 1, 2]

break inside loop: int i; i = 0; while (i < 3) { if (i == 1) break; i = i + 1; }   [faulty]
   0: i = 0
   1: if i < 3 goto 1
   2: goto 9
   3: if i == 1 goto 5
   4: goto 6
   5: goto _
   6: t1 = i + 1
   7: i = t1
   8: goto 1
  checker: ["5: unresolved jump target '_'"]
  -> DID NOT TERMINATE, executed 200, i = 0, first quads run [0, 1, 1, 1, 1, 1, 1, 1]

break inside loop: int i; i = 0; while (i < 3) { if (i == 1) break; i = i + 1; }   [repaired]
   0: i = 0
   1: if i < 3 goto 3
   2: goto 9
   3: if i == 1 goto 5
   4: goto 6
   5: goto 9
   6: t1 = i + 1
   7: i = t1
   8: goto 1
  checker: ok
  -> ok, executed 10, i = 1, first quads run [0, 1, 3, 4, 6, 7, 8, 1]
```

# Task 6. Switch translation (12)

## 6.1 Scheme

```
TRANSLATION SCHEME Switch
GRAMMAR: S -> switch ( E ) { Cases }      Cases -> ( case num : Ls | default : Ls )*
ATTRIBUTES: E.place, E.type; S.nextlist
GLOBAL STATE: nextquad; context stack; map <- {} (value -> quad); def <- NIL
BEGIN
  after E        { IF E.type != integer THEN ERROR 'selector must be int' END IF
                   t <- newtemp(); emit(t = E.place)                 // evaluated exactly once
                   test <- makelist(nextquad); emit(goto _); PUSH empty list on context }
  case num :     { IF num.value IN map THEN ERROR 'duplicate case label' END IF; map[num.value] <- nextquad }
  default :      { IF def != NIL THEN ERROR 'duplicate default label' END IF; def <- nextquad }
  between cases  { backpatch(previous Ls.nextlist, nextquad) }       // fall-through needs no jump
  }              { IF def = NIL THEN ERROR 'switch has no default' END IF
                   exits <- merge(POP context, merge(last Ls.nextlist, makelist(nextquad))); emit(goto _)
                   backpatch(test, nextquad)
                   CALL Dispatch(t, map, def); S.nextlist <- exits }
END
ALGORITHM Dispatch(t, map, def)
BEGIN
  (A) FOR each (v, q) IN map DO emit(if t == v goto q) END FOR; emit(goto def)
  (B) Search(sorted values, lo, hi): IF lo > hi THEN emit(goto def) ELSE m <- middle
        emit(if t == v[m] goto map[v[m]]); IF lo = hi THEN emit(goto def)
        ELSE left <- makelist(nextquad); emit(if t < v[m] goto _); Search(m+1, hi)
             backpatch(left, nextquad); Search(lo, m-1) END IF END IF
  (C) u <- newtemp(); emit(u = t - low); emit(if u < 0 goto D); emit(if u > high - low goto D)
      table[k] <- map[low+k] OR def FOR k <- 0 .. high-low; emit(goto table[u]); D: emit(goto def)
END
```

## Generated code

```
========== reference switch, strategy A sequential
   0: t1 = level
   1: goto 21
   2: goto 26
   3: param 1
   4: param 1
   5: call notify, 2
   6: goto 26
   7: param 1
   8: param 2
   9: call notify, 2
  10: t2 = p[16]
  11: param t2
  12: t3 = call oncall, 1
  13: param t3
  14: param level
  15: call page, 2
  16: goto 26
  17: param 1
  18: param 9
  19: call notify, 2
  20: goto 26
  21: if t1 == 0 goto 2
  22: if t1 == 1 goto 3
  23: if t1 == 2 goto 7
  24: if t1 == 3 goto 10
  25: goto 17
  checker: no problems
    level=0   actions=none  executed=4
    level=1   actions=['notify(1,1)']  executed=8
    level=2   actions=['notify(1,2)', 'page(107,2)']  executed=15
    level=3   actions=['page(107,3)']  executed=13
    level=7   actions=['notify(1,9)']  executed=11
    level=-1  actions=['notify(1,9)']  executed=11

========== reference switch, strategy B binary search
   0: t1 = level
   1: goto 21
   2: goto 30
   3: param 1
   4: param 1
   5: call notify, 2
   6: goto 30
   7: param 1
   8: param 2
   9: call notify, 2
  10: t2 = p[16]
  11: param t2
  12: t3 = call oncall, 1
  13: param t3
  14: param level
  15: call page, 2
  16: goto 30
  17: param 1
  18: param 9
  19: call notify, 2
  20: goto 30
  21: if t1 == 1 goto 3
  22: if t1 < 1 goto 28
  23: if t1 == 2 goto 7
  24: if t1 < 2 goto 27
  25: if t1 == 3 goto 10
  26: goto 17
  27: goto 17
  28: if t1 == 0 goto 2
  29: goto 17
  checker: no problems
    level=0   actions=none  executed=6
    level=1   actions=['notify(1,1)']  executed=7
    level=2   actions=['notify(1,2)', 'page(107,2)']  executed=15
    level=3   actions=['page(107,3)']  executed=14
    level=7   actions=['notify(1,9)']  executed=12
    level=-1  actions=['notify(1,9)']  executed=10

========== reference switch, strategy C jump table
   0: t1 = level
   1: goto 21
   2: goto 26
   3: param 1
   4: param 1
   5: call notify, 2
   6: goto 26
   7: param 1
   8: param 2
   9: call notify, 2
  10: t2 = p[16]
  11: param t2
  12: t3 = call oncall, 1
  13: param t3
  14: param level
  15: call page, 2
  16: goto 26
  17: param 1
  18: param 9
  19: call notify, 2
  20: goto 26
  21: t4 = t1 - 0
  22: if t4 < 0 goto 25
  23: if t4 > 3 goto 25
  24: goto jt1[t4]   jt1 = [2, 3, 7, 10]
  25: goto 17
  checker: no problems
    level=0   actions=none  executed=7
    level=1   actions=['notify(1,1)']  executed=10
    level=2   actions=['notify(1,2)', 'page(107,2)']  executed=16
    level=3   actions=['page(107,3)']  executed=13
    level=7   actions=['notify(1,9)']  executed=10
    level=-1  actions=['notify(1,9)']  executed=9
```

## 6.2 Comparison

```
========== COMPARISON (columns first..none = comparisons executed)
  dispatcher                        strategy          instr  first  middle  last  none  table bytes
  dense {0,1,2,3}                   A sequential      27     1      3       4     4     0
  dense {0,1,2,3}                   B binary search   31     3      3       5     5     0
  dense {0,1,2,3}                   C jump table      27     2      2       2     2     16
  sparse {101,102,250,4040,9001}    A sequential      32     1      3       5     5     0
  sparse {101,102,250,4040,9001}    B binary search   38     3      1       5     4     0
  sparse {101,102,250,4040,9001}    C jump table      31     2      2       2     1     35604
  three {0,1,2}                     A sequential      22     1      2       3     3     0
  three {0,1,2}                     B binary search   24     3      1       3     3     0
  three {0,1,2}                     C jump table      23     2      2       2     2     12
```


|Dispatcher|Choice|Reason from the numbers|
|---|---|---|
|dense {0,1,2,3}|jump table|2 comparisons every time, 16 B|
|sparse fault codes|binary search|at most 5 comparisons; a table needs 35,604 B|
|three {0,1,2}|sequential|at most 3 comparisons, fewest instructions (22)|

Comparisons are only part of the 200-instruction budget: the rule's worst case is already close to it (Task 5.4), so the dense alarm dispatcher should keep the constant-time table.

## 6.3 Prediction and result

```
========== PREDICT then verify: add level 100 to the dense dispatcher
  predicted: jump table grows from 4 to 101 entries (404 bytes); sequential worst case 5 comparisons; binary search stays small (about 5)
  dispatcher                        strategy          instr  first  middle  last  none  table bytes
  dense + 100                       A sequential      32     1      3       5     5     0
  dense + 100                       B binary search   38     3      1       5     5     0
  dense + 100                       C jump table      31     2      2       2     2     404
```

**Result:** the table grew to 101 entries (404 B) as predicted. That is wasteful (96 empty slots) but still workable, so "impractical" is relative: it is the only strategy whose memory changed sharply. Worst-case comparisons went from 4 to 5 (sequential) and stayed 5 (binary).

## 6.4 Boundary tests

```
========== BOUNDARY TESTS

empty switch: strict mode -> line 1: switch has no default: an unexpected value would be silent
  A sequential      6 quads, actions for level=-1: NONE (silent), checker: ok
  B binary search   6 quads, actions for level=-1: NONE (silent), checker: ok
  C jump table      6 quads, actions for level=-1: NONE (silent), checker: ok
   0: t1 = uminus 1
   1: level = t1
   2: t2 = level
   3: goto 5
   4: goto 6
   5: goto 6

default only: accepted (strict mode)
  A sequential      9 quads, actions for level=-1: ['notify(1,9)'], checker: ok
  B binary search   9 quads, actions for level=-1: ['notify(1,9)'], checker: ok
  C jump table      9 quads, actions for level=-1: ['notify(1,9)'], checker: ok
   0: t1 = uminus 1
   1: level = t1
   2: t2 = level
   3: goto 8
   4: param 1
   5: param 9
   6: call notify, 2
   7: goto 9
   8: goto 4

negative selector: accepted (strict mode)
  A sequential      16 quads, actions for level=-1: ['notify(1,9)'], checker: ok
  B binary search   18 quads, actions for level=-1: ['notify(1,9)'], checker: ok
  C jump table      18 quads, actions for level=-1: ['notify(1,9)'], checker: ok
   0: t1 = uminus 1
   1: level = t1
   2: t2 = level
   3: goto 13
   4: goto 18
   5: param 1
   6: param 1
   7: call notify, 2
   8: goto 18
   9: param 1
  10: param 9
  11: call notify, 2
  12: goto 18
  13: t3 = t2 - 0
  14: if t3 < 0 goto 17
  15: if t3 > 1 goto 17
  16: goto jt1[t3]   jt1 = [4, 5]
  17: goto 9

default removed: strict mode -> line 1: switch has no default: an unexpected value would be silent
  A sequential      13 quads, actions for level=-1: NONE (silent), checker: ok
  B binary search   15 quads, actions for level=-1: NONE (silent), checker: ok
  C jump table      15 quads, actions for level=-1: NONE (silent), checker: ok
   0: t1 = uminus 1
   1: level = t1
   2: t2 = level
   3: goto 10
   4: goto 15
   5: param 1
   6: param 1
   7: call notify, 2
   8: goto 15
   9: goto 15
  10: t3 = t2 - 0
  11: if t3 < 0 goto 14
  12: if t3 > 1 goto 14
  13: goto jt1[t3]   jt1 = [4, 5]
  14: goto 15

TC-E2: line 36: duplicate case label 2
```

A missing default makes an unexpected level such as −1 silent: no one is notified while the monitor appears to work. **Decision: it is a compile-time error** in VitalScript; the compiler's strict mode enforces this. The table above was produced with the check switched off only to show the consequence.

# Task 7. Procedure calls (10)

## 7.1 Scheme

```
TRANSLATION SCHEME ProcedureCall
GRAMMAR: S -> call? id ( Elist ) ;     E -> id ( Elist )     Elist -> Elist , E | E | ε
ATTRIBUTES: E.place, E.type; GLOBAL STATE: queue (stack of queues, one per open call); procs
BEGIN
  id (           { IF procs[id.name] = NIL THEN ERROR 'undeclared procedure' END IF; new empty queue q }
  Elist -> ε     { q stays empty }
  Elist -> E | Elist , E
                 { IF E is an array name THEN a <- newtemp(); emit(a = & E.name); ADD a to q
                   ELSE ADD E.place to q END IF }
  )              { p <- procs[id.name]
                   IF length(q) != p.n THEN ERROR 'wrong number of arguments' END IF
                   FOR each (a, formal) IN (q, p.params) DO
                       IF types are incompatible THEN ERROR 'argument type' END IF
                       IF formal = float AND a.type = integer THEN a <- widen(a, integer, float) END IF
                   END FOR
                   FOR each a IN q, left to right DO emit(param a) END FOR }
  S -> id ( Elist ) ;  { emit(call id.name, p.n) }
  E -> id ( Elist )    { IF p.result = void THEN ERROR 'returns no value' END IF
                         E.place <- newtemp(); E.type <- p.result; emit(E.place = call id.name, p.n) }
END
```

The array `hr` is passed **by address**: copying 32 bytes each cycle costs instructions and the callee only reads it.

```
spo2 = read(SPO2);
  argument queue: read: queue <- 2   [2]
   0: param 2
   1: t1 = call read, 1
   2: spo2 = t1

page(oncall(p.bed), level);
  argument queue: oncall: queue <- t1   [t1] | page: queue <- t2   [t2] | page: queue <- level   [t2, level]
   0: t1 = p[16]
   1: param t1
   2: t2 = call oncall, 1
   3: param t2
   4: param level
   5: call page, 2

notify(STATION, 1);
  argument queue: notify: queue <- 1   [1] | notify: queue <- 1   [1, 1]
   0: param 1
   1: param 1
   2: call notify, 2

avgHr = average(hr, valid);
  argument queue: average: queue <- t1   [t1] | average: queue <- valid   [t1, valid]
   0: t1 = & hr
   1: param t1
   2: param valid
   3: t2 = call average, 2
   4: avgHr = t2

TC-E4: line 36: wrong number of arguments to 'page' (1 instead of 2)
```

## 7.2 Activation record of average

Offsets relative to the frame base; saved machine status is assumed to be a 4-byte return address plus 4 bytes of registers.

|Offset|Item|Width|
|---|---|---|
|0|parameter a (address)|4|
|4|parameter k|4|
|8|return value (float)|8|
|16|saved status|8|
|24|control link|4|
|28|local s (float)|8|
|36|local j|4|
|40|t1 = j \* 4|4|
|44|t2 = a[t1]|4|
|48|t3 = inttofloat t2|8|
|56|t4 = s + t3|8|
|64|t5 = j + 1|4|
|68|t6 = inttofloat k|8|
|76|t7 = s / t6|8|

Total 84 bytes. In `return s / k`, `s` is float and `k` is int, so `k` is widened before the division. v2 requires this, and v1 would also widen it because one operand is float. No alignment is applied in this layout.

## 7.3 Evaluation order

```
========== EVALUATION ORDER: log2(read(SPO2), read(SPO2)) with FIFO 93, 88
  predicted: left-to-right logs (93, 88); right-to-left logs (88, 93)

ltr
   0: param 2
   1: t1 = call read, 1
   2: param 2
   3: t2 = call read, 1
   4: param t1
   5: param t2
   6: call log2, 2
  logged (93.0, 88.0)

rtl
   0: param 2
   1: t2 = call read, 1
   2: param 2
   3: t1 = call read, 1
   4: param t1
   5: param t2
   6: call log2, 2
  logged (88.0, 93.0)
```

Both predictions held. VitalScript should fix **left to right**: it matches reading order, and because read() consumes samples the order changes what is logged. The rule writer cannot control it from the source, so the compiler must guarantee it.

## 7.4 Variable number of stations

- **Scheme:** the procedure entry needs a minimum count and a repeated parameter type; the check becomes `length(q) >= minimum` and each extra argument is type-checked.
- **call p, n:** n now differs between call sites and must be the actual count.
- **Activation record:** the callee cannot use fixed offsets for the extra arguments; it needs n passed at a known slot and indexes from there, with the fixed parameter `level` first.
- **Budget:** each extra station adds a param and notification work, so a maximum should be set.

# Task 8. Integration, validation and safety defence (14)

## 8.1 Integrated compiler

Modules: `lexer` (scanner), `compiler` (parser and semantic actions), `symbols`, `emitter` (backpatcher), `checker`, `output`, with `medvm` as the interpreter.

```
========== FINAL LISTING (reference program, v2)
   0: level = 0
   1: sum = 0
   2: valid = 0
   3: i = 0
   4: if i < 8 goto 6
   5: goto 24
   6: t1 = head + i
   7: t2 = t1 % 8
   8: t3 = t2 * 4
   9: t4 = hr[t3]
  10: if t4 < 0 goto 12
  11: goto 13
  12: goto 24
  13: t5 = head + i
  14: t6 = t5 % 8
  15: t7 = t6 * 4
  16: t8 = hr[t7]
  17: t9 = sum + t8
  18: sum = t9
  19: t10 = valid + 1
  20: valid = t10
  21: t11 = i + 1
  22: i = t11
  23: goto 4
  24: if valid != 0 goto 26
  25: goto 31
  26: t12 = inttofloat sum
  27: t13 = inttofloat valid
  28: t14 = t12 / t13
  29: avgHr = t14
  30: goto 33
  31: t15 = inttofloat 0
  32: avgHr = t15
  33: t16 = sbp - dbp
  34: t17 = inttofloat t16
  35: t18 = inttofloat 3
  36: t19 = t17 / t18
  37: t20 = inttofloat dbp
  38: t21 = t20 + t19
  39: map = t21
  40: if sbp != 0 goto 42
  41: goto 52
  42: t22 = head + 7
  43: t23 = t22 % 8
  44: t24 = t23 * 4
  45: t25 = hr[t24]
  46: t26 = inttofloat t25
  47: t27 = inttofloat sbp
  48: t28 = t26 / t27
  49: if t28 > 0.9 goto 51
  50: goto 52
  51: level = 2
  52: param 2
  53: t29 = call read, 1
  54: spo2 = t29
  55: if spo2 < 90.0 goto 63
  56: goto 57
  57: param 2
  58: t30 = call read, 1
  59: if t30 < 92.0 goto 61
  60: goto 65
  61: if temp > 38.5 goto 63
  62: goto 65
  63: t31 = level + 1
  64: level = t31
  65: if map < 65.0 goto 69
  66: goto 67
  67: if avgHr > 130.0 goto 69
  68: goto 73
  69: t32 = p[4]
  70: if t32 < 18 goto 73
  71: goto 72
  72: level = 3
  73: t33 = level
  74: goto 94
  75: goto 99
  76: param 1
  77: param 1
  78: call notify, 2
  79: goto 99
  80: param 1
  81: param 2
  82: call notify, 2
  83: t34 = p[16]
  84: param t34
  85: t35 = call oncall, 1
  86: param t35
  87: param level
  88: call page, 2
  89: goto 99
  90: param 1
  91: param 9
  92: call notify, 2
  93: goto 99
  94: if t33 == 0 goto 75
  95: if t33 == 1 goto 76
  96: if t33 == 2 goto 80
  97: if t33 == 3 goto 83
  98: goto 90
checker: no problems | quadruples: 99 | data bytes: 6120

========== COMPILE-TIME CASES
  TC-E1: PASS  line 22: undeclared identifier 'sums'
  TC-E2: PASS  line 36: duplicate case label 2
  TC-E3: PASS  line 25: break outside loop / switch
  TC-E4: PASS  line 36: wrong number of arguments to 'page' (1 instead of 2)
  TC-E5: PASS  line 31: record has no field 'height'
  TC-E6: PASS  line 19: type error: float assigned to int
```

## 8.2 MedVM validation

**Hand derivations for TC-07 to TC-12, recorded before running**

|TC|Working|valid / avg|map|level|reads|actions|
|---|---|---|---|---|---|---|
|07|from head 3: 140,142,138,141,139,70,72, then −1 stops; shock = −1/118; 94 not < 92|7 / 120.286|91.333|0|2|none|
|08|first sample is −1; shock 90/120 = 0.75|0 / 0.0|93.333|0|2|none|
|09|90.0 not < 90; 91 < 92 and 38.6 > 38.5|8 / 85.0|96.333|1|2|notify(1,1)|
|10|89.9 < 90, second read skipped|8 / 85.0|96.333|1|1|notify(1,1)|
|11|90/100 = 0.9 is not > 0.9|8 / 90.0|80.0|0|2|none|
|12|shock 1.087 gives 2; map 64 < 65 and not(18 < 18) gives 3|8 / 100.0|64.0|3|2|page(107,3)|

`oncall(7)` is a stub returning 107.

**Results (unoptimised code)**

```
========== RUNTIME CASES
TC     expected level/samples/actions          actual level/samples/actions            shock  instr result
TC-01  0/2/none                                0/2/none                                0.650  190   PASS
TC-02  2/2/notify(1,2);page(107,2)             2/2/notify(1,2);page(107,2)             0.950  201   PASS
TC-03  3/2/page(107,3)                         3/2/page(107,3)                         -      192   PASS
TC-04  1/1/notify(1,1)                         1/1/notify(1,1)                         0.818  88    PASS
TC-05  3/2/page(107,3)                         3/2/page(107,3)                         0.873  202   PASS
TC-06  3/2/page(107,3)                         3/2/page(107,3)                         1.500  200   PASS
TC-07  0/2/none                                0/2/none                                -0.008 177   PASS
TC-08  0/2/none                                0/2/none                                0.750  49    PASS
TC-09  1/2/notify(1,1)                         1/2/notify(1,1)                         0.680  196   PASS
TC-10  1/1/notify(1,1)                         1/1/notify(1,1)                         0.680  191   PASS
TC-11  0/2/none                                0/2/none                                0.900  190   PASS
TC-12  3/2/page(107,3)                         3/2/page(107,3)                         1.087  200   PASS
12/12 passed
```

All 12 match the hand values. PASS covers behaviour only: **TC-02 and TC-05 exceed the 200 budget**, so the release build must apply the optimisations of 8.4.

**Failures diagnosed.** v1 fails TC-02 and TC-05 (translation semantics, fixed by CR-17). Numerical translation halts TC-03 and consumes extra samples (translation strategy). The first alignment implementation disagreed with my prediction (my implementation added C-style record padding).

**TC-03 and TC-07 are not compiler defects.** In TC-03, sbp = dbp = 0 makes map 0 and the rule pages at level 3, exactly as written. In TC-07 the newest sample is lead-off (−1), so the shock index is negative and the shock test silently does nothing. I would report both to the clinical team and suggest guards (`sbp != 0` on the map test; skip lead-off samples for the shock index). The compiler should not change the rule's meaning.

## 8.3 Stress

```
========== STRESS
  30 chained or            quads=61    executed=60    status=ok  checker=ok  
  10 nested ifs            quads=21    executed=11    status=ok  checker=ok  
  200 cases, sequential    quads=606   executed=204   status=ok  checker=ok  OVER BUDGET
  200 cases, binary        quads=860   executed=19    status=ok  checker=ok  
  200 cases, jump table    quads=410   executed=8     status=ok  checker=ok  
  100 operators            quads=101   executed=101   status=ok  checker=ok  
```

No input crashed the compiler or failed the checker. The first limit reached was the **cycle budget**: a 200-case sequential switch executes 204 instructions. Diagnosis: comparisons grow linearly with the case number. Fix: binary search (19 executed) or a jump table (8).

## 8.4 Optimisations

```
========== OPTIMISATIONS
  stage                           quads  01   02   03   04   05   06   07   08   09   10   11   12   pass
  none                            99     190  201  192  88   202  200  177  49   196  191  190  200  12/12
  O1 jump threading + dead code   93     179  191  182  84   191  191  166  45   186  182  179  190  12/12
  O2 branch inversion             91     178  190  181  84   191  191  167  45   185  180  178  190  12/12
  O1 then O2                      86     175  188  179  82   188  190  163  41   183  179  175  188  12/12

optimised listing
   0: level = 0
   1: sum = 0
   2: valid = 0
   3: i = 0
   4: if i >= 8 goto 21
   5: t1 = head + i
   6: t2 = t1 % 8
   7: t3 = t2 * 4
   8: t4 = hr[t3]
   9: if t4 < 0 goto 21
  10: t5 = head + i
  11: t6 = t5 % 8
  12: t7 = t6 * 4
  13: t8 = hr[t7]
  14: t9 = sum + t8
  15: sum = t9
  16: t10 = valid + 1
  17: valid = t10
  18: t11 = i + 1
  19: i = t11
  20: goto 4
  21: if valid == 0 goto 27
  22: t12 = inttofloat sum
  23: t13 = inttofloat valid
  24: t14 = t12 / t13
  25: avgHr = t14
  26: goto 29
  27: t15 = inttofloat 0
  28: avgHr = t15
  29: t16 = sbp - dbp
  30: t17 = inttofloat t16
  31: t18 = inttofloat 3
  32: t19 = t17 / t18
  33: t20 = inttofloat dbp
  34: t21 = t20 + t19
  35: map = t21
  36: if sbp == 0 goto 46
  37: t22 = head + 7
  38: t23 = t22 % 8
  39: t24 = t23 * 4
  40: t25 = hr[t24]
  41: t26 = inttofloat t25
  42: t27 = inttofloat sbp
  43: t28 = t26 / t27
  44: if t28 <= 0.9 goto 46
  45: level = 2
  46: param 2
  47: t29 = call read, 1
  48: spo2 = t29
  49: if spo2 < 90.0 goto 54
  50: param 2
  51: t30 = call read, 1
  52: if t30 >= 92.0 goto 56
  53: if temp <= 38.5 goto 56
  54: t31 = level + 1
  55: level = t31
  56: if map < 65.0 goto 58
  57: if avgHr <= 130.0 goto 61
  58: t32 = p[4]
  59: if t32 < 18 goto 61
  60: level = 3
  61: t33 = level
  62: goto 81
  63: param 1
  64: param 1
  65: call notify, 2
  66: goto 86
  67: param 1
  68: param 2
  69: call notify, 2
  70: t34 = p[16]
  71: param t34
  72: t35 = call oncall, 1
  73: param t35
  74: param level
  75: call page, 2
  76: goto 86
  77: param 1
  78: param 9
  79: call notify, 2
  80: goto 86
  81: if t33 == 0 goto 86
  82: if t33 == 1 goto 63
  83: if t33 == 2 goto 67
  84: if t33 == 3 goto 70
  85: goto 77
```

## 8.5 Technical defence

I would show that all 12 runtime cases give the hand-derived level, actions and sample count, before and after optimisation; all six invalid programs are rejected with line numbers; and the checker finds no unresolved jumps, while catching one I deleted. TC-03 shows that the division guard holds, TC-10 that the second read is skipped, and TC-02 and TC-05 that the v1 defect is fixed. I would also report that unoptimised code exceeded the budget (204 worst observed; 192 optimised).

Testing cannot prove that every rule keeps its meaning: it covers these programs and inputs only. The worst case was found by random search, MedVM is my own model rather than the monitor, the compiler and interpreter share my assumptions, and nothing shows the clinical rule itself is right. Deployment would need the real monitor, broader generated tests against a reference evaluator, and clinical review.

# Appendix. Source code

**src/lexer.py**

```
"""Scanner: returns (kind, text, line)."""
import re
KEYWORDS = {"int","float","char","boolean","record","proc","if","else","while","for","break","switch","case","default",
            "and","or","not","true","false","call","return"}
PATTERN = re.compile(r"(?P<ws>[ \t\r]+)|(?P<nl>\n)|(?P<comment>//[^\n]*)|(?P<fnum>\d+\.\d+)|(?P<inum>\d+)|(?P<id>[A-Za-z_]\w*)|(?P<op><=|>=|==|!=|[-+*/%=<>(){}\[\];,.:&])|(?P<bad>.)")
class CompileError(Exception):
    def __init__(self, line, message):
        super().__init__(f"line {line}: {message}"); self.line = line
def scan(source):
    tokens, line = [], 1
    for m in PATTERN.finditer(source):
        kind, text = m.lastgroup, m.group()
        if kind == "nl": line += 1
        elif kind in ("ws","comment"): pass
        elif kind == "bad": raise CompileError(line, f"illegal character '{text}'")
        else:
            if kind == "id" and text in KEYWORDS: kind = "kw"
            tokens.append((kind, text, line))
    tokens.append(("eof", "<eof>", line))
    return tokens
```

**src/symbols.py**

```
"""Types and symbol tables (hash tables)."""
from dataclasses import dataclass, field
@dataclass
class Type:
    kind: str                      # int float char boolean array record pointer
    width: int
    elem: "Type" = None
    size: int = 0
    fields: dict = None
    name: str = ""
    def expr(self):
        if self.kind == "array": return f"array({self.size}, {self.elem.expr()})"
        if self.kind == "record": return "record(" + ", ".join(f"{n}: {e.type.expr()}" for n, e in self.fields.items()) + ")"
        if self.kind == "pointer": return f"pointer({self.elem.expr()})"
        return "integer" if self.kind == "int" else self.kind
    def needs_alignment(self):
        t = self
        while t.kind == "array": t = t.elem
        return t.kind == "float"
INT, FLOAT, CHAR, BOOLEAN = Type("int",4), Type("float",8), Type("char",1), Type("boolean",1)
BASIC = {"int": INT, "float": FLOAT, "char": CHAR, "boolean": BOOLEAN}
@dataclass
class Entry:
    name: str
    type: Type
    offset: int
    scope: str
@dataclass
class Procedure:
    name: str
    params: list                   # [(name, Type)]
    result: Type = None
```

**src/output.py**

```
"""Output module: printing of quadruples."""
def format_quad(i, q, tables=None):
    op, a, b, r = q
    target = "_" if r is None else r
    if op == "goto": s = f"goto {target}"
    elif op.startswith("if"): s = f"if {a} {op[2:]} {b} goto {target}"
    elif op.startswith("unless"): s = f"ifnot {a} {op[6:]} {b} goto {target}"
    elif op == "jtable": s = f"goto {b}[{a}]   {b} = {(tables or {}).get(b) if len((tables or {}).get(b, [])) <= 8 else str(len(tables[b])) + ' entries'}"
    elif op == "=": s = f"{r} = {a}"
    elif op == "=[]": s = f"{r} = {a}[{b}]"
    elif op == "[]=": s = f"{r}[{b}] = {a}"
    elif op == "param": s = f"param {a}"
    elif op == "call": s = (f"{r} = " if r else "") + f"call {a}, {b}"
    elif op in ("inttofloat","uminus","not","&"): s = f"{r} = {op} {a}"
    else: s = f"{r} = {a} {op} {b}"
    return f"{i:>4}: {s}"
```

**src/emitter.py**

```
"""Emitter and backpatcher."""
from output import format_quad
class Emitter:
    # ------------------------------------------------ emitter and backpatcher
    def nextquad(self): return self.base + len(self.code)
    def emit(self, op, a1=None, a2=None, res=None):
        self.code.append([op, a1, a2, res]); return self.nextquad() - 1
    def newtemp(self, type):
        t = f"t{len(self.temps)+1}"; self.temps[t] = type; return t
    def backpatch(self, items, target, why):
        if not items: return
        if why == self.skip_patch: self.skip_patch = None; self.patch_log.append(("SKIPPED", why, list(items), target, None, None)); return
        before = self.listing()
        for i in items: self.code[i - self.base][3] = target
        self.patch_log.append(("patch", why, list(items), target, before, self.listing()))
```

**src/compiler.py**

```
"""VitalScript front end: recursive-descent parser with syntax-directed actions, emitter and backpatcher."""
from lexer import scan, CompileError
from symbols import *
from emitter import Emitter
from output import format_quad

CONSTANTS = {"SPO2": 2, "STATION": 1}
NEGATE = {"<":">=", "<=":">", ">":"<=", ">=":"<", "==":"!=", "!=":"=="}

class Value:
    def __init__(self, place, type): self.place, self.type = place, type
class Cond:
    def __init__(self, truelist, falselist): self.truelist, self.falselist = truelist, falselist

class Compiler(Emitter):
    def __init__(self, source, version="v2", align=False, numeric_bool=False, switch="seq", require_default=True,
                 arg_order="ltr", start=0, skip_patch=None, faulty_while=False, tail_pad=False):
        self.tokens, self.pos = scan(source), 0
        self.version, self.align, self.numeric, self.switch_kind = version, align, numeric_bool, switch
        self.require_default, self.arg_order, self.base = require_default, arg_order, start
        self.skip_patch, self.faulty_while, self.tail_pad = skip_patch, faulty_while, tail_pad
        self.reductions, self.queue_log = [], []
        self.code, self.temps, self.tables = [], {}, {}
        self.globals, self.records, self.procs = {}, {}, {}
        self.offset, self.padding = 0, 0
        self.breaks, self.cond_spans, self.decl_trace, self.patch_log, self.warnings = [], [], [], [], []
    # ------------------------------------------------ tokens
    def peek(self, k=0): return self.tokens[self.pos+k][1]
    def line(self): return self.tokens[self.pos][2]
    def take(self, expected=None):
        kind, text, line = self.tokens[self.pos]
        if expected and text != expected: raise CompileError(line, f"syntax error: expected '{expected}', found '{text}'")
        self.pos += 1; return text
    def name(self):
        if self.tokens[self.pos][0] != "id": raise CompileError(self.line(), f"syntax error: identifier expected, found '{self.peek()}'")
        return self.take()
    def error(self, message, line=None): raise CompileError(line or self.line(), message)
    def widen(self, v, to):
        if v.type == INT and to == FLOAT:
            t = self.newtemp(FLOAT); self.emit("inttofloat", v.place, None, t); return Value(t, FLOAT)
        return v
    def listing(self): return "\n".join(format_quad(self.base+i, q, self.tables) for i, q in enumerate(self.code))
    # ------------------------------------------------ declarations
    def declare(self, table, name, type, scope, line):
        if name in table or (scope == "global" and name in self.procs): self.error(f"duplicate declaration of '{name}'", line)
        if scope == "global": off = self.offset
        else: off = sum(e.type.width for e in table.values()) if not table else max(e.offset + e.type.width for e in table.values())
        if self.align and type.needs_alignment() and off % 8:
            pad = 8 - off % 8; self.decl_trace.append(f"align {name}: {pad} padding bytes"); off += pad; self.padding += pad
        table[name] = Entry(name, type, off, scope)
        self.decl_trace.append(f"enter({name}, {type.expr() if type.kind!='record' else type.name}, {off}) in {scope}; offset {off} -> {off+type.width}")
        if scope == "global": self.offset = off + type.width
    def base_type(self):
        word = self.take()
        if word in BASIC: t = BASIC[word]
        elif word in self.records: t = self.records[word]
        else: self.error(f"unknown type name '{word}'")
        while self.peek() == "*": self.take(); t = Type("pointer", 4, elem=t)
        self.decl_trace.append(f"T -> {word}: t = {t.name or t.expr()}, w = {t.width}")
        return t
    def dimensions(self, t):
        sizes = []
        while self.peek() == "[":
            self.take()
            if self.tokens[self.pos][0] != "inum": self.error("array size must be an integer constant")
            n = int(self.take()); self.take("]")
            if n <= 0: self.error("array size must be positive")
            sizes.append(n)
        for n in reversed(sizes): t = Type("array", n*t.width, elem=t, size=n)
        return t
    def declarators(self, base, table, scope):
        while True:
            line = self.line(); n = self.name()
            self.declare(table, n, self.dimensions(base), scope, line)
            if self.peek() != ",": break
            self.take()
        self.take(";")
    def record_decl(self):
        self.take("record"); line = self.line(); rname = self.name(); self.take("{")
        if rname in self.records: self.error(f"duplicate record type '{rname}'", line)
        fields = {}
        while self.peek() != "}": self.declarators(self.base_type(), fields, f"record {rname}")
        self.take("}"); self.take(";")
        if not fields: self.error(f"record '{rname}' has no fields", line)
        width = max(e.offset + e.type.width for e in fields.values())
        if self.tail_pad and width % 8 and any(e.type.needs_alignment() for e in fields.values()): width += 8 - width % 8
        self.records[rname] = Type("record", width, fields=fields, name=rname)
        self.decl_trace.append(f"record {rname}: width {width}")
    def proc_decl(self):
        self.take("proc"); result = None
        if self.peek(1) != "(": result = self.base_type()
        line = self.line(); pname = self.name(); self.take("("); params = []
        while self.peek() != ")":
            t = self.base_type(); n = self.name(); params.append((n, self.dimensions(t)))
            if self.peek() == ",": self.take()
        self.take(")"); self.take(";")
        if pname in self.procs or pname in self.globals: self.error(f"duplicate declaration of '{pname}'", line)
        self.procs[pname] = Procedure(pname, params, result)
        self.decl_trace.append(f"enter procedure {pname}({', '.join(t.expr() for _,t in params)}) -> {result.expr() if result else 'void'}")
    def starts_declaration(self):
        w = self.peek()
        return w in BASIC or w in ("record","proc") or w in self.records or (self.tokens[self.pos][0]=="id" and self.tokens[self.pos+1][0]=="id")
    # ------------------------------------------------ program
    def compile(self):
        while self.peek() != "<eof>" and self.starts_declaration():
            if self.peek() == "record": self.record_decl()
            elif self.peek() == "proc": self.proc_decl()
            else: self.declarators(self.base_type(), self.globals, "global")
        pending = []
        while self.peek() != "<eof>":
            self.backpatch(pending, self.nextquad(), "statement list"); pending = self.statement()
        self.backpatch(pending, self.nextquad(), "end of rule")
        return self
    # ------------------------------------------------ statements (each returns S.nextlist)
    def statement(self):
        w = self.peek()
        if w == "{":
            self.take(); pending = []
            while self.peek() != "}":
                self.backpatch(pending, self.nextquad(), "statement list"); pending = self.statement()
            self.take("}"); return pending
        if w == "if": return self.if_statement()
        if w == "while": return self.while_statement()
        if w == "for": return self.for_statement()
        if w == "switch": return self.switch_statement()
        if w == "break":
            line = self.line(); self.take(); self.take(";")
            if not self.breaks: self.error("break outside loop / switch", line)
            self.breaks[-1].append(self.emit("goto")); return []
        if w == ";": self.take(); return []
        if w == "call": self.take(); w = self.peek()
        if self.tokens[self.pos][0] == "id" and self.peek(1) == "(":
            self.call(self.take(), want_value=False); self.take(";"); return []
        self.assignment(); self.take(";"); return []
    def condition(self):
        start = self.nextquad(); c = self.to_cond(self.or_expr())
        self.cond_spans.append((start, self.nextquad())); return c
    def if_statement(self):
        self.take("if"); self.take("("); B = self.condition(); self.take(")")
        M1 = self.nextquad(); S1 = self.statement()
        if self.peek() != "else":
            self.backpatch(B.truelist, M1, "if true")
            return B.falselist + S1
        self.take("else")
        N = [self.emit("goto")]; M2 = self.nextquad(); S2 = self.statement()
        self.backpatch(B.truelist, M1, "if true"); self.backpatch(B.falselist, M2, "if false")
        return S1 + N + S2
    def while_statement(self):
        self.take("while"); M1 = self.nextquad(); self.take("("); B = self.condition(); self.take(")")
        M2 = self.nextquad(); self.breaks.append([]); S1 = self.statement(); broke = self.breaks.pop()
        if self.faulty_while:                       # the colleague's production of Task 5.5
            self.backpatch(B.truelist, M1, "while true"); self.backpatch(S1, M2, "while body")
            self.emit("goto", res=M1); return B.falselist
        self.backpatch(B.truelist, M2, "while true"); self.backpatch(S1, M1, "while body")
        self.emit("goto", res=M1)
        return B.falselist + broke
    def for_statement(self):
        self.take("for"); self.take("("); self.assignment(); self.take(";")
        M1 = self.nextquad(); B = self.condition(); self.take(";")
        M2 = self.nextquad(); self.assignment(); self.take(")"); self.emit("goto", res=M1)
        M3 = self.nextquad(); self.breaks.append([]); S1 = self.statement(); broke = self.breaks.pop()
        self.backpatch(B.truelist, M3, "for true"); self.backpatch(S1, M2, "for body"); self.emit("goto", res=M2)
        return B.falselist + broke
    def switch_statement(self):
        line = self.line(); self.take("switch"); self.take("("); E = self.value(self.or_expr()); self.take(")")
        if E.type != INT: self.error("switch selector must be int", line)
        t = self.newtemp(INT); self.emit("=", E.place, None, t)      # selector evaluated exactly once
        to_tests = [self.emit("goto")]
        self.take("{"); cases, default, falls = {}, None, []
        self.breaks.append([])
        while self.peek() != "}":
            cline = self.line()
            if self.peek() == "case":
                self.take(); sign = -1 if self.peek() == "-" else 1
                if sign < 0: self.take()
                v = sign*int(self.take()); self.take(":")
                if v in cases: self.error(f"duplicate case label {v}", cline)
                cases[v] = self.nextquad()
            else:
                self.take("default"); self.take(":")
                if default is not None: self.error("duplicate default label", cline)
                default = self.nextquad()
            pending = falls
            while self.peek() not in ("case","default","}"):
                self.backpatch(pending, self.nextquad(), "statement list"); pending = self.statement()
            falls = pending                        # fall through into the next label
        self.take("}"); exits = self.breaks.pop()
        if default is None:
            if self.require_default: self.error("switch has no default: an unexpected value would be silent", line)
            self.warnings.append(f"line {line}: switch has no default")
        exits += falls + [self.emit("goto")]
        self.backpatch(to_tests, self.nextquad(), "switch dispatch")
        self.dispatch(t, cases, default, exits)
        return exits
    def dispatch(self, t, cases, default, exits):
        def to_default():
            j = self.emit("goto", res=default)
            if default is None: exits.append(j)
        labels = sorted(cases)
        if self.switch_kind == "seq" or not labels:
            for v in cases: self.emit("if==", t, v, cases[v])
            to_default()
        elif self.switch_kind == "binary":
            def search(lo, hi):
                if lo > hi: to_default(); return
                mid = (lo+hi)//2; v = labels[mid]
                self.emit("if==", t, v, cases[v])
                if lo == hi: to_default(); return
                left = [self.emit("if<", t, v)]
                search(mid+1, hi)
                self.backpatch(left, self.nextquad(), "binary left"); search(lo, mid-1)
            search(0, len(labels)-1)
        else:
            low, high = labels[0], labels[-1]; u = self.newtemp(INT); self.emit("-", t, low, u)
            out = [self.emit("if<", u, 0), self.emit("if>", u, high-low)]
            tname = f"jt{len(self.tables)+1}"
            self.tables[tname] = [cases.get(low+k, default) for k in range(high-low+1)]
            self.emit("jtable", u, tname)
            self.backpatch(out, self.nextquad(), "range check"); to_default()
            if default is None:                    # holes in the table leave the switch
                hole = self.nextquad()-1
                self.tables[tname] = [hole if x is None else x for x in self.tables[tname]]
    # ------------------------------------------------ assignment
    def lvalue(self):
        """returns (kind, base, offset_place, type)"""
        line = self.line(); n = self.name()
        if n not in self.globals: self.error(f"undeclared identifier '{n}'", line)
        e = self.globals[n]; t = e.type
        if self.peek() == "[":
            index, dims = None, t
            while self.peek() == "[":
                self.take()
                if dims.kind != "array": self.error(f"'{n}' has too many subscripts", line)
                E = self.value(self.or_expr()); self.take("]")
                if E.type != INT: self.error("array subscript must be int", line)
                if index is None: index = E.place
                else:
                    a = self.newtemp(INT); self.emit("*", index, dims.size, a)
                    b = self.newtemp(INT); self.emit("+", a, E.place, b); index = b
                dims = dims.elem
            if dims.kind == "array": self.error(f"'{n}' needs more subscripts", line)
            off = self.newtemp(INT); self.emit("*", index, dims.width, off)
            return "indexed", n, off, dims
        if self.peek() == ".":
            self.take(); f = self.name()
            if t.kind != "record": self.error(f"'{n}' is not a record", line)
            if f not in t.fields: self.error(f"record has no field '{f}'", line)
            return "indexed", n, t.fields[f].offset, t.fields[f].type
        if t.kind in ("array","record"): self.error(f"'{n}' cannot be used without a subscript or field", line)
        return "simple", n, None, t
    def assignment(self):
        line = self.line(); kind, base, off, type = self.lvalue(); self.take("=")
        E = self.value(self.or_expr())
        if type == INT and E.type == FLOAT: self.error("type error: float assigned to int", line)
        E = self.widen(E, type)
        if kind == "simple": self.emit("=", E.place, None, base)
        else: self.emit("[]=", E.place, off, base)
    # ------------------------------------------------ expressions
    def value(self, x):
        if isinstance(x, Cond): self.error("boolean expression used where a value is required")
        return x
    def to_cond(self, x):
        if isinstance(x, Cond): return x
        if x.type != BOOLEAN: self.error("condition must be boolean")
        return Cond([self.emit("if!=", x.place, 0)], [self.emit("goto")])
    def note(self, production, b): self.reductions.append(f"{production:<30} truelist={b.truelist} falselist={b.falselist}")
    def or_expr(self):
        x = self.and_expr()
        while self.peek() == "or":
            self.take()
            if self.numeric:
                y = self.and_expr(); t = self.newtemp(BOOLEAN); self.emit("or", x.place, y.place, t); x = Value(t, BOOLEAN); continue
            B1 = self.to_cond(x); M = self.nextquad(); B2 = self.to_cond(self.and_expr())
            self.backpatch(B1.falselist, M, "or: B1 false"); x = Cond(B1.truelist + B2.truelist, B2.falselist)
            self.note(f"B -> B1 or M B2   (M.quad={M})", x)
        return x
    def and_expr(self):
        x = self.not_expr()
        while self.peek() == "and":
            self.take()
            if self.numeric:
                y = self.not_expr(); t = self.newtemp(BOOLEAN); self.emit("and", x.place, y.place, t); x = Value(t, BOOLEAN); continue
            B1 = self.to_cond(x); M = self.nextquad(); B2 = self.to_cond(self.not_expr())
            self.backpatch(B1.truelist, M, "and: B1 true"); x = Cond(B2.truelist, B1.falselist + B2.falselist)
            self.note(f"B -> B1 and M B2  (M.quad={M})", x)
        return x
    def not_expr(self):
        if self.peek() != "not": return self.relation()
        self.take(); x = self.not_expr()
        if self.numeric:
            t = self.newtemp(BOOLEAN); self.emit("not", x.place, None, t); return Value(t, BOOLEAN)
        B = self.to_cond(x); r = Cond(B.falselist, B.truelist); self.note("B -> not B1", r); return r
    def relation(self):
        x = self.sum_expr()
        if self.peek() not in NEGATE: return x
        op = self.take(); x = self.value(x); y = self.value(self.sum_expr())
        common = FLOAT if FLOAT in (x.type, y.type) else INT
        x, y = self.widen(x, common), self.widen(y, common)
        if self.numeric:
            t = self.newtemp(BOOLEAN); self.emit(op, x.place, y.place, t); return Value(t, BOOLEAN)
        r = Cond([self.emit("if"+op, x.place, y.place)], [self.emit("goto")]); self.note(f"B -> E1 {op} E2", r); return r
    def arithmetic(self, op, x, y):
        x, y = self.value(x), self.value(y)
        if x.type == BOOLEAN or y.type == BOOLEAN: self.error("boolean used in arithmetic")
        if op == "%":
            if (x.type, y.type) != (INT, INT): self.error("'%' is defined only on int")
            common = INT
        elif op == "/" and self.version == "v2": common = FLOAT          # CR-17
        else: common = FLOAT if FLOAT in (x.type, y.type) else INT
        x, y = self.widen(x, common), self.widen(y, common)
        t = self.newtemp(common); self.emit(op, x.place, y.place, t); return Value(t, common)
    def sum_expr(self):
        x = self.term()
        while self.peek() in ("+","-"):
            op = self.take(); x = self.arithmetic(op, x, self.term())
        return x
    def term(self):
        x = self.unary()
        while self.peek() in ("*","/","%"):
            op = self.take(); x = self.arithmetic(op, x, self.unary())
        return x
    def unary(self):
        if self.peek() == "-":
            self.take(); x = self.value(self.unary()); t = self.newtemp(x.type); self.emit("uminus", x.place, None, t); return Value(t, x.type)
        return self.primary()
    def primary(self):
        kind, text, line = self.tokens[self.pos]
        if text == "(":
            self.take(); x = self.or_expr(); self.take(")"); return x
        if kind == "inum": self.take(); return Value(int(text), INT)
        if kind == "fnum": self.take(); return Value(float(text), FLOAT)
        if text in ("true","false"):
            self.take()
            if self.numeric: return Value(1 if text == "true" else 0, BOOLEAN)
            j = [self.emit("goto")]; return Cond(j, []) if text == "true" else Cond([], j)
        if kind != "id": self.error(f"syntax error: operand expected, found '{text}'")
        if self.peek(1) == "(": return self.call(self.take(), want_value=True)
        if text in CONSTANTS and text not in self.globals: self.take(); return Value(CONSTANTS[text], INT)
        k, base, off, type = self.lvalue()
        if k == "simple": return Value(base, type)
        t = self.newtemp(type); self.emit("=[]", base, off, t); return Value(t, type)
    # ------------------------------------------------ procedure calls
    def call(self, pname, want_value):
        line = self.line()
        if pname not in self.procs: self.error(f"undeclared procedure '{pname}'", line)
        proc = self.procs[pname]; self.take("("); queue, chunks = [], []
        while self.peek() != ")":
            start = len(self.code); n = self.peek()
            if n in self.globals and self.globals[n].type.kind == "array" and self.peek(1) in (",", ")"):
                self.take(); t = self.newtemp(Type("pointer",4,elem=self.globals[n].type.elem)); self.emit("&", n, None, t)
                queue.append(Value(t, self.globals[n].type))
            else: queue.append(self.value(self.or_expr()))
            chunks.append(self.code[start:]); self.queue_log.append(f"{pname}: queue <- {queue[-1].place}   [{', '.join(str(a.place) for a in queue)}]")
            if self.peek() == ",": self.take()
        self.take(")")
        if len(queue) != len(proc.params):
            self.error(f"wrong number of arguments to '{pname}' ({len(queue)} instead of {len(proc.params)})", line)
        for i, ((_, ptype), arg) in enumerate(zip(proc.params, queue)):
            if ptype.kind == "array":
                if arg.type.kind != "array" or arg.type.expr() != ptype.expr(): self.error(f"argument {i+1} of '{pname}' must be {ptype.expr()}", line)
            elif ptype == INT and arg.type != INT: self.error(f"argument {i+1} of '{pname}' must be int", line)
        if self.arg_order == "rtl" and chunks:     # evaluate the last argument first (no jumps inside values)
            total = sum(len(c) for c in chunks)
            if total: self.code[-total:] = [q for c in reversed(chunks) for q in c]
        for i, ((_, ptype), arg) in enumerate(zip(proc.params, queue)):
            if ptype == FLOAT: queue[i] = self.widen(arg, FLOAT)
        for arg in queue: self.emit("param", arg.place)
        if want_value:
            if proc.result is None: self.error(f"'{pname}' returns no value", line)
            t = self.newtemp(proc.result); self.emit("call", pname, len(queue), t); return Value(t, proc.result)
        self.emit("call", pname, len(queue))
```

**src/checker.py**

```
"""Jump-consistency checker (Task 5.3)."""
def jumps(code, tables):
    for i, (op, a, b, r) in enumerate(code):
        if op == "goto" or op.startswith(("if","unless")): yield i, r
        elif op == "jtable":
            for t in tables[b]: yield i, t
def check(c):
    problems = []
    for i, target in jumps(c.code, c.tables):
        src = c.base + i
        if target is None: problems.append(f"{src}: unresolved jump target '_'")
        elif not c.base <= target <= c.base + len(c.code): problems.append(f"{src}: target {target} out of range")
        else:
            for lo, hi in c.cond_spans:
                if lo < target < hi and not lo <= src < hi:
                    problems.append(f"{src}: jumps into the middle of the condition {lo}..{hi-1}")
    return problems
```

**src/optimiser.py**

```
"""Two control-flow optimisations (Task 8.4). Works on a compiler with base 0."""
from compiler import NEGATE
def is_jump(op): return op == "goto" or op.startswith(("if","unless"))
def targets(code, tables):
    s = {q[3] for q in code if is_jump(q[0])}
    for t in tables.values(): s |= set(t)
    return s
def compact(code, tables, keep):
    new_index, n = {}, 0
    for i in range(len(code)+1):
        new_index[i] = n
        if i < len(code) and keep[i]: n += 1
    for q in code:
        if is_jump(q[0]): q[3] = new_index[q[3]]
    for name in tables: tables[name] = [new_index[t] for t in tables[name]]
    return [q for i, q in enumerate(code) if keep[i]]
def thread_and_prune(code, tables):
    """1. jump-to-jump elimination, 2. removal of unreachable code and jumps to the next instruction."""
    def final(t):
        seen = set()
        while t < len(code) and code[t][0] == "goto" and t not in seen: seen.add(t); t = code[t][3]
        return t
    for q in code:
        if is_jump(q[0]): q[3] = final(q[3])
    for n in tables: tables[n] = [final(t) for t in tables[n]]
    reach, work = set(), [0]
    while work:
        i = work.pop()
        if i >= len(code) or i in reach: continue
        reach.add(i); op, a, b, r = code[i]
        if op == "goto": work.append(r); continue
        if op == "jtable": work += tables[b]; continue
        if is_jump(op): work.append(r)
        work.append(i+1)
    code = compact(code, tables, [i in reach for i in range(len(code))])
    return compact(code, tables, [not (q[0] == "goto" and q[3] == i+1) for i, q in enumerate(code)])
def invert_branches(code, tables):
    """'if c goto n+2; goto L' becomes 'ifnot c goto L' (safe: MedVM has no NaN)."""
    keep, used = [True]*len(code), targets(code, tables)
    for i in range(len(code)-1):
        op, a, b, r = code[i]
        if op.startswith("if") and r == i+2 and code[i+1][0] == "goto" and i+1 not in used:
            code[i] = ["if"+NEGATE[op[2:]], a, b, code[i+1][3]]; keep[i+1] = False
    return compact(code, tables, keep)
```

**src/medvm.py**

```
"""MedVM: executes the quadruples of one monitoring cycle."""
class Halt(Exception): pass
COMPARE = {"<":lambda a,b:a<b, "<=":lambda a,b:a<=b, ">":lambda a,b:a>b, ">=":lambda a,b:a>=b, "==":lambda a,b:a==b, "!=":lambda a,b:a!=b}
def run(c, state, fifo=(), limit=20000):
    """state: {name: value} or {(name, byte_offset): value}. Returns a result dictionary."""
    memory, queue, params, actions, logged = dict(state), list(fifo), [], [], []
    pc, count, status, taken = 0, 0, "ok", []
    def val(x):
        if not isinstance(x, str): return x
        return memory.get(x, 0.0 if getattr(c.temps.get(x) or (c.globals[x].type if x in c.globals else None), "kind", "") == "float" else 0)
    def divide(a, b, rem=False):
        if b == 0: raise Halt("division by zero")
        if isinstance(a, int) and isinstance(b, int):
            q = abs(a)//abs(b) * (1 if (a >= 0) == (b > 0) else -1)
            return a - b*q if rem else q
        return a / b
    try:
        while pc < len(c.code):
            if count >= limit: status = "DID NOT TERMINATE"; break
            op, a, b, r = c.code[pc]; taken.append(pc); pc += 1; count += 1
            if op == "goto": pc = r - c.base
            elif op.startswith("if"):
                if COMPARE[op[2:]](val(a), val(b)): pc = r - c.base
            elif op.startswith("unless"):
                if not COMPARE[op[6:]](val(a), val(b)): pc = r - c.base
            elif op == "jtable": pc = c.tables[b][val(a)] - c.base
            elif op == "=": memory[r] = val(a)
            elif op == "inttofloat": memory[r] = float(val(a))
            elif op == "uminus": memory[r] = -val(a)
            elif op == "+": memory[r] = val(a) + val(b)
            elif op == "-": memory[r] = val(a) - val(b)
            elif op == "*": memory[r] = val(a) * val(b)
            elif op == "/": memory[r] = divide(val(a), val(b))
            elif op == "%": memory[r] = divide(val(a), val(b), True)
            elif op in COMPARE: memory[r] = int(COMPARE[op](val(a), val(b)))
            elif op == "and": memory[r] = int(bool(val(a)) and bool(val(b)))
            elif op == "or": memory[r] = int(bool(val(a)) or bool(val(b)))
            elif op == "not": memory[r] = int(not val(a))
            elif op == "=[]": memory[r] = memory.get((a, val(b)), 0)
            elif op == "[]=": memory[(r, val(b))] = val(a)
            elif op == "&": memory[r] = ("&", a)
            elif op == "param": params.append(val(a))
            elif op == "call":
                args = params[-b:] if b else []; del params[len(params)-b:]
                if a == "read":
                    if not queue: raise Halt("sensor FIFO empty")
                    memory[r] = float(queue.pop(0))
                elif a == "oncall": memory[r] = 100 + args[0]
                elif a == "log2": logged.append(tuple(args))
                elif a == "notify": actions.append(f"notify({args[0]},{args[1]})")
                elif a == "page": actions.append(f"page({args[0]},{args[1]})")
    except Halt as h: status = f"HALT: {h}"
    return dict(status=status, count=count, actions=actions, consumed=len(fifo)-len(queue), left=queue, memory=memory, logged=logged, path=taken)
```

**src/testcases.py**

```
"""Runtime cases TC-01..TC-12 and compile-time cases TC-E1..TC-E6.
Expected values for TC-07..TC-12 were derived by hand before the first interpreter run."""
from pathlib import Path
REFERENCE = (Path(__file__).parent / "reference.vs").read_text()
N2 = "notify(1,2)"; N1 = "notify(1,1)"; P2 = "page(107,2)"; P3 = "page(107,3)"
# id: hr, head, sbp, dbp, temp, age, fifo, then expected valid, avgHr, map, level, consumed, actions
CASES = {
 "TC-01": ([78]*8,0,120,80,36.8,45,[97,97],        8,78.0,93.333,0,2,[]),
 "TC-02": ([95]*8,0,100,70,37.0,50,[96,96],        8,95.0,80.0,2,2,[N2,P2]),
 "TC-03": ([88]*8,0,0,0,37.0,60,[95,95],           8,88.0,0.0,3,2,[P3]),
 "TC-04": ([80,82,-1,85,84,83,86,90],0,110,75,37.2,40,[88,99], 2,81.0,86.667,1,1,[N1]),
 "TC-05": ([130,130,131,131,131,131,131,131],0,150,90,37.0,35,[95,95], 8,130.75,110.0,3,2,[P3]),
 "TC-06": ([120]*8,0,80,40,39.0,10,[93,91],        8,120.0,53.333,3,2,[P3]),
 "TC-07": ([70,72,-1,140,142,138,141,139],3,118,78,37.1,52,[94,94], 7,120.286,91.333,0,2,[]),
 "TC-08": ([-1]+[90]*7,0,120,80,37.0,30,[96,96],   0,0.0,93.333,0,2,[]),
 "TC-09": ([85]*8,0,125,82,38.6,66,[90.0,91.0],    8,85.0,96.333,1,2,[N1]),
 "TC-10": ([85]*8,0,125,82,40.0,66,[89.9,80.0],    8,85.0,96.333,1,1,[N1]),
 "TC-11": ([90]*8,0,100,70,37.0,44,[97,97],        8,90.0,80.0,0,2,[]),
 "TC-12": ([100]*8,0,92,50,37.0,18,[96,96],        8,100.0,64.0,3,2,[P3]),
}
def state(tc):
    hr, head, sbp, dbp, temp, age = CASES[tc][:6]
    s = {("hr", 4*i): v for i, v in enumerate(hr)}
    s.update({"head":head, "sbp":sbp, "dbp":dbp, "temp":temp, ("p",0):1, ("p",4):age, ("p",16):7})
    return s, CASES[tc][6]
def lines(): return REFERENCE.split("\n")
def modified(number, new):
    l = lines(); l[number-1] = new; return "\n".join(l)
def error_cases():
    l = lines()
    e2 = list(l); e2.insert(35, "  case 2: break;")
    e3 = list(l); e3[20] = "  if (hr[(head + i) % 8] < 0) ;"; e3[24] = "}  break;"
    return {
     "TC-E1": (modified(22, l[21].replace("sum = sum +", "sum = sums +")), "undeclared identifier"),
     "TC-E2": ("\n".join(e2), "duplicate case label"),
     "TC-E3": ("\n".join(e3), "break outside loop / switch"),
     "TC-E4": (modified(36, "  case 3: page(oncall(p.bed)); break;"), "wrong number of arguments"),
     "TC-E5": (modified(31, l[30].replace("p.age", "p.height")), "no field 'height'"),
     "TC-E6": (modified(19, "level = 2.5; sum = 0; valid = 0; i = 0;"), "float assigned to int"),
    }
```

**src/suite.py**

```
from compiler import Compiler
import medvm
from testcases import *
def run_case(c, tc):
    s, fifo = state(tc); return medvm.run(c, s, fifo)
def verdict(r, tc):
    valid, avg, mp, level, consumed, actions = CASES[tc][7:]
    m = r["memory"]
    return (r["status"] == "ok" and m.get("valid") == valid and abs(m.get("avgHr",0)-avg) < .001 and abs(m.get("map",0)-mp) < .001
            and m.get("level") == level and r["consumed"] == consumed and r["actions"] == actions)
def table(c, title=""):
    out = [title, f"{'TC':<7}{'expected level/samples/actions':<40}{'actual level/samples/actions':<40}{'shock':<7}{'instr':<6}result"]
    passed = 0
    for tc in CASES:
        r = run_case(c, tc); m = r["memory"]; e = CASES[tc]
        sbp = m["sbp"]; shock = "-" if sbp == 0 else f"{m[('hr', 4*((m['head']+7)%8))]/sbp:.3f}"
        ok = verdict(r, tc); passed += ok
        act = f"{m.get('level')}/{r['consumed']}/{';'.join(r['actions']) or 'none'}" if r["status"]=="ok" else r["status"]
        out.append(f"{tc:<7}{f'{e[10]}/{e[11]}/' + (';'.join(e[12]) or 'none'):<40}{act:<40}{shock:<7}{r['count']:<6}{'PASS' if ok else 'FAIL'}")
    out.append(f"{passed}/{len(CASES)} passed")
    return "\n".join(out)
```

**src/triples.py**

```
"""quadruples -> triples"""
def triples(code):
    where, out = {}, []
    ref = lambda x: f"({where[x]})" if x in where else x
    for op,a,b,r in code:
        if op == "=": out.append([op, r, ref(a)])
        else: where[r] = len(out); out.append([op, ref(a), ref(b) if b is not None else None])
    return out
```

**src/reference.vs**

```
// ---------------- declarations ----------------
record Patient { int id; int age; float weight; int bed; };
Patient p;
int hr[8]; // ring buffer: last 8 HR samples (bpm)
int head; // index of the OLDEST sample in hr
int sbp, dbp; // mmHg; sbp = 0 means cuff disconnected
float temp, spo2;
float avgHr, shock, map;
int i, sum, valid, level;
float ecg[3][250]; // 3 ECG leads x 250 samples

proc float average(int a[8], int k);
proc int oncall(int bed);
proc notify(int station, int lvl);
proc page(int doctor, int lvl);
proc float read(int sensor); // removes next sample from the sensor FIFO

// ---------------- rule body -------------------
level = 0; sum = 0; valid = 0; i = 0;
while (i < 8) {
  if (hr[(head + i) % 8] < 0) break; // lead-off: stop scanning
  sum = sum + hr[(head + i) % 8];
  valid = valid + 1;
  i = i + 1;
}
if (valid != 0) avgHr = sum / valid; else avgHr = 0;
map = dbp + (sbp - dbp) / 3;
if (sbp != 0 and hr[(head + 7) % 8] / sbp > 0.9) level = 2; // shock index
spo2 = read(SPO2);
if (spo2 < 90.0 or read(SPO2) < 92.0 and temp > 38.5) level = level + 1;
if ((map < 65.0 or avgHr > 130.0) and not (p.age < 18)) level = 3;
switch (level) {
  case 0: break;
  case 1: notify(STATION, 1); break;
  case 2: notify(STATION, 2); // intended fall-through
  case 3: page(oncall(p.bed), level); break;
  default: notify(STATION, 9); // an unexpected level must never be silent
}
```

