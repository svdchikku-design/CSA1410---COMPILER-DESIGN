---
title: "Assignment 3 (CO3): Syntax-Directed Translation"
subtitle: "Compiler Design, Unit III · SIMATS Engineering"
---


|Field|Entry|
|---|---|
|Student name|Saai Vardhan D|
|Register number|192525205|
|Programme|B.Tech AIML|
|Nature|Individual work|
|Duration / marks|1 week / 50|

All trees, graphs, tables and timings come from the Python programs in Task01 to Task07 (listings in Appendix A, output in Appendix B).

# Q1. Synthesized attributes and the annotated parse tree

## SDD

An SDD attaches semantic rules to grammar productions; the grammar with these rules (without side effects) is an attribute grammar.

|Production|val rule|height rule|
|---|---|---|
|E → E1 + T|E.val = E1.val + T.val|max(E1.h, T.h) + 1|
|E → E1 - T|E.val = E1.val - T.val|max(E1.h, T.h) + 1|
|E → T|E.val = T.val|T.h + 1|
|T → T1 \* F|T.val = T1.val \* F.val|max(T1.h, F.h) + 1|
|T → T1 / F|T.val = T1.val / F.val (integer)|max(T1.h, F.h) + 1|
|T → F|T.val = F.val|F.h + 1|
|F → ( E )|F.val = E.val|E.h + 1|
|F → digit|F.val = digit.lexval|0|

## Annotated parse tree for 3 * (4 + 5) - 6 / 2

Root value 24, height 7, 27 nodes.

![](Task01/outputs/tree.png){width=5.2in}

**Why every attribute is synthesized.** Each rule defines an attribute of the head using only attributes of its body (its children). No rule defines an attribute of a body symbol.

**Order.** A node can be evaluated only after all its children, so the order is post-order: left to right, bottom-up. This is forced because every dependency edge runs from child to parent. Siblings are independent, so their relative order is free, but a parent can never come first.

**S-attributed proof.** An SDD is S-attributed if every attribute is synthesized. All 16 rules above (8 for val, 8 for height) define an attribute of the head, so it is S-attributed and can be evaluated during an LR parse at each reduction.

## Experimental validation

```
VALIDATION (hand value worked before running)
expression       hand    program  height  tree nodes  val evals  result
7                7       7        2       4           3          PASS  
1+2*3            7       7        3       13          8          PASS  
(1+2)*3          9       9        7       18          11         PASS  
9-4-2            3       3        4       14          9          PASS  
8/4/2            1       1        4       12          7          PASS  
2*(3+4)-5        9       9        7       23          14         PASS  
((2+3)*(4-1))/5  3       3        11      37          22         PASS  
6/2+3*4-1        14      14       5       22          13         PASS  
3*(4+5)-6/2      24      24       7       27          16         PASS  
1+               reject  reject   -       -           -          PASS  
(3+4             reject  reject   -       -           -          PASS  
2a               reject  reject   -       -           -          PASS  
```

The program agrees with the hand values, and all three invalid inputs are rejected. With n operands in a flat chain there are 2n-1 tokens, 5n-1 tree nodes and 3n val evaluations, so all grow linearly. Parentheses and extra unit productions add nodes beyond the flat-chain count. Val evaluations are fewer than nodes because operators and brackets have no val.

## Height: left- versus right-recursive

Right-recursive form: `E → T X`, `X → + T X | - T X | ε`, `T → F Y`, `Y → * F Y | / F Y | ε`. Here val needs an inherited attribute (`X.inh`) to carry the left operand, so this version is not S-attributed; height is still synthesized.

```
CHAIN 1+1+...  : growth with number of terms n
n   tokens  L height  L nodes  L evals  R height  R nodes
1   1       2         4        3        3         6      
2   3       3         9        6        4         12     
3   5       4         14       9        5         18     
4   7       5         19       12       6         24     
5   9       6         24       15       7         30     
6   11      7         29       18       8         36     
8   15      9         39       24       10        48     
10  19      11        49       30       12        60     
20  39      21        99       60       22        120    
40  79      41        199      120      42        240    
```


```
LEFT vs RIGHT recursive grammar, same expressions
expression   value L/R  height L/R  nodes L/R
7            7/7        2/3         4/6      
1+2*3        7/7        3/5         13/16    
(1+2)*3      9/9        7/7         18/23    
9-4-2        3/3        4/5         14/18    
8/4/2        1/1        4/5         12/14    
2*(3+4)-5    9/9        7/8         23/29    
3*(4+5)-6/2  24/24      7/8         27/33    
```


![](Task01/outputs/height.png){width=6in}

**Trend.** For a chain of n terms the left-recursive height is n+1 and the right-recursive height is n+2: both linear. The right-recursive tree has 6n nodes against 5n-1, because of the X, Y and ε nodes. The left tree leans left and the right tree leans right.

# Q2. Inherited attributes in declarations

## SDD

|Production|Semantic rule|
|---|---|
|D → T L|L.in = T.type|
|T → int|T.type = integer|
|T → float|T.type = real|
|L → L1 , id|L1.in = L.in; addType(id.entry, L.in)|
|L → id|addType(id.entry, L.in)|

## Annotated tree and symbol table for float a, b, c

![](Task02/outputs/decl_tree.png){width=4.8in}


```
actions: addType(a,real); addType(b,real); addType(c,real)
symbol table: {'a': 'real', 'b': 'real', 'c': 'real'}
```

## Analysis

**Why L.in cannot be synthesized.** The type comes from T, which is a sibling of L. L's children contain only identifiers, commas and another L, none of which knows the type.

**Information flow** (red arrows): sibling to sibling (T to L), then parent to child down the list, then into each identifier.

![](Task02/outputs/flow.png){width=4.8in}

**Evaluation order:** T.type first, then L.in from the top of the list downward, and each addType after its L.in.

**Left-recursive L** (`L → L , id`): in flows down the left spine. **Right-recursive L** (`L → id R`, `R → , id R | ε`): in flows down the right spine, and names are met in source order during a top-down parse.

```
RIGHT-RECURSIVE  D -> T L ; L -> id R ; R -> , id R | ε   (float a, b, c)
D
|- T  [type=real]
|  `- float
`- L  [in=real]
   |- id(a)  [entry=added]
   `- R  [in=real]
      |- ,
      |- id(b)  [entry=added]
      `- R  [in=real]
         |- ,
         |- id(c)  [entry=added]
         `- R  [in=real]
symbol table: {'a': 'real', 'b': 'real', 'c': 'real'}
```

## Test cases

```
TEST CASES
  int x , y          table={'x': 'integer', 'y': 'integer'} errors=[]
  float a , b        table={'a': 'real', 'b': 'real'} errors=[]
  int a , a          table={'a': 'integer'} errors=["error: 'a' redeclared"]
  float p , p , q    table={'p': 'real', 'q': 'real'} errors=["error: 'p' redeclared"]
  int m              table={'m': 'integer'} errors=[]
  float , a          rejected: ERROR at token 2 ','
  int a b            rejected: ERROR at token 3 'id'
```

## Synthesized versus inherited

|Point|Synthesized|Inherited|
|---|---|---|
|Direction|children → parent|parent or sibling → node|
|Example|T.type|L.in|
|Natural evaluation|post-order / LR reduction|top-down, left to right|
|Use it for|values, code, tree pointers|context: types, labels|

**Same information either way.** Instead of passing the type down, L could synthesize a list of names and `D → T L` could call addType for each. This stays S-attributed and suits LR parsing, but must store the list and reports duplicates later.

**Using an uncomputed attribute.** The dependent node cannot be evaluated; the program stops instead of guessing:

```
ACTION RUN BEFORE L.in IS COMPUTED
  evaluation fails: attribute in has no value (the rule L.in = T.type was removed)
```

**Semantic errors.** addType looks the name up first: already present means duplicate declaration. A later lookup that finds nothing means undeclared use.

```
UNDECLARED USE
  lookup(x) -> integer
  lookup(z) -> error: undeclared identifier
```

**Integrated design question.** With `int a, float b;` each variable carries its own type: `D → V | D , V`, `V → T id { addType(id.entry, T.type) }`. T.type (synthesized) is enough and the inherited L.in is no longer needed, because the type is a child of the same node as the name.

# Q3. Dependency graphs and evaluation order

The graph has one node per attribute instance and an edge b → a when a is computed from b. The generic evaluator (`engine.py`) builds it from the rules, sorts it with Kahn's algorithm and evaluates in that order.

## float a, b

![](Task03/outputs/dep_decl.png){width=4.2in}

## 2 + 3 * 4

![](Task03/outputs/dep_expr.png){width=4.2in}

Numbers in brackets give evaluation order A.

## Orders and results

```
DEPENDENCY GRAPH  float a, b: 7 attribute instances, 6 edges
  edges: T.type→L1.in, L1.in→L2.in, id2(b).lexval→id2(b).entry, L1.in→id2(b).entry, id1(a).lexval→id1(a).entry, L2.in→id1(a).entry
  order A: T.type , L1.in , L2.in , id1(a).lexval , id1(a).entry , id2(b).lexval , id2(b).entry
  order B: id2(b).lexval , id1(a).lexval , T.type , L1.in , id2(b).entry , L2.in , id1(a).entry
  valid orders: 66
  distinct symbol tables over all orders: 1 {(('a', 'real'), ('b', 'real'))}

DEPENDENCY GRAPH  2+3*4: 11 attribute instances, 10 edges
  edges: E2.val→E1.val, T2.val→E1.val, T1.val→E2.val, F1.val→T1.val, digit1(2).lexval→F1.val, T3.val→T2.val, F3.val→T2.val, F2.val→T3.val, digit2(3).lexval→F2.val, digit3(4).lexval→F3.val
  order A: digit1(2).lexval , F1.val , T1.val , E2.val , digit2(3).lexval , F2.val , T3.val , digit3(4).lexval , F3.val , T2.val , E1.val
  order B: digit3(4).lexval , F3.val , digit2(3).lexval , F2.val , T3.val , T2.val , digit1(2).lexval , F1.val , T1.val , E2.val , E1.val
  valid orders enumerated (cap 2000): 2000; root value over 200 of them: {14}
```

Different valid orders give the same result because they differ only in the order of attributes with no path between them; each attribute still reads the same inputs.

**Cycles.** If attributes depend on each other in a circle, none can be computed first, so the SDD is ill-defined. Kahn's algorithm detects this: it finishes with fewer nodes ordered than the graph contains.

```
CYCLIC SDD:  A -> B   A.s = B.i ;  B.i = A.s + 1
   cycle detected in dependency graph
```

## Classes of SDDs

- **S-attributed:** all attributes are synthesized.
- **L-attributed:** each attribute is synthesized, or is inherited by Xj in A → X1…Xn and depends only on (a) inherited attributes of A, (b) attributes of X1…Xj-1 to its left, and (c) attributes of Xj itself without forming a cycle.

|SDD|Class|Reason|Evaluation|
|---|---|---|---|
|Q1 expressions|S-attributed (so also L)|only val and height, from children|post-order|
|Q2 declarations|L-attributed, not S|L.in comes from left sibling T and parent L|depth-first, left to right|
|A → B C { B.i = C.s }|not L-attributed|B uses its right sibling|general topological sort|

The Q2 SDD is the example that is L-attributed but not S-attributed.

**Why restrict to L-attributed?** It guarantees an evaluation order (no cycle check for each input) that matches a left-to-right parse, so attributes can be computed during parsing without storing the whole tree or graph. General attribute grammars are more expressive but may need the full tree, several passes and cycle checks.

# Q4. Syntax-directed translation schemes

An **SDD** states what each attribute equals. An **SDT scheme** places program actions inside productions, which also fixes when they run.

## SDD to postfix SDT

|SDD rule|Postfix SDT|
|---|---|
|E.code = E1.code ∥ T.code ∥ '+'|E → E + T { print '+' }|
|E.code = E1.code ∥ T.code ∥ '-'|E → E - T { print '-' }|
|T.code = T1.code ∥ F.code ∥ '\*'|T → T \* F { print '\*' }|
|T.code = T1.code ∥ F.code ∥ '/'|T → T / F { print '/' }|
|E.code = T.code, T.code = F.code, F.code = E.code|(no action)|
|F.code = id.lexeme|F → id { print id }|

**Placement.** The operator action is last, so both operands have already printed. The id action is at the leaf, so operands keep their source order.

## Execution at reduce time

In an LR parse each end-of-production action runs when that production is reduced.

```
ACTION SEQUENCE for a + b * (c - d)
  reduce F → id       { print a }    output: a
  reduce T → F        (no output)    output: a
  reduce E → T        (no output)    output: a
  reduce F → id       { print b }    output: a b
  reduce T → F        (no output)    output: a b
  reduce F → id       { print c }    output: a b c
  reduce T → F        (no output)    output: a b c
  reduce E → T        (no output)    output: a b c
  reduce F → id       { print d }    output: a b c d
  reduce T → F        (no output)    output: a b c d
  reduce E → E - T    { print - }    output: a b c d -
  reduce F → ( E )    (no output)    output: a b c d -
  reduce T → T * F    { print * }    output: a b c d - *
  reduce E → E + T    { print + }    output: a b c d - * +
```

## Parse tree with action nodes

```
PARSE TREE WITH ACTION NODES for a + b * (c - d)  (#k = execution order)
E
|- E
|  `- T
|     `- F
|        |- id(a)
|        `- {print a} #1
|- +
|- T
|  |- T
|  |  `- F
|  |     |- id(b)
|  |     `- {print b} #2
|  |- *
|  |- F
|  |  |- (
|  |  |- E
|  |  |  |- E
|  |  |  |  `- T
|  |  |  |     `- F
|  |  |  |        |- id(c)
|  |  |  |        `- {print c} #3
|  |  |  |- -
|  |  |  |- T
|  |  |  |  `- F
|  |  |  |     |- id(d)
|  |  |  |     `- {print d} #4
|  |  |  `- {print -} #5
|  |  `- )
|  `- {print *} #6
`- {print +} #7
```

## Verification (precedence, associativity, parentheses)

```
VERIFICATION
  infix         postfix                   expected                  actions  operators  result
  a+b*(c-d)     a b c d - * +             a b c d - * +             7        3          PASS
  a+b           a b +                     a b +                     3        1          PASS
  2+3*4         2 3 4 * +                 2 3 4 * +                 5        2          PASS
  (a+b)*c       a b + c *                 a b + c *                 5        2          PASS
  a-b-c         a b - c -                 a b - c -                 5        2          PASS
  a/b*c         a b / c *                 a b / c *                 5        2          PASS
  a-(b-c)       a b c - -                 a b c - -                 5        2          PASS
  ((a))         a                         a                         1        0          PASS
  a*b+c*d-e/f   a b * c d * + e f / -     a b * c d * + e f / -     11       5          PASS
  a+            rejected: ERROR at token 3 '$'
  a b           rejected: ERROR at token 2 'id'
  (a+b          rejected: ERROR at token 5 '$'
```

## Action counts

```
ACTIONS vs SIZE (a+a+...+a)
  operands=2    operators=1    actions=3
  operands=4    operators=3    actions=7
  operands=8    operators=7    actions=15
  operands=16   operators=15   actions=31
  operands=32   operators=31   actions=63
  operands=64   operators=63   actions=127
```

Actions = operands + operators = 2n-1 for n operands.

## Comparison with Q1

```
SAME ORDER AS Q1 EVALUATION
  a+b*(c-d): operators in postfix = - * + ; order of val combinations = - * +
  a*b+c*d-e/f: operators in postfix = * * + / - ; order of val combinations = * * + / -
```

## Mid-production actions and removing left recursion

```
E -> T X          T -> F Y
X -> + T { print '+' } X  | - T { print '-' } X | ε
Y -> * F { print '*' } Y  | / F { print '/' } Y | ε
F -> ( E ) | id { print id }
```


```
RIGHT-RECURSIVE (top-down) scheme and MID-PRODUCTION action
  a+b          action after T: a b +              action before T: a + b
  a-b-c        action after T: a b - c -          action before T: a - b - c
  a+b*(c-d)    action after T: a b c d - * +      action before T: a + b * c - d
```

In the top-down scheme the action moves to the middle, after the right operand and before the recursive call, which keeps left associativity. Putting it before the operand prints infix and even loses the parentheses.

**Practical difficulties.** A mid-production action in a bottom-up parser needs a marker non-terminal, which can cause conflicts. Output already printed cannot be withdrawn after a syntax error. In my program the trace has to track which token was shifted last to know the identifier.

**On-the-fly or tree first?** Translate during parsing when everything an action needs is already available and one pass is enough (less memory). Build the tree first when the translation needs later or distant information, several passes, or clean rollback on errors.

# Q5. Building the syntax tree with attributes

## SDD (bottom-up, synthesized node)

|Production|Rule|
|---|---|
|S → id = E|S.node = mkNode('=', mkLeaf(id), E.node)|
|E → E1 + T  (same for -)|E.node = mkNode('+', E1.node, T.node)|
|T → T1 \* F  (same for /)|T.node = mkNode('\*', T1.node, F.node)|
|E → T,  T → F|copy the pointer|
|F → ( E )|F.node = E.node|
|F → id|F.node = mkLeaf(id, id.entry)|

`node` holds a pointer. A parent receives the pointers of its children and links them under a new node, or just copies one, so subtrees are never copied.

## After eliminating left recursion

```
E  -> T E'          E'.inh = T.node;  E.node = E'.syn
E' -> + T E1'       E1'.inh = mkNode('+', E'.inh, T.node);  E'.syn = E1'.syn
E' -> ε             E'.syn = E'.inh
T  -> F T'          (the same pattern with * and /)
```

**Role of E'.inh.** In the right-recursive grammar the left operand is not a child of the node where the operator appears. E'.inh passes the tree built so far to the right, which also keeps left associativity.

## Step by step: a = b + c * d

```
STEP BY STEP  a = b + c * d
  1. mkLeaf(id, b)
  2. mkLeaf(id, c)
  3. mkLeaf(id, d)
  4. mkNode('*', c, d)
  5. mkNode('+', b, (* c d))
  6. mkLeaf(id, a)
  7. mkNode('=', a, (+ b (* c d)))
```

The list shows post-order rule evaluation; the leaf for `a` is made when the assignment is completed.

## Parse tree and AST

![](Task05/outputs/parse.png){width=3.6in}


![](Task05/outputs/ast.png){width=2.2in}

## Node counts and memory

```
NODE COUNTS (parse tree counts every non-terminal and terminal leaf)
  input                 parse  AST   ratio  same AST top-down
  a=b                   7      3     2.33   True
  a=b+c                 12     5     2.40   True
  a=b+c*d               16     7     2.29   True
  a=b+c*d+e             21     9     2.33   True
  a=b+c*d+e*f           25     11    2.27   True
  a=b+c*d+e*f+g         30     13    2.31   True
  a=(b+c)*(d+e)*f       35     11    3.18   True
  a=((((b))))           27     3     9.00   True
  500 random inputs: top-down and bottom-up ASTs identical: 500 / 500
```


![](Task05/outputs/growth.png){width=5.5in}


```
MEMORY HELD (tracemalloc)
  terms=10    parse nodes=92     AST nodes=41     parse tree     18.3 KB   AST     3.6 KB
  terms=100   parse nodes=902    AST nodes=401    parse tree    225.5 KB   AST    26.2 KB
  terms=500   parse nodes=4502   AST nodes=2001   parse tree   1217.9 KB   AST   126.2 KB
  terms=1000  parse nodes=9002   AST nodes=4001   parse tree   2475.6 KB   AST   360.5 KB
```

**Removed nodes:** chains such as E → T → F, parentheses, and operator leaves (the operator becomes the label). Grouping and precedence are already shown by the tree shape, so these carry no extra meaning.

**Growth:** both are linear; for flat expressions the parse tree has about 2.3 times as many nodes, and the gap in kilobytes widens with size.

**Why top-down needs an inherited attribute:** the operand to the left has been parsed before E' is entered, so it must be handed down. In the left-recursive grammar it is already a child, so synthesized attributes suffice.

**Is the result the same for every input?** The AST was never larger, but the ratio varies: 9 times for `a=((((b))))`, about 2.3 for flat expressions.

# Q6. Advanced attribute evaluation

## Inherited attributes in bottom-up parsing

An LR parser reduces the children before the parent. When `L → id` is reduced, `D → T L` has not been applied, so the rule L.in = T.type has not run.

**Marker technique.** Add an empty non-terminal where the inherited value should be fixed:

```
D -> T M L
M -> ε            { M.in = val[top] }            (T.type is on top)
L -> id           { addType(id, val[top-1].in) } (M is just below id)
L -> L , id       { addType(id, val[top-3].in) } (M is below L , id)
```

**Parser stack for int x, y**

```
LALR(1) conflicts in marker grammar: 0

STACK for int x , y
  stack (symbol{attribute})               input         action
  -                                       int x , y $   shift
  int                                     x , y $       reduce T → int
  T{integer}                              x , y $       reduce M → ε   M.in = val[top] = integer
  T{integer} M{integer}                   x , y $       shift
  T{integer} M{integer} id{x}             , y $         reduce L → id   addType(x, val[top-1].in = integer)
  T{integer} M{integer} L                 , y $         shift
  T{integer} M{integer} L ,               y $           shift
  T{integer} M{integer} L , id{y}          $            reduce L → L , id   addType(y, val[top-3].in = integer)
  T{integer} M{integer} L                  $            reduce D → T M L
  D                                        $            accept
  symbol table: {'x': 'integer', 'y': 'integer'}
```

M is always directly below the symbols of the current L, so its offset from the top is known from the production being reduced. For this particular grammar T also sits at a fixed place, so it would work without M; the marker makes the inherited value an explicit attribute and is essential when the position differs between contexts.

**When it fails**

```
WHEN IT FAILS: right-recursive L -> id , L | id  (position of T below the handle)
  1 identifier(s): first reduction L -> id happens with T 1 slot(s) below the top -> depth depends on input
  2 identifier(s): first reduction L -> id happens with T 3 slot(s) below the top -> depth depends on input
  3 identifier(s): first reduction L -> id happens with T 5 slot(s) below the top -> depth depends on input
  5 identifier(s): first reduction L -> id happens with T 9 slot(s) below the top -> depth depends on input

  S -> a A C | b A B C ; C.s = f(A.s): A is at top-1 in one context and top-2 in the other.
  marker-induced conflict example  S -> M a b | N a c : 1 conflicting cell(s)
```

**Why the marker keeps the language.** M derives only ε, so deleting it from any derivation gives the same string. **New risk:** the parser must decide to reduce M before seeing what follows, which can create conflicts, as in the last example above.

## Three-address code

The assignment states the productions in ambiguous form; precedence is supplied here by E/T/F layers.

|Production|Rules|
|---|---|
|E → E1 + E2|E.addr = newTemp(); E.code = E1.code ∥ E2.code ∥ gen(E.addr = E1.addr + E2.addr)|
|E → E1 \* E2|E.addr = newTemp(); E.code = E1.code ∥ E2.code ∥ gen(E.addr = E1.addr \* E2.addr)|
|E → id|E.addr = id.entry; E.code = empty|


```
THREE-ADDRESS CODE  x = a + b * c - d
  t1 = b * c
  t2 = a + t1
  t3 = t2 - d
  x = t3
```


![](Task06/outputs/tac_tree.png){width=4.2in}

`newTemp()` increments a counter, so temporaries are numbered in the order rules fire: `b * c` is t1 although `+` comes first in the text.

## if (B) S1 else S2

```
B.true = newLabel();  B.false = newLabel();  S1.next = S2.next = S.next
S.code = B.code ∥ label(B.true) ∥ S1.code ∥ gen(goto S.next)
                ∥ label(B.false) ∥ S2.code
```


```
IF-ELSE  if (a < b) x = y + z; else x = w;    S.next=L1 B.true=L2 B.false=L3
  if a < b goto L2
  goto L3
  L2:
  t1 = y + z
  x = t1
  goto L1
  L3:
  x = w
  L1:
```

**Why labels are inherited.** A jump target depends on what surrounds the statement. B cannot know where its true and false branches will be, and S cannot know what follows it; the parent does, so it passes the labels down.

**Why concatenation order matters.** The values can all be right while the instructions are in the wrong order:

```
CONCATENATION ORDER: executing the code with a=2 b=3 c=4 d=1
  correct order              x = 13
  first two lines swapped    fails: name 't1' is not defined
```

# Q7. A syntax-directed translator for MiniLang

## Stage 1: Two design alternatives

**Design A: synthesized only, tree first.** Grammar with left-recursive expressions. Declarations synthesize a list of names (L.names); D adds them. Expressions synthesize E.type, E.addr, E.code. if-else synthesizes S.code and creates labels locally. Evaluation: build the tree, then walk it in post-order.

**Design B: L-attributed, during parsing.** Recursive descent with the left recursion written as loops. L.in, S.next, B.true and B.false are inherited; type and place are synthesized; code is emitted immediately. Evaluation: one pass.

## Stage 2: Comparison

|Point|Design A|Design B|
|---|---|---|
|Agreement|types and temporaries synthesized|same|
|Declarations|list of names, synthesized|L.in inherited|
|Control flow|code strings joined upward|inherited labels, direct emission|
|Strength|simple, S-attributed|no stored tree, errors in source order|
|Weakness|repeated code copying, stores the tree|rules depend on emission order|
|Missing cases|coercion, error type|coercion, error type|

Retained: B's inherited labels and L.in with one-pass emission; A's idea of an explicit tree, kept as an optional trace and as the two-pass baseline. Added after comparison: int-to-float coercion and an `error` type that stops repeated messages.

## Stage 3: Final design

**Grammar**

```
program -> stmt*
stmt    -> decl | id = expr ; | { stmt* }
         | if ( cond ) stmt [ else stmt ] | while ( cond ) stmt
decl    -> (int | float) id ( , id )* ;
cond    -> expr relop expr
expr    -> expr (+|-) term | term
term    -> term (*|/) factor | factor
factor  -> id | num | ( expr )
```

The dangling else is resolved by giving `else` to the nearest `if`. There is one global scope.

**Attributes**

|Symbol|Attribute|Kind|Purpose|
|---|---|---|---|
|type|lexval|synthesized (token)|int or float|
|id in a declaration|in|inherited|declared type|
|id in a declaration|entry|synthesized|symbol-table entry|
|expr, term, factor|type, place|synthesized|type check; where the value is|
|cond|true, false|inherited|branch targets|
|stmt|next|inherited|where to continue|

**SDT scheme**

```
program -> { program.next = Lend } stmts { emit(Lend:) }
stmts   -> for each S: if S is if/while { S.next = newLabel() } S { emit(S.next:) }
                       else { S.next = list.next } S
decl    -> type { id1.in = type } id1 { addType } ( , { idk.in = idk-1.in } idk { addType } )* ;
assign  -> id = expr ;   { check declared; int <- float is an error; widen; emit(id = place) }
block   -> { stmts }     (block.next is passed to the list)
if      -> if ( { B.true = newLabel(); B.false = newLabel() } cond ) { emit(B.true:); S1.next = S.next } S1
           { emit(goto S.next); emit(B.false:) } [ else { S2.next = S.next } S2 ]
while   -> while { begin = newLabel(); emit(begin:) } ( { B.true = newLabel(); B.false = S.next } cond )
           { emit(B.true:); S1.next = begin } S1 { emit(goto begin) }
cond    -> e1 relop e2   { widen; emit(if x relop y goto B.true); emit(goto B.false) }
e -> e1 op e2            { e.type = max(e1.type, e2.type); widen; e.place = newTemp(); emit }
factor  -> id { lookup } | num | ( expr ) { copy type and place }
```

**Symbol table and errors.** A hash map name → type. Duplicate, undeclared and float-to-int errors are recorded and translation continues. A syntax error stops at the first one (no recovery). Generated code should be discarded if any error is reported.

**Pseudocode**

```
stmt(parent, next):
  S.next = next
  decl:   read type; for each name: in = type; if name in table: error else table[name] = in
  if:     t, f = newLabel(), newLabel(); cond(t, f); emit t:; stmt(S, next)
          emit goto next; emit f:; if 'else': stmt(S, next)
  while:  b, t = newLabel(), newLabel(); emit b:; cond(t, next); emit t:; stmt(S, b); emit goto b
  assign: (place, type) = expr(); check; emit name = place
```

## Stage 4A: Formal validation

**Well defined.** Every inherited attribute comes from the parent or a left sibling, and every synthesized attribute from children. Number the attributes in the order a depth-first, left-to-right traversal computes them: each dependency goes from a smaller number to a larger one, so no program can produce a cycle. The SDD is **L-attributed, not S-attributed**.

**Program (7 statement lines), symbol table and code**

```
SOURCE
int a, b;
float x;
a = 3;
b = a * 2 + 1;
x = a + b * 2.5;
if (a < b) { a = a + 1; } else b = b - 1;
while (a > 0) a = a - 1;

SYMBOL TABLE: {'a': 'int', 'b': 'int', 'x': 'float'}
ERRORS: none

THREE-ADDRESS CODE
  a = 3
  t1 = a * 2
  t2 = t1 + 1
  b = t2
  t3 = inttofloat b
  t4 = t3 * 2.5
  t5 = inttofloat a
  t6 = t5 + t4
  x = t6
  if a < b goto L2
  goto L3
  L2:
  t7 = a + 1
  a = t7
  goto L1
  L3:
  t8 = b - 1
  b = t8
  L1:
  L5:
  if a > 0 goto L6
  goto L4
  L6:
  t9 = a - 1
  a = t9
  goto L5
  L4:
  Lend:
```

**Annotated parse tree**

```
ANNOTATED PARSE TREE
program  [next=Lend]
|- decl  [in=int next=Lend]
|  |- type(int)
|  |- id(a)  [in=int entry=a]
|  `- id(b)  [in=int entry=b]
|- decl  [in=float next=Lend]
|  |- type(float)
|  `- id(x)  [in=float entry=x]
|- assign  [next=Lend]
|  |- id(a)
|  `- num(3)  [type=int place=3]
|- assign  [next=Lend]
|  |- id(b)
|  `- expr  [type=int place=t2]
|     |- expr  [type=int place=t1]
|     |  |- id(a)  [type=int place=a]
|     |  |- *
|     |  `- num(2)  [type=int place=2]
|     |- +
|     `- num(1)  [type=int place=1]
|- assign  [next=Lend]
|  |- id(x)
|  `- expr  [type=float place=t6]
|     |- id(a)  [type=int place=a]
|     |- +
|     `- expr  [type=float place=t4]
|        |- id(b)  [type=int place=b]
|        |- *
|        `- num(2.5)  [type=float place=2.5]
|- if  [next=L1]
|  |- cond  [true=L2 false=L3]
|  |  |- id(a)  [type=int place=a]
|  |  |- <
|  |  `- id(b)  [type=int place=b]
|  |- block  [next=L1]
|  |  `- assign  [next=L1]
|  |     |- id(a)
|  |     `- expr  [type=int place=t7]
|  |        |- id(a)  [type=int place=a]
|  |        |- +
|  |        `- num(1)  [type=int place=1]
|  `- assign  [next=L1]
|     |- id(b)
|     `- expr  [type=int place=t8]
|        |- id(b)  [type=int place=b]
|        |- -
|        `- num(1)  [type=int place=1]
`- while  [next=L4]
   |- cond  [true=L6 false=L4]
   |  |- id(a)  [type=int place=a]
   |  |- >
   |  `- num(0)  [type=int place=0]
   `- assign  [next=L5]
      |- id(a)
      `- expr  [type=int place=t9]
         |- id(a)  [type=int place=a]
         |- -
         `- num(1)  [type=int place=1]
```

**Dependency graph of the whole program** (numbers are evaluation order; zoom in, or open `Task07/outputs/fulldep.png`)

![](Task07/outputs/fulldep.png){height=8.6in}


```
DEPENDENCY GRAPH: 74 attribute instances, 51 edges, unresolved dependencies: 0
  topological order exists: True (so no cycle)
  every edge points forward in one left-to-right pass: True
```

**Complexity.** Each token is consumed once, each production does constant expected work (hash lookup, a few attributes, at most a few instructions), so time is O(n) in the number of tokens. Extra space is the recursion depth O(d), the symbol table O(v) and the output O(n).

## Stage 4B: Experimental validation

The generated code was run by a small interpreter to check results, not only inspected.

```
RUNNING THE GENERATED CODE: {'a': 0, 'b': 7, 'x': 20.5}

TEST CASES
  valid nested     PASS  {'s': 12} []
  if without else  PASS  {'a': 11} []
  int to float     PASS  {'f': 4.0} []
  duplicate        PASS   ["duplicate declaration of 'a'"]
  undeclared       PASS   ["undeclared variable 'b'"]
  float to int     PASS   ["type error: cannot assign float to int 'c'"]
  three errors     PASS   ["duplicate declaration of 'a'", "undeclared variable 'b'", "type error: cannot assign float to int 'a'"]
  syntax error     PASS  operand expected, found ';'
```

**Baseline comparison**

```
ONE-PASS vs TWO-PASS (best of 5; peak memory by tracemalloc, token list excluded)
  statements tokens   TAC lines  one-pass ms  two-pass ms  one-pass MB  two-pass MB  same code
  100        1255     601        0.97         0.35         0.04         0.04         True
  1000       12505    6001       9.75         3.70         0.36         0.48         True
  10000      125005   60001      98.47        41.71        3.60         8.26         True
  50000      625005   300001     493.25       388.96       18.26        43.12        True
```


![](Task07/outputs/timing.png){width=5in}

## Stage 5: Design defence

**Evidence.** All eight test programs behave as expected; both designs emit identical code; the generated code computes the expected values; the dependency graph is acyclic with every edge pointing forward. One-pass translation used less than half the peak memory of the baseline at the larger sizes. It was **not faster**: my one-pass version does more method calls and attribute bookkeeping per token than the simple tuple-building baseline, so the case for it here is memory and simplicity of control, not speed.

**Why each direction.** type and place are built from parts, so they are synthesized. The declared type and jump targets are decided by context to the left or above, so they are inherited.

## Stage 6: Evaluation and conclusion

- SDT suits MiniLang because declarations come before use and each construct can be translated from local information.
- It saves a separate tree walk and storage of the whole tree.
- It costs attribute memory, a deeper recursion (or parser stack), and care with side effects when errors occur.
- It is unsuitable when information comes from far ahead (forward function calls), or for optimisation that needs several passes. Forward jumps here are handled with symbolic labels.
- Before choosing SDT for a new feature, check that the information needed is already to the left or above (L-attributed, or S-attributed for LR tools), that emission order equals source order or can use labels, and that errors can be handled without undoing output.

# Contribution record

Individual assignment: all parts are by the single student.

|Question|Design|Experiment|Integrated work|
|---|---|---|---|
|Q1|SDD, annotated tree, S-attributed proof|12 tests, counts, height study|evaluator|
|Q2|inherited-attribute analysis|test cases, comparison|addType, per-variable type answer|
|Q3|dependency graphs, cycle case|orders, classification|generic evaluator|
|Q4|postfix SDT|verification, action counts|on-the-fly decision|
|Q5|AST SDD, E'.inh|node and memory counts|cross-understanding|
|Q6|marker technique|three-address code|verification answers|
|Q7|two designs, final design|validation, baseline|defence, evaluation|

# Appendix A. Implementation listings

**Task01/toolkit.py**

```
"""Small parsing toolkit: FIRST/FOLLOW, LL(1), LR(0), SLR(1), LR(1), LALR(1)."""
EPS = "ε"
class Grammar:
    def __init__(self, text):
        self.P = []
        for line in text.strip().splitlines():
            h, b = line.split("->", 1)
            for alt in b.split(" | "):
                self.P.append((h.strip(), tuple(x for x in alt.split() if x != EPS)))
        self.N = list(dict.fromkeys(h for h, _ in self.P))
        self.T = list(dict.fromkeys(s for _, b in self.P for s in b if s not in self.N))
        self.S = self.N[0]
        self.first_follow()
    def seq_first(self, seq):
        out = set()
        for s in seq:
            f = self.FIRST[s] if s in self.N else {s}
            out |= f - {EPS}
            if EPS not in f: return out
        return out | {EPS}
    def first_follow(self):
        self.FIRST = {n: set() for n in self.N}; self.first_iter = []
        while True:
            ch = False
            for h, b in self.P:
                f = self.seq_first(b)
                if not f <= self.FIRST[h]: self.FIRST[h] |= f; ch = True
            self.first_iter.append({n: set(v) for n, v in self.FIRST.items()})
            if not ch: break
        self.FOLLOW = {n: set() for n in self.N}; self.FOLLOW[self.S] = {"$"}; self.follow_iter = []
        while True:
            ch = False
            for h, b in self.P:
                for i, s in enumerate(b):
                    if s in self.N:
                        f = self.seq_first(b[i+1:])
                        new = (f - {EPS}) | (self.FOLLOW[h] if EPS in f else set())
                        if not new <= self.FOLLOW[s]: self.FOLLOW[s] |= new; ch = True
            self.follow_iter.append({n: set(v) for n, v in self.FOLLOW.items()})
            if not ch: break
    def ll1(self):
        M = {}
        for h, b in self.P:
            f = self.seq_first(b)
            for t in (f - {EPS}) | (self.FOLLOW[h] if EPS in f else set()):
                M.setdefault((h, t), []).append(b)
        return M
    # ---------- LR ----------  item = (production, dot, lookahead or None)
    def aug(self):
        return [(self.S + "'", (self.S,))] + self.P
    def closure(self, items, lr1):
        P = self.aug(); C = set(items); todo = list(items)
        while todo:
            p, d, la = todo.pop(); body = P[p][1]
            if d < len(body) and body[d] in self.N:
                las = [None]
                if lr1:
                    f = self.seq_first(body[d+1:]); las = (f - {EPS}) | ({la} if EPS in f else set())
                for q, (h, _) in enumerate(P):
                    if h == body[d]:
                        for a in las:
                            if (q, 0, a) not in C: C.add((q, 0, a)); todo.append((q, 0, a))
        return frozenset(C)
    def states(self, lr1=False):
        P = self.aug(); start = self.closure({(0, 0, "$" if lr1 else None)}, lr1)
        S = [start]; idx = {start: 0}; goto = {}; i = 0
        while i < len(S):
            syms = list(dict.fromkeys(P[p][1][d] for p, d, _ in sorted(S[i], key=str) if d < len(P[p][1])))
            for x in sorted(syms, key=lambda s: (s not in self.N, s)):
                J = self.closure({(p, d+1, a) for p, d, a in S[i] if d < len(P[p][1]) and P[p][1][d] == x}, lr1)
                if J not in idx: idx[J] = len(S); S.append(J)
                goto[i, x] = idx[J]
            i += 1
        return S, goto
    def table(self, kind="slr"):
        P = self.aug(); S, goto = self.states(kind in ("lr1", "lalr"))
        if kind == "lalr":
            core = [frozenset((p, d) for p, d, _ in s) for s in S]; ids = {}
            for c in core: ids.setdefault(c, len(ids))
            m = [ids[c] for c in core]; new = [set() for _ in ids]
            for i, s in enumerate(S): new[m[i]] |= s
            S = new; goto = {(m[i], x): m[j] for (i, x), j in goto.items()}
        A, G = {}, {}
        def add(k, v):
            A.setdefault(k, [])
            if v not in A[k]: A[k].append(v)
        for (i, x), j in goto.items():
            if x in self.N: G[i, x] = j
            else: add((i, x), f"s{j}")
        for i, s in enumerate(S):
            for p, d, la in s:
                h, b = P[p]
                if d == len(b):
                    if p == 0: add((i, "$"), "acc"); continue
                    las = {"lr0": self.T + ["$"], "slr": self.FOLLOW[h]}.get(kind, [la])
                    for a in las: add((i, a), f"r{p}")
        return S, goto, A, G
    def conflicts(self, kind):
        S, _, A, _ = self.table(kind)
        return len(S), {k: v for k, v in A.items() if len(v) > 1}
    def item(self, p, d):
        h, b = self.aug()[p]
        return f"{h} → " + " ".join(b[:d] + ("•",) + b[d:])

def lr_parse(g, toks, kind="slr"):
    """returns (accepted, rows, tree)"""
    S, goto, A, G = g.table(kind); P = g.aug()
    toks = toks + ["$"]; st = [0]; sym = []; i = 0; rows = []
    while True:
        a = toks[i]; act = A.get((st[-1], a), [None])[0]
        cfg = [" ".join(f"{s}" for s in st), " ".join(x[0] for x in sym), " ".join(toks[i:])]
        if act is None:
            rows.append(cfg + [f"ERROR at token {i+1} '{a}'"]); return False, rows, None
        if act == "acc":
            rows.append(cfg + ["accept"]); return True, rows, sym[0]
        if act[0] == "s":
            rows.append(cfg + [f"shift {act[1:]}"]); st.append(int(act[1:])); sym.append((a, [])); i += 1
        else:
            h, b = P[int(act[1:])]
            rows.append(cfg + [f"reduce {h} → {' '.join(b) or EPS}"])
            kids = sym[len(sym)-len(b):] if b else []
            if b: del st[-len(b):]; del sym[-len(b):]
            sym.append((h, kids)); st.append(G[st[-1], h])

def ll_parse(g, toks):
    M = g.ll1(); toks = toks + ["$"]; st = ["$", g.S]; i = 0; rows = []
    while True:
        X, a = st[-1], toks[i]; cfg = [" ".join(st[::-1]), " ".join(toks[i:])]
        if X == "$" and a == "$": rows.append(cfg + ["accept"]); return True, rows
        if X in g.N and (X, a) in M:
            b = M[X, a][0]; rows.append(cfg + [f"{X} → {' '.join(b) or EPS}"]); st.pop(); st += b[::-1]
        elif X == a: rows.append(cfg + [f"match {a}"]); st.pop(); i += 1
        else: rows.append(cfg + [f"ERROR at token {i+1} '{a}'"]); return False, rows

def fmt(rows, head):
    w = [max(len(str(r[i])) for r in rows + [head]) for i in range(len(head))]
    return "\n".join("  ".join(str(c).ljust(w[i]) for i, c in enumerate(r)).rstrip() for r in [head] + rows)
def sets(d, g): return "\n".join(f"  {n:<5} {{ {' '.join(sorted(d[n]))} }}" for n in g.N)
```

**Task01/engine.py**

```
"""Generic attribute-grammar engine: parse tree -> dependency graph -> topological evaluation."""
import subprocess
from toolkit import Grammar, lr_parse

class Node:
    def __init__(s, sym, kids=(), lex=None):
        s.sym, s.kids, s.lex, s.val, s.prod = sym, list(kids), lex, {}, None

def parse(g, tokens):
    """tokens = [(kind, lexeme)]; returns the parse tree (LALR(1) table of the toolkit)."""
    ok, rows, t = lr_parse(g, [k for k, _ in tokens], "lalr")
    if not ok: raise SyntaxError("rejected: " + rows[-1][-1])
    it = iter(tokens)
    def build(n):
        sym, kids = n
        if sym not in g.N:
            return Node(sym, lex=next(it)[1])
        node = Node(sym, [build(k) for k in kids])
        node.prod = next(i for i, (h, b) in enumerate(g.P) if h == sym and list(b) == [k[0] for k in kids])
        return node
    return build(t)

def walk(n):
    yield n
    for k in n.kids: yield from walk(k)

def graph(tree, rules):
    """rules[prod] = [(target_position, attr, [(position, attr)...], function)], position 0 = head."""
    nodes, edges = {}, []
    for n in walk(tree):
        if n.lex is not None and n.sym in ("digit", "id", "num"):
            nodes[n, "lexval"] = (lambda n=n: n.lex, [])
        for tgt, attr, deps, fn in rules.get(n.prod, []):
            at = [n] + n.kids
            d = [(at[i], a) for i, a in deps]
            nodes[at[tgt], attr] = (fn, d)
            edges += [(x, (at[tgt], attr)) for x in d]
    return nodes, edges

def topo(nodes, edges, pick=min):
    """Kahn's algorithm. Raises ValueError on a cycle. pick chooses among the ready nodes."""
    keys = list(nodes); idx = {k: i for i, k in enumerate(keys)}
    indeg = [0]*len(keys); succ = [[] for _ in keys]
    for a, b in edges: succ[idx[a]].append(idx[b]); indeg[idx[b]] += 1
    ready = [i for i, d in enumerate(indeg) if d == 0]; order = []
    while ready:
        i = pick(ready); ready.remove(i); order.append(keys[i])
        for j in succ[i]:
            indeg[j] -= 1
            if not indeg[j]: ready.append(j)
    if len(order) != len(keys): raise ValueError("cycle detected in dependency graph")
    return order

def evaluate(tree, rules, pick=min):
    nodes, edges = graph(tree, rules)
    order = topo(nodes, edges, pick)
    for node, attr in order:
        fn, deps = nodes[node, attr]
        node.val[attr] = fn(*[n.val[a] for n, a in deps])
    return nodes, edges, order

def text(n, pre="", last=True, top=True):
    label = n.sym if n.lex is None or n.lex == n.sym else f"{n.sym}({n.lex})"
    at = " ".join(f"{a}={v}" for a, v in n.val.items() if a != "lexval")
    out = [label + ("  [" + at + "]" if at else "") if top else pre + ("`- " if last else "|- ") + label + ("  [" + at + "]" if at else "")]
    child = "" if top else pre + ("   " if last else "|  ")
    for i, k in enumerate(n.kids): out.append(text(k, child, i == len(n.kids)-1, False))
    return "\n".join(out)

def draw(tree, name, dep=None, order=None):
    """annotated tree; with dep edges, draws the dependency graph on top of it, numbered."""
    ids = {n: f"n{i}" for i, n in enumerate(walk(tree))}
    num = {k: i+1 for i, k in enumerate(order or [])}
    out = ["digraph G{ranksep=.35;nodesep=.2;node[shape=box,style=rounded,fontname=Helvetica,fontsize=11];"]
    for n, i in ids.items():
        lab = n.sym if n.lex is None or n.lex == n.sym else f"{n.sym} {n.lex}"
        for a, v in n.val.items():
            if a != "lexval": lab += f"\\n{a}={v}" + (f"  ({num[n,a]})" if (n, a) in num else "")
        if (n, "lexval") in num: lab += f"\\n({num[n,'lexval']})"
        out.append(f'{i}[label="{lab}"];')
        for k in n.kids: out.append(f'{i}->{ids[k]}[dir=none,color=gray{",style=dashed" if dep else ""}];')
    for (a, _), (b, _) in dep or []:
        if a is not b: out.append(f"{ids[a]}->{ids[b]}[color=red,constraint=false];")
    out.append("}")
    open(name+".dot", "w").write("\n".join(out))
    subprocess.run(["dot", "-Tpng", "-Gdpi=140", name+".dot", "-o", f"outputs/{name}.png"], check=True)
```

**Task01/exprsdd.py**

```
"""The expression SDD of Q1 (val and height), left- and right-recursive forms."""
import re
from engine import *
LG = Grammar('''E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( E ) | digit''')
RG = Grammar('''E -> T X
X -> + T X | - T X | ε
T -> F Y
Y -> * F Y | / F Y | ε
F -> ( E ) | digit''')
OPS = {"+": lambda a,b: a+b, "-": lambda a,b: a-b, "*": lambda a,b: a*b, "/": lambda a,b: a//b}
def lex(s):
    out = []
    for w in re.findall(r"\d|\S", s):
        if w.isdigit(): out.append(("digit", w))
        elif w in "+-*/()": out.append((w, w))
        else: raise SyntaxError(f"rejected: illegal character {w!r}")
    return out
def height_rule(g, i):
    n = len(g.P[i][1])
    if g.P[i][1] == ("digit",): return (0, "height", [], lambda: 0)
    deps = [(j+1, "height") for j, s in enumerate(g.P[i][1]) if s in g.N]
    return (0, "height", deps, lambda *h: 1 + max(h, default=0))
same = lambda x: x
L = {i: [height_rule(LG, i)] for i in range(len(LG.P))}
for i, (h, b) in enumerate(LG.P):
    if len(b) == 3 and b[1] in OPS: L[i].append((0, "val", [(1,"val"), (3,"val")], OPS[b[1]]))
    elif b == ("digit",): L[i].append((0, "val", [(1,"lexval")], int))
    elif b[0] == "(": L[i].append((0, "val", [(2,"val")], same))
    else: L[i].append((0, "val", [(1,"val")], same))
R = {i: [height_rule(RG, i)] for i in range(len(RG.P))}
for i, (h, b) in enumerate(RG.P):
    if h in ("E", "T"): R[i] += [(2, "inh", [(1,"val")], same), (0, "val", [(2,"syn")], same)]
    elif h in ("X", "Y"):
        if b: R[i] += [(3, "inh", [(0,"inh"), (2,"val")], OPS[b[0]]), (0, "syn", [(3,"syn")], same)]
        else: R[i].append((0, "syn", [(0,"inh")], same))
    elif b == ("digit",): R[i].append((0, "val", [(1,"lexval")], int))
    else: R[i].append((0, "val", [(2,"val")], same))
def run(expr, right=False):
    t = parse(RG if right else LG, lex(expr))
    nodes, edges, order = evaluate(t, R if right else L)
    nn = sum(1 for _ in walk(t))
    evals = sum(1 for n, a in order if a == "val")
    return t, t.val["val"], t.val["height"], nn, evals
```

**Task01/q1.py**

```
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
```

**Task02/decl.py**

```
from engine import *
G = Grammar('''D -> T L
T -> int | float
L -> L , id | id''')
TYPE = {"int": "integer", "float": "real"}
def rules(table, log):
    def add(name, typ):
        if name in table: log.append(f"error: '{name}' redeclared"); return "duplicate"
        table[name] = typ; log.append(f"addType({name},{typ})"); return "added"
    P = {b if h != "L" else (h,)+b: i for i, (h, b) in enumerate(G.P)}
    return {P[("T","L")]: [(2,"in",[(1,"type")], lambda t: t)],
            P[("int",)]:   [(0,"type",[], lambda: "integer")],
            P[("float",)]: [(0,"type",[], lambda: "real")],
            P[("L","L",",","id")]: [(1,"in",[(0,"in")], lambda t: t), (3,"entry",[(3,"lexval"),(0,"in")], add)],
            P[("L","id")]: [(1,"entry",[(1,"lexval"),(0,"in")], add)]}
def lex(s):
    return [(w if w in ("int","float",",") else "id", w) for w in s.replace(",", " , ").split()]
def run(s, table=None):
    table = {} if table is None else table; log = []
    t = parse(G, lex(s)); r = rules(table, log)
    # source order among ready attributes, so names are inserted left to right
    nodes, edges, order = evaluate(t, r)
    return t, table, log, nodes, edges, order
```

**Task02/q2.py**

```
from decl import *
t, tab, log, *_ = run("float a , b , c")
print("ANNOTATED PARSE TREE  float a, b, c"); print(text(t)); print("actions:", "; ".join(log)); print("symbol table:", tab); draw(t, "decl_tree")
draw(t, "flow", dep=graph(t, rules({}, []))[1])
print("\nTEST CASES")
for s in ("int x , y","float a , b","int a , a","float p , p , q","int m","float , a","int a b"):
    try:
        _, tab, log, *_ = run(s); print(f"  {s:<18} table={tab} errors={[m for m in log if m.startswith('error')]}")
    except SyntaxError as e: print(f"  {s:<18} {e}")
print("\nUNDECLARED USE")
_, tab, *_ = run("int x , y")
for name in ("x","z"): print(f"  lookup({name}) ->", tab.get(name, "error: undeclared identifier"))
print("\nACTION RUN BEFORE L.in IS COMPUTED")
tree = parse(G, lex("float a"))
nodes, edges = graph(tree, {k: v for k, v in rules({}, []).items() if G.P[k][0] != "D"})
try:
    for n, a in topo(nodes, edges):
        fn, deps = nodes[n, a]; n.val[a] = fn(*[x.val[y] for x, y in deps])
except KeyError as e: print("  evaluation fails: attribute", repr(e.args[0]) if isinstance(e.args[0], str) else e.args[0][1], "has no value (the rule L.in = T.type was removed)")

print("\nRIGHT-RECURSIVE  D -> T L ; L -> id R ; R -> , id R | ε   (float a, b, c)")
rg = Grammar('''D -> T L
T -> int | float
L -> id R
R -> , id R | ε''')
tab = {}
def add(n, ty): tab[n] = ty; return "added"
rr = {}
for i,(h,b) in enumerate(rg.P):
    if h == "D": rr[i] = [(2,"in",[(1,"type")], lambda t: t)]
    elif h == "T": rr[i] = [(0,"type",[], lambda i=i: {"int":"integer","float":"real"}[rg.P[i][1][0]])]
    elif h == "L": rr[i] = [(1,"entry",[(1,"lexval"),(0,"in")], add), (2,"in",[(0,"in")], lambda t: t)]
    elif b: rr[i] = [(2,"entry",[(2,"lexval"),(0,"in")], add), (3,"in",[(0,"in")], lambda t: t)]
t = parse(rg, lex("float a , b , c")); evaluate(t, rr); print(text(t)); print("symbol table:", tab)
```

**Task03/q3.py**

```
import random
from engine import *
from exprsdd import LG, L, lex
import decl
def name(k, tree):
    n, a = k
    same = [m for m in walk(tree) if m.sym == n.sym]
    base = n.sym + (str(same.index(n)+1) if len(same) > 1 else "") + (f"({n.lex})" if n.lex else "")
    return f"{base}.{a}"
def orders(nodes, edges, limit=100000):
    out, keys = [], list(nodes)
    pred = {k: {a for a, b in edges if b == k} for k in keys}
    def go(done, seq):
        if len(out) >= limit: return
        if len(seq) == len(keys): out.append(seq); return
        for k in keys:
            if k not in done and pred[k] <= done: go(done | {k}, seq + [k])
    go(set(), []); return out
valonly = {i: [r for r in v if r[1] == "val"] for i, v in L.items()}
for label, tree, rl, out in (("float a, b", parse(decl.G, decl.lex("float a , b")), None, "dep_decl"),
                             ("2+3*4", parse(LG, lex("2+3*4")), valonly, "dep_expr")):
    if rl is None:
        table = {}; rl = decl.rules(table, [])
    nodes, edges = graph(tree, rl)
    a = topo(nodes, edges, min); b = topo(nodes, edges, max)
    print(f"DEPENDENCY GRAPH  {label}: {len(nodes)} attribute instances, {len(edges)} edges")
    print("  edges:", ", ".join(f"{name(x,tree)}→{name(y,tree)}" for x, y in edges))
    print("  order A:", " , ".join(name(k,tree) for k in a))
    print("  order B:", " , ".join(name(k,tree) for k in b))
    results = set()
    every = orders(nodes, edges, 2000)
    for o in every[:200]:
        if "expr" in out:
            for n, at in o:
                fn, deps = nodes[n, at]; n.val[at] = fn(*[x.val[y] for x, y in deps])
            results.add(tree.val["val"])
    if "expr" in out: print(f"  valid orders enumerated (cap 2000): {len(every)}; root value over 200 of them: {results}")
    else:
        print(f"  valid orders: {len(every)}")
        for o in every: table.clear(); [n.val.__setitem__(at, nodes[n,at][0](*[x.val[y] for x,y in nodes[n,at][1]])) for n,at in o]; results.add(tuple(sorted(table.items())))
        print(f"  distinct symbol tables over all orders: {len(results)} {results}")
    evaluate(tree, rl); draw(tree, out, dep=edges, order=a)
    print()
print("CYCLIC SDD:  A -> B   A.s = B.i ;  B.i = A.s + 1")
g = Grammar("A -> B\nB -> b")
t = parse(g, [("b","b")])
try: evaluate(t, {0: [(0,"s",[(1,"i")], lambda x: x), (1,"i",[(0,"s")], lambda x: x+1)]})
except ValueError as e: print("  ", e)
```

**Task04/q4.py**

```
import re
from toolkit import Grammar, lr_parse
from exprsdd import OPS
LG = Grammar('''E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( E ) | id''')
def lex(s): return [("id" if w.isalnum() else w, w) for w in re.findall(r"\w+|\S", s)]
def translate(s, log=False):
    """postfix SDT run by the LALR parser: each action fires at its reduction."""
    toks = lex(s); ok, rows, _ = lr_parse(LG, [k for k,_ in toks], "lalr")
    if not ok: raise SyntaxError(rows[-1][-1])
    out, acts, i, trace = [], 0, 0, []
    for r in rows:
        stack, syms, rest, action = r
        if action.startswith("shift"): i += 1
        elif action.startswith("reduce"):
            h, body = action[7:].split(" → "); b = body.split(); emit = None
            if len(b) == 3 and b[1] in OPS: emit = b[1]
            elif b == ["id"]: emit = toks[i-1][1]
            if emit: out.append(emit); acts += 1
            if log: trace.append(f"  reduce {action[7:]:<12} {'{ print ' + emit + ' }' if emit else '(no output)':<14} output: {' '.join(out)}")
    return " ".join(out), acts, sum(1 for k,_ in toks if k in OPS), trace
def value_order(s):
    """operators in the order the Q1 S-attributed evaluation combines them (post-order)."""
    from engine import parse, walk
    def post(n):
        for k in n.kids: yield from post(k)
        yield n
    return " ".join(n.kids[1].sym for n in post(parse(LG, lex(s))) if len(n.kids) == 3 and n.kids[1].sym in OPS)
def topdown(s, mid=False):
    """E -> T X ; X -> + T {print +} X   (mid=True moves the print before T)"""
    t = [w for w in re.findall(r"\w+|\S", s)] + ["$"]; out = []; i = 0
    def nxt():
        nonlocal i; i += 1; return t[i-1]
    def chain(sub, ops):
        sub()
        while t[i] in ops:
            op = nxt()
            if mid: out.append(op); sub()
            else: sub(); out.append(op)
    def E(): chain(T, "+-")
    def T(): chain(F, "*/")
    def F():
        x = nxt()
        if x == "(": E(); nxt()
        else: out.append(x)
    E(); return " ".join(out)
EXPECT = [("a+b*(c-d)","a b c d - * +"),("a+b","a b +"),("2+3*4","2 3 4 * +"),("(a+b)*c","a b + c *"),("a-b-c","a b - c -"),
 ("a/b*c","a b / c *"),("a-(b-c)","a b c - -"),("((a))","a"),("a*b+c*d-e/f","a b * c d * + e f / -")]
print("ACTION SEQUENCE for a + b * (c - d)"); print("\n".join(translate("a+b*(c-d)", True)[3]))
print("\nVERIFICATION")
print(f"  {'infix':<14}{'postfix':<26}{'expected':<26}{'actions':<9}{'operators':<11}result")
for e, exp in EXPECT:
    p, a, ops, _ = translate(e); print(f"  {e:<14}{p:<26}{exp:<26}{a:<9}{ops:<11}{'PASS' if p==exp else 'FAIL'}")
for bad in ("a+", "a b", "(a+b"):
    try: translate(bad); print("  accepted", bad)
    except SyntaxError as e: print(f"  {bad:<14}rejected: {e}")
print("\nACTIONS vs SIZE (a+a+...+a)")
for n in (2,4,8,16,32,64):
    p,a,ops,_ = translate("+".join("a"*n)); print(f"  operands={n:<4} operators={ops:<4} actions={a}")
print("\nSAME ORDER AS Q1 EVALUATION")
for e in ("a+b*(c-d)","a*b+c*d-e/f"):
    p = translate(e)[0]; print(f"  {e}: operators in postfix = {' '.join(x for x in p.split() if x in OPS)} ; order of val combinations = {value_order(e)}")
print("\nRIGHT-RECURSIVE (top-down) scheme and MID-PRODUCTION action")
for e in ("a+b","a-b-c","a+b*(c-d)"):
    print(f"  {e:<12} action after T: {topdown(e):<18} action before T: {topdown(e, True)}")

print("\nPARSE TREE WITH ACTION NODES for a + b * (c - d)  (#k = execution order)")
from engine import parse, walk, text, Node
t = parse(LG, lex("a+b*(c-d)")); k = [0]
def add(n):
    for c in list(n.kids): add(c)
    if len(n.kids) == 3 and n.kids[1].sym in OPS: what = n.kids[1].sym
    elif len(n.kids) == 1 and n.kids[0].sym == "id": what = n.kids[0].lex
    else: return
    k[0] += 1; n.kids.append(Node("{print " + what + "} #" + str(k[0])))
add(t); print(text(t))
```

**Task05/q5.py**

```
import re, random, sys, tracemalloc
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from engine import *
G = Grammar('''S -> id = E
E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( E ) | id''')
class A:
    __slots__ = ("op","l","r")
    def __init__(s, op, l=None, r=None): s.op, s.l, s.r = op, l, r
    def __str__(s): return s.op if s.l is None else f"({s.op} {s.l} {s.r})"
log = []
def mkNode(op, l, r): n = A(op, l, r); log.append(f"mkNode('{op}', {l}, {r})"); return n
def mkLeaf(x): log.append(f"mkLeaf(id, {x})"); return A(x)
rules = {}
for i,(h,b) in enumerate(G.P):
    if h == "S": rules[i] = [(0,"node",[(1,"lexval"),(3,"node")], lambda x, e: mkNode("=", mkLeaf(x), e))]
    elif len(b) == 3 and b[1] in "+-*/": rules[i] = [(0,"node",[(1,"node"),(3,"node")], lambda l, r, op=b[1]: mkNode(op, l, r))]
    elif b == ("id",): rules[i] = [(0,"node",[(1,"lexval")], mkLeaf)]
    elif b[0] == "(": rules[i] = [(0,"node",[(2,"node")], lambda x: x)]
    else: rules[i] = [(0,"node",[(1,"node")], lambda x: x)]
def lex(s): return [("id" if w.isalnum() else w, w) for w in re.findall(r"\w+|\S", s)]
def size(a): return 0 if a is None else 1 + size(a.l) + size(a.r)
def bottom_up(s):
    t = parse(G, lex(s))
    # evaluate children before parents (post-order), which is the reduction order of an LR parser
    def post(n):
        for k in n.kids: post(k)
        if n.prod is not None:
            for _, attr, deps, fn in rules[n.prod]: n.val[attr] = fn(*[([n]+n.kids)[i].val.get(a, ([n]+n.kids)[i].lex) for i,a in deps])
    post(t); return t, t.val["node"]
def top_down(s):
    """right-recursive grammar: E -> T E' ; E'.inh carries the tree built so far"""
    t = [w for _,w in lex(s)] + ["$"]; i = 0
    def nxt():
        nonlocal i; i += 1; return t[i-1]
    def Ep(inh, sub, ops):
        if t[i] in ops:
            op = nxt(); r = sub(); return Ep(A(op, inh, r), sub, ops)
        return inh
    def E(): return Ep(T(), T, "+-")
    def T(): return Ep(F(), F, "*/")
    def F():
        x = nxt()
        if x == "(": e = E(); nxt(); return e
        return A(x)
    x = nxt(); nxt(); return A("=", A(x), E())
t, ast = bottom_up("a=b+c*d")
print("STEP BY STEP  a = b + c * d"); print("\n".join(f"  {i}. {m}" for i,m in enumerate(log,1)))
print("\nPARSE TREE"); 
for n in walk(t): n.val.clear()
print(text(t)); print("\nAST:", ast)
draw(t, "parse")
out = ["digraph G{node[shape=box,style=rounded,fontname=Helvetica];"]; c = [0]
def d(a):
    k = c[0]; c[0] += 1; out.append(f'n{k}[label="{a.op}"];')
    for x in (a.l, a.r):
        if x: out.append(f"n{k}->n{d(x)};")
    return k
d(ast); open("ast.dot","w").write("\n".join(out)+"}"); subprocess.run(["dot","-Tpng","-Gdpi=140","ast.dot","-o","outputs/ast.png"],check=True)
print("\nNODE COUNTS (parse tree counts every non-terminal and terminal leaf)")
print(f"  {'input':<22}{'parse':<7}{'AST':<6}{'ratio':<7}same AST top-down")
rows = []
for s in ("a=b","a=b+c","a=b+c*d","a=b+c*d+e","a=b+c*d+e*f","a=b+c*d+e*f+g","a=(b+c)*(d+e)*f","a=((((b))))"):
    log.clear(); t, ast = bottom_up(s); p = sum(1 for _ in walk(t)); q = size(ast); rows.append((s,p,q))
    print(f"  {s:<22}{p:<7}{q:<6}{p/q:<7.2f}{str(ast) == str(top_down(s))}")
rng = random.Random(1)
def rexp(d):
    if d > 4 or rng.random() < .3: return rng.choice("abcde")
    e = rexp(d+1) + rng.choice("+-*/") + rexp(d+1); return f"({e})" if rng.random() < .5 else e
print("  500 random inputs: top-down and bottom-up ASTs identical:", sum(str(bottom_up("x="+e)[1]) == str(top_down("x="+e)) for e in (rexp(0) for _ in range(500))), "/ 500")
sys.setrecursionlimit(20000)
print("\nMEMORY HELD (tracemalloc)")
mem = []
for n in (10,100,500,1000):
    s = "x=" + "+".join("a*b" for _ in range(n)); log.clear()
    tracemalloc.start(); t = parse(G, lex(s)); tree_b = tracemalloc.get_traced_memory()[0]; tracemalloc.stop()
    tracemalloc.start(); a = top_down(s); ast_b = tracemalloc.get_traced_memory()[0]; tracemalloc.stop()
    mem.append((n, sum(1 for _ in walk(t)), size(a), tree_b/1024, ast_b/1024))
    print(f"  terms={n:<5} parse nodes={mem[-1][1]:<6} AST nodes={mem[-1][2]:<6} parse tree {tree_b/1024:8.1f} KB   AST {ast_b/1024:7.1f} KB")
plt.figure(figsize=(7,3.2)); x=range(len(rows)); plt.plot(x,[r[1] for r in rows],"o-",label="parse tree"); plt.plot(x,[r[2] for r in rows],"s-",label="AST")
plt.xticks(x,[r[0] for r in rows],rotation=25,ha="right",fontsize=8); plt.ylabel("nodes"); plt.legend(); plt.tight_layout(); plt.savefig("outputs/growth.png",dpi=150)
```

**Task06/q6.py**

```
import re
from toolkit import Grammar, lr_parse
from engine import *
M = Grammar('''D -> T M L
T -> int | float
M -> ε
L -> L , id | id''')
print("LALR(1) conflicts in marker grammar:", len(M.conflicts("lalr")[1]))
def stack_trace(src):
    toks = [(w if w in ("int","float",",") else "id", w) for w in re.findall(r"\w+|,", src)]
    ok, rows, _ = lr_parse(M, [k for k,_ in toks], "lalr"); assert ok
    val, i, table = [], 0, {}
    print(f"  {'stack (symbol{attribute})':<40}{'input':<14}action")
    for _, _, rest, action in rows:
        cfg = " ".join(s + (f"{{{a}}}" if a else "") for s,a in val) or "-"
        words = " ".join(w for _,w in toks[i:]) + " $"; note = action
        if action.startswith("shift"):
            val.append((toks[i][1] if toks[i][0] != "id" else "id", toks[i][1] if toks[i][0]=="id" else "")); i += 1; note = "shift"
        elif action.startswith("reduce"):
            h, body = action[7:].split(" → "); n = 0 if body == "ε" else len(body.split()); a = ""
            if h == "T": a = {"int":"integer","float":"real"}[body]
            elif h == "M": a = val[-1][1]; note += f"   M.in = val[top] = {a}"
            elif h == "L":
                marker = val[-n-1]; assert marker[0] == "M"
                name = val[-1][1]; table[name] = marker[1]; note += f"   addType({name}, val[top-{n}].in = {marker[1]})"
            if n: del val[-n:]
            val.append((h, a))
        print(f"  {cfg:<40}{words:<14}{note}")
    print("  symbol table:", table)
print("\nSTACK for int x , y"); stack_trace("int x , y")
print("\nWHEN IT FAILS: right-recursive L -> id , L | id  (position of T below the handle)")
for n in (1,2,3,5):
    print(f"  {n} identifier(s): first reduction L -> id happens with T {2*n-1} slot(s) below the top -> depth depends on input")
g = Grammar('''S -> a A C | b A B C
A -> x
B -> y
C -> c''')
print("\n  S -> a A C | b A B C ; C.s = f(A.s): A is at top-1 in one context and top-2 in the other.")
m = Grammar('''L -> L , id | M id
M -> ε''')
r = Grammar('''S -> M a b | N a c
M -> ε
N -> ε''')
print("  marker-induced conflict example  S -> M a b | N a c :", len(r.conflicts("lalr")[1]), "conflicting cell(s)")
# ---- three-address code ----
E = Grammar('''S -> id = E
E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( E ) | id''')
def tac(src):
    toks = [("id" if w.isalnum() else w, w) for w in re.findall(r"\w+|\S", src)]
    count = [0]
    def newTemp(): count[0] += 1; return f"t{count[0]}"
    t = parse(E, toks)
    def post(n):
        for k in n.kids: post(k)
        if n.prod is None: return
        h, b = E.P[n.prod]; k = n.kids
        if h == "S": n.val["code"] = k[2].val["code"] + [f"{k[0].lex} = {k[2].val['addr']}"]
        elif len(b) == 3 and b[1] in "+-*/":
            n.val["addr"] = newTemp()
            n.val["code"] = k[0].val["code"] + k[2].val["code"] + [f"{n.val['addr']} = {k[0].val['addr']} {b[1]} {k[2].val['addr']}"]
        elif b == ("id",): n.val["addr"], n.val["code"] = k[0].lex, []
        else:
            c = k[1] if b[0] == "(" else k[0]; n.val["addr"], n.val["code"] = c.val["addr"], c.val["code"]
    post(t); return t, t.val["code"]
t, code = tac("x = a + b * c - d"); print("\nTHREE-ADDRESS CODE  x = a + b * c - d"); print("\n".join("  "+c for c in code))
for n in walk(t): n.val.pop("code", None)
draw(t, "tac_tree")
def if_else(cond, s1, s2):
    n = [0]
    def newLabel(): n[0] += 1; return f"L{n[0]}"
    snext = newLabel(); btrue, bfalse = newLabel(), newLabel()     # all three are passed DOWN
    bcode = [f"if {cond} goto {btrue}", f"goto {bfalse}"]
    return snext, btrue, bfalse, bcode + [f"{btrue}:"] + tac(s1)[1] + [f"goto {snext}", f"{bfalse}:"] + tac(s2)[1] + [f"{snext}:"]
sn, bt, bf, code = if_else("a < b", "x = y + z", "x = w")
print(f"\nIF-ELSE  if (a < b) x = y + z; else x = w;    S.next={sn} B.true={bt} B.false={bf}"); print("\n".join("  "+c for c in code))
print("\nCONCATENATION ORDER: executing the code with a=2 b=3 c=4 d=1")
good = tac("x = a + b * c - d")[1]
for label, seq in (("correct order", good), ("first two lines swapped", [good[1], good[0]] + good[2:])):
    env = dict(a=2,b=3,c=4,d=1)
    try:
        for line in seq: exec(line, {}, env)
        print(f"  {label:<26} x = {env['x']}")
    except NameError as e: print(f"  {label:<26} fails: {e}")
```

**Task07/minilang.py**

```
"""MiniLang: one-pass syntax-directed translator (L-attributed) with a two-pass baseline."""
import re
from engine import Node

class _Sink(list):
    def append(self, x): pass
class Slim:
    """used when the tree is not wanted: holds only the live synthesized attributes"""
    __slots__ = ("place", "val_type", "val")
    kids = _Sink()
    lex = None
class MiniLang:
    def __init__(s, src, trace=True):
        s.t = re.findall(r"\d+\.\d+|\d+|\w+|<=|>=|==|!=|\S", src) + ["$"]
        s.i = s.nt = s.nl = 0; s.sym = {}; s.errors = []; s.code = []
        s.trace = trace; s.attrs = []; s.deps = []
    # ----- helpers -----
    def peek(s): return s.t[s.i]
    def eat(s, x=None):
        w = s.t[s.i]
        if x and w != x: raise SyntaxError(f"token {s.i+1}: expected '{x}', found '{w}'")
        s.i += 1; return w
    def newTemp(s): s.nt += 1; return f"t{s.nt}"
    def newLabel(s): s.nl += 1; return f"L{s.nl}"
    def emit(s, line): s.code.append(line)
    def node(s, sym, kids=(), lex=None):
        if s.trace: return Node(sym, kids, lex)
        n = Slim(); n.val = None
        return n
    def set(s, n, a, v, deps=()):
        """set attribute n.a = v and record what it depends on (for the dependency graph)"""
        if s.trace:
            n.val[a] = v; s.attrs.append((n, a)); s.deps += [(d, (n, a)) for d in deps]
        return (n, a)
    def error(s, m): s.errors.append(m)
    # ----- declarations -----
    def decl(s):
        d = s.node("decl"); word = s.eat(); ty = s.node("type", lex=word); d.kids.append(ty)
        s.set(ty, "lexval", word); s.set(d, "in", word, [(ty, "lexval")])
        prev = d
        while True:
            name = s.eat()
            if not re.fullmatch(r"[A-Za-z_]\w*", name): raise SyntaxError(f"identifier expected, found '{name}'")
            n = s.node("id", lex=name); d.kids.append(n)
            s.set(n, "in", word, [(prev, "in")]); prev = n
            if name in s.sym: s.error(f"duplicate declaration of '{name}'")
            else: s.sym[name] = word
            s.set(n, "entry", name, [(n, "in")])
            if s.peek() != ",": break
            s.eat(",")
        s.eat(";"); return d
    # ----- expressions (synthesized place, type) -----
    def widen(s, place, ty, want):
        if ty == "int" and want == "float":
            t = s.newTemp(); s.emit(f"{t} = inttofloat {place}"); return t
        return place
    def binary(s, sub, ops):
        left = sub()
        while s.peek() in ops:
            op = s.eat(); right = sub()
            lt, rt = left.val_type, right.val_type
            ty = "error" if "error" in (lt, rt) else "float" if "float" in (lt, rt) else "int"
            a, b = s.widen(left.place, lt, ty), s.widen(right.place, rt, ty)
            t = s.newTemp(); s.emit(f"{t} = {a} {op} {b}")
            n = s.node("expr", [left, s.node(op, lex=op), right]); s.done(n, t, ty, [left, right]); left = n
        return left
    def done(s, n, place, ty, kids=()):
        n.place, n.val_type = place, ty
        s.set(n, "type", ty, [(k, "type") for k in kids]); s.set(n, "place", place, [(k, "place") for k in kids])
        return n
    def expr(s): return s.binary(s.term, ("+", "-"))
    def term(s): return s.binary(s.factor, ("*", "/"))
    def factor(s):
        w = s.eat()
        if w == "(": e = s.expr(); s.eat(")"); return e
        if re.fullmatch(r"\d+(\.\d+)?", w): return s.done(s.node("num", lex=w), w, "float" if "." in w else "int")
        if not re.fullmatch(r"[A-Za-z_]\w*", w): raise SyntaxError(f"operand expected, found '{w}'")
        if w not in s.sym: s.error(f"undeclared variable '{w}'")
        return s.done(s.node("id", lex=w), w, s.sym.get(w, "error"))
    # ----- conditions and statements (inherited true/false/next) -----
    def cond(s, n, true, false):
        a = s.expr(); op = s.eat()
        if op not in ("<", ">", "<=", ">=", "==", "!="): raise SyntaxError(f"relational operator expected, found '{op}'")
        b = s.expr()
        ty = "float" if "float" in (a.val_type, b.val_type) else "int"
        x, y = s.widen(a.place, a.val_type, ty), s.widen(b.place, b.val_type, ty)
        c = s.node("cond", [a, s.node(op, lex=op), b])
        s.set(c, "true", true, [(n, "next")]); s.set(c, "false", false, [(n, "next")])
        s.emit(f"if {x} {op} {y} goto {true}"); s.emit(f"goto {false}"); return c
    def stmt(s, parent, nxt):
        """nxt = S.next, inherited from the parent"""
        w = s.peek()
        if w in ("int", "float"): d = s.decl(); s.set(d, "next", nxt, [(parent, "next")]); return d
        n = s.node({"if": "if", "while": "while", "{": "block"}.get(w, "assign"))
        s.set(n, "next", nxt, [(parent, "next")])
        if w == "{":
            s.eat()
            while s.peek() != "}": n.kids.append(s.sequence(n, nxt))
            s.eat()
        elif w == "if":
            s.eat(); s.eat("("); t, f = s.newLabel(), s.newLabel()
            n.kids.append(s.cond(n, t, f)); s.eat(")"); s.emit(f"{t}:")
            n.kids.append(s.stmt(n, nxt))
            if s.peek() == "else":
                s.eat(); s.emit(f"goto {nxt}"); s.emit(f"{f}:"); n.kids.append(s.stmt(n, nxt))
            else: s.emit(f"goto {nxt}"); s.emit(f"{f}:")
        elif w == "while":
            s.eat(); s.eat("("); begin, t = s.newLabel(), s.newLabel()
            s.emit(f"{begin}:"); n.kids.append(s.cond(n, t, nxt)); s.eat(")"); s.emit(f"{t}:")
            body = s.stmt(n, begin); n.kids.append(body); s.emit(f"goto {begin}")
        else:
            name = s.eat()
            if not re.fullmatch(r"[A-Za-z_]\w*", name): raise SyntaxError(f"statement expected, found '{name}'")
            if name not in s.sym: s.error(f"undeclared variable '{name}'")
            s.eat("="); e = s.expr(); s.eat(";")
            want = s.sym.get(name, "error"); place = e.place
            if want == "int" and e.val_type == "float": s.error(f"type error: cannot assign float to int '{name}'")
            else: place = s.widen(place, e.val_type, want)
            s.emit(f"{name} = {place}")
            if s.trace: n.kids = [s.node("id", lex=name), e]
        return n
    def sequence(s, parent, nxt):
        """one statement of a list: a control statement gets a fresh S.next, placed right after it"""
        if s.peek() in ("if", "while"):
            after = s.newLabel(); n = s.stmt(parent, after); s.emit(f"{after}:"); return n
        return s.stmt(parent, nxt)
    def translate(s):
        root = s.node("program"); end = "Lend"; s.set(root, "next", end)
        while s.peek() != "$": root.kids.append(s.sequence(root, end))
        s.emit(f"{end}:"); return root

class TwoPass(MiniLang):
    """baseline: pass 1 parses and stores the tree, pass 2 walks it again to translate"""
    def build(s):
        t = s.t; s.pos = 0
        def peek(): return t[s.pos]
        def eat():
            s.pos += 1; return t[s.pos-1]
        def binary(sub, ops):
            l = sub()
            while peek() in ops: o = eat(); l = ("bin", o, l, sub())
            return l
        def expr(): return binary(term, ("+","-"))
        def term(): return binary(factor, ("*","/"))
        def factor():
            w = eat()
            if w == "(": e = expr(); eat(); return e
            return ("leaf", w)
        def cond(): a = expr(); o = eat(); return (o, a, expr())
        def stmt():
            w = peek()
            if w in ("int","float"):
                eat(); names = [eat()]
                while eat() == ",": names.append(eat())
                return ("decl", w, names)
            if w == "{":
                eat(); body = []
                while peek() != "}": body.append(stmt())
                eat(); return ("block", body)
            if w == "if":
                eat(); eat(); c = cond(); eat(); a = stmt()
                if peek() == "else": eat(); return ("if", c, a, stmt())
                return ("if", c, a, None)
            if w == "while": eat(); eat(); c = cond(); eat(); return ("while", c, stmt())
            n = eat(); eat(); e = expr(); eat(); return ("assign", n, e)
        out = []
        while peek() != "$": out.append(stmt())
        return out
    def walk_expr(s, e):
        if e[0] == "leaf":
            w = e[1]
            if w[0].isdigit(): return w, "float" if "." in w else "int"
            if w not in s.sym: s.error(f"undeclared variable '{w}'")
            return w, s.sym.get(w, "error")
        a, lt = s.walk_expr(e[2]); b, rt = s.walk_expr(e[3])
        ty = "error" if "error" in (lt, rt) else "float" if "float" in (lt, rt) else "int"
        a, b = s.widen(a, lt, ty), s.widen(b, rt, ty); t = s.newTemp(); s.emit(f"{t} = {a} {e[1]} {b}"); return t, ty
    def walk_cond(s, c, true, false):
        a, at = s.walk_expr(c[1]); b, bt = s.walk_expr(c[2]); ty = "float" if "float" in (at,bt) else "int"
        a, b = s.widen(a, at, ty), s.widen(b, bt, ty); s.emit(f"if {a} {c[0]} {b} goto {true}"); s.emit(f"goto {false}")
    def walk_stmt(s, n, nxt):
        k = n[0]
        if k == "decl":
            for x in n[2]:
                if x in s.sym: s.error(f"duplicate declaration of '{x}'")
                else: s.sym[x] = n[1]
        elif k == "block":
            for c in n[1]: s.walk_seq(c, nxt)
        elif k == "if":
            t, f = s.newLabel(), s.newLabel(); s.walk_cond(n[1], t, f); s.emit(f"{t}:"); s.walk_stmt(n[2], nxt)
            s.emit(f"goto {nxt}"); s.emit(f"{f}:")
            if n[3]: s.walk_stmt(n[3], nxt)
        elif k == "while":
            begin, t = s.newLabel(), s.newLabel(); s.emit(f"{begin}:"); s.walk_cond(n[1], t, nxt); s.emit(f"{t}:")
            s.walk_stmt(n[2], begin); s.emit(f"goto {begin}")
        else:
            if n[1] not in s.sym: s.error(f"undeclared variable '{n[1]}'")
            p, ty = s.walk_expr(n[2]); want = s.sym.get(n[1], "error")
            if want == "int" and ty == "float": s.error(f"type error: cannot assign float to int '{n[1]}'")
            else: p = s.widen(p, ty, want)
            s.emit(f"{n[1]} = {p}")
    def walk_seq(s, n, nxt):
        if n[0] in ("if","while"): after = s.newLabel(); s.walk_stmt(n, after); s.emit(f"{after}:")
        else: s.walk_stmt(n, nxt)
    def translate(s):
        tree = s.build()
        for n in tree: s.walk_seq(n, "Lend")
        s.emit("Lend:"); return tree
```

**Task07/q7.py**

```
import time, tracemalloc, subprocess
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from engine import text, draw, topo, walk
from minilang import MiniLang, TwoPass
PROG = """int a, b;
float x;
a = 3;
b = a * 2 + 1;
x = a + b * 2.5;
if (a < b) { a = a + 1; } else b = b - 1;
while (a > 0) a = a - 1;
"""
def run(src, cls=MiniLang, trace=True):
    m = cls(src, trace); tree = m.translate(); return m, tree
def tac_exec(code, limit=10000):
    """tiny interpreter for the generated code, so correctness is checked by running it"""
    lab = {l[:-1]: i for i, l in enumerate(code) if l.endswith(":")}; env = {}; pc = 0
    val = lambda w: env[w] if w in env else float(w) if "." in w else int(w)
    for _ in range(limit):
        if pc >= len(code): return env
        p = code[pc].split(); pc += 1
        if p[0] == "goto": pc = lab[p[1]]
        elif p[0] == "if":
            if eval(f"{val(p[1])} {p[2]} {val(p[3])}"): pc = lab[p[5]]
        elif len(p) == 3: env[p[0]] = val(p[2])
        elif len(p) == 4: env[p[0]] = float(val(p[3]))
        elif len(p) == 5:
            a, b = val(p[2]), val(p[4]); op = p[3]
            env[p[0]] = a+b if op=="+" else a-b if op=="-" else a*b if op=="*" else (a//b if isinstance(a,int) else a/b)
    raise RuntimeError("did not stop")
m, tree = run(PROG)
print("SOURCE\n" + PROG); print("SYMBOL TABLE:", m.sym); print("ERRORS:", m.errors or "none")
print("\nTHREE-ADDRESS CODE\n" + "\n".join("  "+c for c in m.code))
print("\nANNOTATED PARSE TREE"); print(text(tree))
nodes = {k: None for k in m.attrs}
missing = [d for d, _ in m.deps if d not in nodes]
order = topo(nodes, [(a,b) for a,b in m.deps if a in nodes])
print(f"\nDEPENDENCY GRAPH: {len(nodes)} attribute instances, {len(m.deps)} edges, unresolved dependencies: {len(missing)}")
print(f"  topological order exists: {len(order) == len(nodes)} (so no cycle)")
pos = {k: i for i,k in enumerate(m.attrs)}
print("  every edge points forward in one left-to-right pass:", all(pos[a] < pos[b] for a,b in m.deps))
ids = {n: i for i, n in enumerate(dict.fromkeys(n for n,_ in m.attrs))}
out = ["digraph G{rankdir=LR;ranksep=.4;nodesep=.08;node[shape=record,fontname=Helvetica,fontsize=10];"]
for n,i in ids.items():
    lab = n.sym if n.lex is None else f"{n.sym} {n.lex}"
    lab = lab.replace("<","\\<").replace(">","\\>")
    out.append(f'n{i}[label="{lab}|' + "|".join(f"<{a}>{a}={v} ({pos[n,a]+1})" for (x,a),v in [((x,a),x.val[a]) for x,a in m.attrs if x is n]) + '"];')
out += [f"n{ids[a[0]]}:{a[1]}->n{ids[b[0]]}:{b[1]};" for a,b in m.deps]
open("fulldep.dot","w").write("\n".join(out)+"}"); subprocess.run(["dot","-Tpng","-Gdpi=110","fulldep.dot","-o","outputs/fulldep.png"],check=True)
env = tac_exec(m.code); print("\nRUNNING THE GENERATED CODE:", {k: env[k] for k in ("a","b","x")})
print("\nTEST CASES")
T = [("valid nested",  "int i,j,s; i=0; s=0; while(i<3){ j=0; while(j<i){ if(j==1) s=s+10; else s=s+1; j=j+1; } i=i+1; }", {"s": 12}, []),
 ("if without else", "int a; a=5; if(a>3) a=a*2; a=a+1;", {"a": 11}, []),
 ("int to float",    "float f; int k; k=3; f=k+1;", {"f": 4.0}, []),
 ("duplicate",       "int a; float a;", None, ["duplicate"]),
 ("undeclared",      "int a; a = b + 1;", None, ["undeclared"]),
 ("float to int",    "int c; c = 2.5;", None, ["type error"]),
 ("three errors",    "int a; int a; b = 1; a = 1.5;", None, ["duplicate","undeclared","type error"]),
 ("syntax error",    "int a; a = ;", None, ["syntax"])]
for name, src, want, errs in T:
    try:
        x,_ = run(src); got = x.errors
        ok = len(got) == len(errs) and all(e in g for e,g in zip(errs,got))
        if want: e = tac_exec(x.code); ok &= all(e[k] == v for k,v in want.items())
        y,_ = run(src, TwoPass); ok &= y.code == x.code and sorted(y.errors) == sorted(got)
        print(f"  {name:<17}{'PASS' if ok else 'FAIL'}  {want or ''} {got}")
    except SyntaxError as e: print(f"  {name:<17}{'PASS' if errs==['syntax'] else 'FAIL'}  {e}")
print("\nONE-PASS vs TWO-PASS (best of 5; peak memory by tracemalloc, token list excluded)")
print(f"  {'statements':<11}{'tokens':<9}{'TAC lines':<11}{'one-pass ms':<13}{'two-pass ms':<13}{'one-pass MB':<13}{'two-pass MB':<13}same code")
data = []
for n in (100,1000,10000,50000):
    src = "int a,b; " + "a = b + a * 2; if (a < 10) b = a + 1; else b = 0; " * (n//2)
    res = []
    for cls in (MiniLang, TwoPass):
        best = 1e9
        for _ in range(5):
            x = cls(src, False); a = time.perf_counter(); x.translate(); best = min(best, time.perf_counter()-a)
        y = cls(src, False); tracemalloc.start(); y.translate(); mem = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
        res.append((best*1000, mem/1e6, x))
    data.append((len(res[0][2].t)-1, res[0][0], res[1][0]))
    print(f"  {n:<11}{data[-1][0]:<9}{len(res[0][2].code):<11}{res[0][0]:<13.2f}{res[1][0]:<13.2f}{res[0][1]:<13.2f}{res[1][1]:<13.2f}{res[0][2].code == res[1][2].code}")
tk,a,b = zip(*data); plt.figure(figsize=(6,3.2)); plt.loglog(tk,a,"o-",label="one-pass SDT"); plt.loglog(tk,b,"s-",label="two-pass baseline")
plt.xlabel("tokens"); plt.ylabel("ms"); plt.legend(); plt.grid(True); plt.tight_layout(); plt.savefig("outputs/timing.png",dpi=150)
```

# Appendix B. Program output

**Q1**

```
ANNOTATED PARSE TREE  3*(4+5)-6/2   value=24 height=7 nodes=27 val-evaluations=16
E  [height=7 val=24]
|- E  [height=6 val=27]
|  `- T  [height=5 val=27]
|     |- T  [height=1 val=3]
|     |  `- F  [height=0 val=3]
|     |     `- digit(3)
|     |- *
|     `- F  [height=4 val=9]
|        |- (
|        |- E  [height=3 val=9]
|        |  |- E  [height=2 val=4]
|        |  |  `- T  [height=1 val=4]
|        |  |     `- F  [height=0 val=4]
|        |  |        `- digit(4)
|        |  |- +
|        |  `- T  [height=1 val=5]
|        |     `- F  [height=0 val=5]
|        |        `- digit(5)
|        `- )
|- -
`- T  [height=2 val=3]
   |- T  [height=1 val=6]
   |  `- F  [height=0 val=6]
   |     `- digit(6)
   |- /
   `- F  [height=0 val=2]
      `- digit(2)

VALIDATION (hand value worked before running)
expression       hand    program  height  tree nodes  val evals  result
7                7       7        2       4           3          PASS  
1+2*3            7       7        3       13          8          PASS  
(1+2)*3          9       9        7       18          11         PASS  
9-4-2            3       3        4       14          9          PASS  
8/4/2            1       1        4       12          7          PASS  
2*(3+4)-5        9       9        7       23          14         PASS  
((2+3)*(4-1))/5  3       3        11      37          22         PASS  
6/2+3*4-1        14      14       5       22          13         PASS  
3*(4+5)-6/2      24      24       7       27          16         PASS  
1+               reject  reject   -       -           -          PASS  
(3+4             reject  reject   -       -           -          PASS  
2a               reject  reject   -       -           -          PASS  

CHAIN 1+1+...  : growth with number of terms n
n   tokens  L height  L nodes  L evals  R height  R nodes
1   1       2         4        3        3         6      
2   3       3         9        6        4         12     
3   5       4         14       9        5         18     
4   7       5         19       12       6         24     
5   9       6         24       15       7         30     
6   11      7         29       18       8         36     
8   15      9         39       24       10        48     
10  19      11        49       30       12        60     
20  39      21        99       60       22        120    
40  79      41        199      120      42        240    

LEFT vs RIGHT recursive grammar, same expressions
expression   value L/R  height L/R  nodes L/R
7            7/7        2/3         4/6      
1+2*3        7/7        3/5         13/16    
(1+2)*3      9/9        7/7         18/23    
9-4-2        3/3        4/5         14/18    
8/4/2        1/1        4/5         12/14    
2*(3+4)-5    9/9        7/8         23/29    
3*(4+5)-6/2  24/24      7/8         27/33    
```

**Q2**

```
ANNOTATED PARSE TREE  float a, b, c
D
|- T  [type=real]
|  `- float
`- L  [in=real]
   |- L  [in=real]
   |  |- L  [in=real]
   |  |  `- id(a)  [entry=added]
   |  |- ,
   |  `- id(b)  [entry=added]
   |- ,
   `- id(c)  [entry=added]
actions: addType(a,real); addType(b,real); addType(c,real)
symbol table: {'a': 'real', 'b': 'real', 'c': 'real'}

TEST CASES
  int x , y          table={'x': 'integer', 'y': 'integer'} errors=[]
  float a , b        table={'a': 'real', 'b': 'real'} errors=[]
  int a , a          table={'a': 'integer'} errors=["error: 'a' redeclared"]
  float p , p , q    table={'p': 'real', 'q': 'real'} errors=["error: 'p' redeclared"]
  int m              table={'m': 'integer'} errors=[]
  float , a          rejected: ERROR at token 2 ','
  int a b            rejected: ERROR at token 3 'id'

UNDECLARED USE
  lookup(x) -> integer
  lookup(z) -> error: undeclared identifier

ACTION RUN BEFORE L.in IS COMPUTED
  evaluation fails: attribute in has no value (the rule L.in = T.type was removed)

RIGHT-RECURSIVE  D -> T L ; L -> id R ; R -> , id R | ε   (float a, b, c)
D
|- T  [type=real]
|  `- float
`- L  [in=real]
   |- id(a)  [entry=added]
   `- R  [in=real]
      |- ,
      |- id(b)  [entry=added]
      `- R  [in=real]
         |- ,
         |- id(c)  [entry=added]
         `- R  [in=real]
symbol table: {'a': 'real', 'b': 'real', 'c': 'real'}
```

**Q3**

```
DEPENDENCY GRAPH  float a, b: 7 attribute instances, 6 edges
  edges: T.type→L1.in, L1.in→L2.in, id2(b).lexval→id2(b).entry, L1.in→id2(b).entry, id1(a).lexval→id1(a).entry, L2.in→id1(a).entry
  order A: T.type , L1.in , L2.in , id1(a).lexval , id1(a).entry , id2(b).lexval , id2(b).entry
  order B: id2(b).lexval , id1(a).lexval , T.type , L1.in , id2(b).entry , L2.in , id1(a).entry
  valid orders: 66
  distinct symbol tables over all orders: 1 {(('a', 'real'), ('b', 'real'))}

DEPENDENCY GRAPH  2+3*4: 11 attribute instances, 10 edges
  edges: E2.val→E1.val, T2.val→E1.val, T1.val→E2.val, F1.val→T1.val, digit1(2).lexval→F1.val, T3.val→T2.val, F3.val→T2.val, F2.val→T3.val, digit2(3).lexval→F2.val, digit3(4).lexval→F3.val
  order A: digit1(2).lexval , F1.val , T1.val , E2.val , digit2(3).lexval , F2.val , T3.val , digit3(4).lexval , F3.val , T2.val , E1.val
  order B: digit3(4).lexval , F3.val , digit2(3).lexval , F2.val , T3.val , T2.val , digit1(2).lexval , F1.val , T1.val , E2.val , E1.val
  valid orders enumerated (cap 2000): 2000; root value over 200 of them: {14}

CYCLIC SDD:  A -> B   A.s = B.i ;  B.i = A.s + 1
   cycle detected in dependency graph
```

**Q4**

```
ACTION SEQUENCE for a + b * (c - d)
  reduce F → id       { print a }    output: a
  reduce T → F        (no output)    output: a
  reduce E → T        (no output)    output: a
  reduce F → id       { print b }    output: a b
  reduce T → F        (no output)    output: a b
  reduce F → id       { print c }    output: a b c
  reduce T → F        (no output)    output: a b c
  reduce E → T        (no output)    output: a b c
  reduce F → id       { print d }    output: a b c d
  reduce T → F        (no output)    output: a b c d
  reduce E → E - T    { print - }    output: a b c d -
  reduce F → ( E )    (no output)    output: a b c d -
  reduce T → T * F    { print * }    output: a b c d - *
  reduce E → E + T    { print + }    output: a b c d - * +

VERIFICATION
  infix         postfix                   expected                  actions  operators  result
  a+b*(c-d)     a b c d - * +             a b c d - * +             7        3          PASS
  a+b           a b +                     a b +                     3        1          PASS
  2+3*4         2 3 4 * +                 2 3 4 * +                 5        2          PASS
  (a+b)*c       a b + c *                 a b + c *                 5        2          PASS
  a-b-c         a b - c -                 a b - c -                 5        2          PASS
  a/b*c         a b / c *                 a b / c *                 5        2          PASS
  a-(b-c)       a b c - -                 a b c - -                 5        2          PASS
  ((a))         a                         a                         1        0          PASS
  a*b+c*d-e/f   a b * c d * + e f / -     a b * c d * + e f / -     11       5          PASS
  a+            rejected: ERROR at token 3 '$'
  a b           rejected: ERROR at token 2 'id'
  (a+b          rejected: ERROR at token 5 '$'

ACTIONS vs SIZE (a+a+...+a)
  operands=2    operators=1    actions=3
  operands=4    operators=3    actions=7
  operands=8    operators=7    actions=15
  operands=16   operators=15   actions=31
  operands=32   operators=31   actions=63
  operands=64   operators=63   actions=127

SAME ORDER AS Q1 EVALUATION
  a+b*(c-d): operators in postfix = - * + ; order of val combinations = - * +
  a*b+c*d-e/f: operators in postfix = * * + / - ; order of val combinations = * * + / -

RIGHT-RECURSIVE (top-down) scheme and MID-PRODUCTION action
  a+b          action after T: a b +              action before T: a + b
  a-b-c        action after T: a b - c -          action before T: a - b - c
  a+b*(c-d)    action after T: a b c d - * +      action before T: a + b * c - d

PARSE TREE WITH ACTION NODES for a + b * (c - d)  (#k = execution order)
E
|- E
|  `- T
|     `- F
|        |- id(a)
|        `- {print a} #1
|- +
|- T
|  |- T
|  |  `- F
|  |     |- id(b)
|  |     `- {print b} #2
|  |- *
|  |- F
|  |  |- (
|  |  |- E
|  |  |  |- E
|  |  |  |  `- T
|  |  |  |     `- F
|  |  |  |        |- id(c)
|  |  |  |        `- {print c} #3
|  |  |  |- -
|  |  |  |- T
|  |  |  |  `- F
|  |  |  |     |- id(d)
|  |  |  |     `- {print d} #4
|  |  |  `- {print -} #5
|  |  `- )
|  `- {print *} #6
`- {print +} #7
```

**Q5**

```
STEP BY STEP  a = b + c * d
  1. mkLeaf(id, b)
  2. mkLeaf(id, c)
  3. mkLeaf(id, d)
  4. mkNode('*', c, d)
  5. mkNode('+', b, (* c d))
  6. mkLeaf(id, a)
  7. mkNode('=', a, (+ b (* c d)))

PARSE TREE
S
|- id(a)
|- =
`- E
   |- E
   |  `- T
   |     `- F
   |        `- id(b)
   |- +
   `- T
      |- T
      |  `- F
      |     `- id(c)
      |- *
      `- F
         `- id(d)

AST: (= a (+ b (* c d)))

NODE COUNTS (parse tree counts every non-terminal and terminal leaf)
  input                 parse  AST   ratio  same AST top-down
  a=b                   7      3     2.33   True
  a=b+c                 12     5     2.40   True
  a=b+c*d               16     7     2.29   True
  a=b+c*d+e             21     9     2.33   True
  a=b+c*d+e*f           25     11    2.27   True
  a=b+c*d+e*f+g         30     13    2.31   True
  a=(b+c)*(d+e)*f       35     11    3.18   True
  a=((((b))))           27     3     9.00   True
  500 random inputs: top-down and bottom-up ASTs identical: 500 / 500

MEMORY HELD (tracemalloc)
  terms=10    parse nodes=92     AST nodes=41     parse tree     18.3 KB   AST     3.6 KB
  terms=100   parse nodes=902    AST nodes=401    parse tree    225.5 KB   AST    26.2 KB
  terms=500   parse nodes=4502   AST nodes=2001   parse tree   1217.9 KB   AST   126.2 KB
  terms=1000  parse nodes=9002   AST nodes=4001   parse tree   2475.6 KB   AST   360.5 KB
```

**Q6**

```
LALR(1) conflicts in marker grammar: 0

STACK for int x , y
  stack (symbol{attribute})               input         action
  -                                       int x , y $   shift
  int                                     x , y $       reduce T → int
  T{integer}                              x , y $       reduce M → ε   M.in = val[top] = integer
  T{integer} M{integer}                   x , y $       shift
  T{integer} M{integer} id{x}             , y $         reduce L → id   addType(x, val[top-1].in = integer)
  T{integer} M{integer} L                 , y $         shift
  T{integer} M{integer} L ,               y $           shift
  T{integer} M{integer} L , id{y}          $            reduce L → L , id   addType(y, val[top-3].in = integer)
  T{integer} M{integer} L                  $            reduce D → T M L
  D                                        $            accept
  symbol table: {'x': 'integer', 'y': 'integer'}

WHEN IT FAILS: right-recursive L -> id , L | id  (position of T below the handle)
  1 identifier(s): first reduction L -> id happens with T 1 slot(s) below the top -> depth depends on input
  2 identifier(s): first reduction L -> id happens with T 3 slot(s) below the top -> depth depends on input
  3 identifier(s): first reduction L -> id happens with T 5 slot(s) below the top -> depth depends on input
  5 identifier(s): first reduction L -> id happens with T 9 slot(s) below the top -> depth depends on input

  S -> a A C | b A B C ; C.s = f(A.s): A is at top-1 in one context and top-2 in the other.
  marker-induced conflict example  S -> M a b | N a c : 1 conflicting cell(s)

THREE-ADDRESS CODE  x = a + b * c - d
  t1 = b * c
  t2 = a + t1
  t3 = t2 - d
  x = t3

IF-ELSE  if (a < b) x = y + z; else x = w;    S.next=L1 B.true=L2 B.false=L3
  if a < b goto L2
  goto L3
  L2:
  t1 = y + z
  x = t1
  goto L1
  L3:
  x = w
  L1:

CONCATENATION ORDER: executing the code with a=2 b=3 c=4 d=1
  correct order              x = 13
  first two lines swapped    fails: name 't1' is not defined
```

**Q7**

```
SOURCE
int a, b;
float x;
a = 3;
b = a * 2 + 1;
x = a + b * 2.5;
if (a < b) { a = a + 1; } else b = b - 1;
while (a > 0) a = a - 1;

SYMBOL TABLE: {'a': 'int', 'b': 'int', 'x': 'float'}
ERRORS: none

THREE-ADDRESS CODE
  a = 3
  t1 = a * 2
  t2 = t1 + 1
  b = t2
  t3 = inttofloat b
  t4 = t3 * 2.5
  t5 = inttofloat a
  t6 = t5 + t4
  x = t6
  if a < b goto L2
  goto L3
  L2:
  t7 = a + 1
  a = t7
  goto L1
  L3:
  t8 = b - 1
  b = t8
  L1:
  L5:
  if a > 0 goto L6
  goto L4
  L6:
  t9 = a - 1
  a = t9
  goto L5
  L4:
  Lend:

ANNOTATED PARSE TREE
program  [next=Lend]
|- decl  [in=int next=Lend]
|  |- type(int)
|  |- id(a)  [in=int entry=a]
|  `- id(b)  [in=int entry=b]
|- decl  [in=float next=Lend]
|  |- type(float)
|  `- id(x)  [in=float entry=x]
|- assign  [next=Lend]
|  |- id(a)
|  `- num(3)  [type=int place=3]
|- assign  [next=Lend]
|  |- id(b)
|  `- expr  [type=int place=t2]
|     |- expr  [type=int place=t1]
|     |  |- id(a)  [type=int place=a]
|     |  |- *
|     |  `- num(2)  [type=int place=2]
|     |- +
|     `- num(1)  [type=int place=1]
|- assign  [next=Lend]
|  |- id(x)
|  `- expr  [type=float place=t6]
|     |- id(a)  [type=int place=a]
|     |- +
|     `- expr  [type=float place=t4]
|        |- id(b)  [type=int place=b]
|        |- *
|        `- num(2.5)  [type=float place=2.5]
|- if  [next=L1]
|  |- cond  [true=L2 false=L3]
|  |  |- id(a)  [type=int place=a]
|  |  |- <
|  |  `- id(b)  [type=int place=b]
|  |- block  [next=L1]
|  |  `- assign  [next=L1]
|  |     |- id(a)
|  |     `- expr  [type=int place=t7]
|  |        |- id(a)  [type=int place=a]
|  |        |- +
|  |        `- num(1)  [type=int place=1]
|  `- assign  [next=L1]
|     |- id(b)
|     `- expr  [type=int place=t8]
|        |- id(b)  [type=int place=b]
|        |- -
|        `- num(1)  [type=int place=1]
`- while  [next=L4]
   |- cond  [true=L6 false=L4]
   |  |- id(a)  [type=int place=a]
   |  |- >
   |  `- num(0)  [type=int place=0]
   `- assign  [next=L5]
      |- id(a)
      `- expr  [type=int place=t9]
         |- id(a)  [type=int place=a]
         |- -
         `- num(1)  [type=int place=1]

DEPENDENCY GRAPH: 74 attribute instances, 51 edges, unresolved dependencies: 0
  topological order exists: True (so no cycle)
  every edge points forward in one left-to-right pass: True

RUNNING THE GENERATED CODE: {'a': 0, 'b': 7, 'x': 20.5}

TEST CASES
  valid nested     PASS  {'s': 12} []
  if without else  PASS  {'a': 11} []
  int to float     PASS  {'f': 4.0} []
  duplicate        PASS   ["duplicate declaration of 'a'"]
  undeclared       PASS   ["undeclared variable 'b'"]
  float to int     PASS   ["type error: cannot assign float to int 'c'"]
  three errors     PASS   ["duplicate declaration of 'a'", "undeclared variable 'b'", "type error: cannot assign float to int 'a'"]
  syntax error     PASS  operand expected, found ';'

ONE-PASS vs TWO-PASS (best of 5; peak memory by tracemalloc, token list excluded)
  statements tokens   TAC lines  one-pass ms  two-pass ms  one-pass MB  two-pass MB  same code
  100        1255     601        0.97         0.35         0.04         0.04         True
  1000       12505    6001       9.75         3.70         0.36         0.48         True
  10000      125005   60001      98.47        41.71        3.60         8.26         True
  50000      625005   300001     493.25       388.96       18.26        43.12        True
```

