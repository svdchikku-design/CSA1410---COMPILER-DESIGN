---
title: "Assignment 2 (CO2): Syntax Analysis"
subtitle: "Compiler Design, Unit II · SIMATS Engineering"
---


|Field|Entry|
|---|---|
|Student name|Saai Vardhan D|
|Register number|192525205|
|Nature|Individual|
|Duration / marks|1 week / 50|

Each question follows the six steps: predict, investigate, design, trace, interpret, decide. Listings are in Appendix A and full program output in Appendix B.

# Q1. A rule language with exactly one meaning

**Predict.** A regular expression cannot recognise all valid rules. The deciding property is unbounded nesting: `((( x )))` needs matching parentheses, and by the pumping lemma the set of balanced strings is not regular.

**Investigate.** The lexer only classifies words. The parser takes the token stream, checks that the tokens form a legal structure, and outputs a tree (or calls actions). It records names in the symbol table, reports syntax errors with positions, and gives semantic analysis the structure it needs for type checks such as "a condition must be boolean".

**Design.** G = (V, T, P, S), with V = {S, M, U, C, D, K, R, E, T, F}, S the start symbol, T = {if, else, dose, (, ), ;, ||, &&, !, relop, +, -, *, /, id, num} and P:

```
S -> M | U
M -> if ( C ) M else M | dose E ;
U -> if ( C ) S | if ( C ) M else U
C -> C || D | D
D -> D && K | K
K -> ! K | R
R -> E relop E | E
E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( C ) | id | num
```

`else if` is simply an `if` in the else branch. Parentheses are shared by conditions and arithmetic, so semantic analysis checks that each sub-expression is boolean or numeric as required.

**Trace.** Sample rule `if ( id > num ) dose num * id ; else dose num ;`

Parse tree:

![](Task01/outputs/parse_tree.png){height=4.6in}

Leftmost and rightmost derivations:

```
LEFTMOST DERIVATION
  S
  => M
  => if ( C ) M else M
  => if ( D ) M else M
  => if ( K ) M else M
  => if ( R ) M else M
  => if ( E relop E ) M else M
  => if ( T relop E ) M else M
  => if ( F relop E ) M else M
  => if ( id relop E ) M else M
  => if ( id relop T ) M else M
  => if ( id relop F ) M else M
  => if ( id relop num ) M else M
  => if ( id relop num ) dose E ; else M
  => if ( id relop num ) dose T ; else M
  => if ( id relop num ) dose T * F ; else M
  => if ( id relop num ) dose F * F ; else M
  => if ( id relop num ) dose num * F ; else M
  => if ( id relop num ) dose num * id ; else M
  => if ( id relop num ) dose num * id ; else dose E ;
  => if ( id relop num ) dose num * id ; else dose T ;
  => if ( id relop num ) dose num * id ; else dose F ;
  => if ( id relop num ) dose num * id ; else dose num ;

RIGHTMOST DERIVATION
  S
  => M
  => if ( C ) M else M
  => if ( C ) M else dose E ;
  => if ( C ) M else dose T ;
  => if ( C ) M else dose F ;
  => if ( C ) M else dose num ;
  => if ( C ) dose E ; else dose num ;
  => if ( C ) dose T ; else dose num ;
  => if ( C ) dose T * F ; else dose num ;
  => if ( C ) dose T * id ; else dose num ;
  => if ( C ) dose F * id ; else dose num ;
  => if ( C ) dose num * id ; else dose num ;
  => if ( D ) dose num * id ; else dose num ;
  => if ( K ) dose num * id ; else dose num ;
  => if ( R ) dose num * id ; else dose num ;
  => if ( E relop E ) dose num * id ; else dose num ;
  => if ( E relop T ) dose num * id ; else dose num ;
  => if ( E relop F ) dose num * id ; else dose num ;
  => if ( E relop num ) dose num * id ; else dose num ;
  => if ( T relop num ) dose num * id ; else dose num ;
  => if ( F relop num ) dose num * id ; else dose num ;
  => if ( id relop num ) dose num * id ; else dose num ;
```

**Ambiguous first version:** `E -> E + E | E * E | num | id`. The string `2 * weight + 5` has two trees.

Tree A:

![](Task01/outputs/tree_A.png){height=1.6in}

Tree B:

![](Task01/outputs/tree_B.png){height=1.6in}


|weight|Tree A: (2*weight)+5|Tree B: 2*(weight+5)|Difference|
|---|---|---|---|
|40|85|90|5|
|70|145|150|5|

The repair is the layered E/T/F grammar above; the M/U split removes the second ambiguity. Table construction confirms it:

```
repaired grammar LR0  : 43 states, 14 conflicting table cells
repaired grammar SLR  : 43 states, 0 conflicting table cells
repaired grammar LALR : 43 states, 0 conflicting table cells
repaired grammar LR1  : 83 states, 0 conflicting table cells
```


```
TEST RULES
  PASS accept  if ( id >= num && ! id ) dose num * id + num ; else if ( id < num || id < num ) dose id / num ; else dose num ;
  PASS accept  if ( id ) if ( id ) dose num ; else dose num ;
  PASS accept  dose ( id + num ) * num ;
  PASS reject  if ( id >= ) dose num ;
  PASS reject  dose num
  PASS reject  if id dose num ;

TREE SIZE for the sample rule: parse tree 37 nodes, abstract syntax tree 10 nodes
```

**Interpret.** The prediction held. The same text can mean two different doses, which a pump cannot allow.

- **Precedence:** lower layers bind tighter: `!` above `&&` above `||`, and `*` `/` above `+` `-`. Left recursion (`E -> E - T`) gives left associativity, so 10-3-2 is 5 and 8/4/2 is 1. Swapping the C and D layers would make `a || b && c` mean `(a || b) && c`: with a true and c false the result flips from true to false.
- **Dangling else:** in `if (age<12) if (weight<40) dose weight/2; else dose 10;` the `else` can join either `if`. For age 20, one reading gives no dose statement and the other gives 10. It can be removed by the matched/unmatched grammar (used here) or by changing the language to require `endif` or braces. The second changes the language, so it was not used.
- **Proof:** the grammar has an LALR(1) table with no conflicts, and every LALR(1) grammar is unambiguous, so this is a proof and not only a failed search. In general, deciding whether a CFG is ambiguous is undecidable; a conflict-free table is a sufficient test, not a necessary one.

**Decide.** Build an abstract syntax tree. It is much smaller than the parse tree (10 nodes against the parse-tree count below) and can still be printed back for a pharmacist to audit, which evaluate-while-parsing cannot do, and evaluating while parsing could also act on a rule that later turns out to be malformed.

```
TREE SIZE for the sample rule: parse tree 37 nodes, abstract syntax tree 10 nodes
```

# Q2. Top-down parsing

**Predict.** The procedure for `B -> B or A` will call itself before reading any token and overflow the stack.

**Investigate.** The cause is **left recursion**: the first symbol of the body is the head, so no input is consumed between calls.


```
1. NAIVE procedure on 'bulk $': RecursionError after 998 nested calls, 0 tokens consumed
```

**Design: removing left recursion.** For `X -> X a1 | ... | X am | b1 | ... | bn`, write `X -> b1 X' | ... | bn X'` and `X' -> a1 X' | ... | am X' | ε`. Both generate one β followed by any number of α's, so the language is the same. The tree would lean right, so the parser uses a loop (`t = (op, t, A())`), which restores left associativity.

**Left factoring.** All three S productions start with `id`, so one token cannot choose. Move the common prefix out and decide later. L is factored the same way.

```
S  -> id S2                    B  -> A B1
S2 -> = B | ( L ) | [ B ] = B  B1 -> or A B1 | xor A B1 | ε
L  -> B L2                     A  -> N A1
L2 -> , L | ε                  A1 -> and N A1 | ε
                               N  -> not N | ( B ) | id
```

**FIRST and FOLLOW** (iteration tables; the last pass repeats the one before, which shows the fixed point):

```
4. FIRST iterations
 pass 1
  S     { id }
  S2    { ( = [ }
  L     {  }
  L2    { , ε }
  B     {  }
  B1    { or xor ε }
  A     {  }
  A1    { and ε }
  N     { ( id not }
 pass 2
  S     { id }
  S2    { ( = [ }
  L     {  }
  L2    { , ε }
  B     {  }
  B1    { or xor ε }
  A     { ( id not }
  A1    { and ε }
  N     { ( id not }
 pass 3
  S     { id }
  S2    { ( = [ }
  L     {  }
  L2    { , ε }
  B     { ( id not }
  B1    { or xor ε }
  A     { ( id not }
  A1    { and ε }
  N     { ( id not }
 pass 4
  S     { id }
  S2    { ( = [ }
  L     { ( id not }
  L2    { , ε }
  B     { ( id not }
  B1    { or xor ε }
  A     { ( id not }
  A1    { and ε }
  N     { ( id not }
 pass 5
  S     { id }
  S2    { ( = [ }
  L     { ( id not }
  L2    { , ε }
  B     { ( id not }
  B1    { or xor ε }
  A     { ( id not }
  A1    { and ε }
  N     { ( id not }
FOLLOW iterations
 pass 1
  S     { $ }
  S2    { $ }
  L     { ) }
  L2    { ) }
  B     { $ ) , ] }
  B1    { $ ) , ] }
  A     { $ ) , ] or xor }
  A1    { $ ) , ] or xor }
  N     { $ ) , ] and or xor }
 pass 2
  S     { $ }
  S2    { $ }
  L     { ) }
  L2    { ) }
  B     { $ ) , ] }
  B1    { $ ) , ] }
  A     { $ ) , ] or xor }
  A1    { $ ) , ] or xor }
  N     { $ ) , ] and or xor }
```

**Recursive descent pseudocode**

```
procedure B:  t = A();  while look in {or, xor}: op = eat(); t = (op, t, A())
              if look not in FOLLOW(B): error;  return t
procedure A:  t = N();  while look = and: eat(); t = (and, t, N());  return t
procedure N:  if look = not: eat(); return (not, N())
              if look = (  : eat(); t = B(); eat( ) ); return t
              return eat(id)
```

The statement procedures S, S2, L and L2 follow the same pattern from their table rows. The runnable code implements the B-language (B, A, N); the S-language is covered by the sets and table.

**Trace**

```
5. RECURSIVE DESCENT call trace for: urgent and ( fragile or not insured ) or bulk $
B()
  A()
    N()
      match urgent
    match and
    N()
      match (
      B()
        A()
          N()
            match fragile
        match or
        A()
          N()
            match not
            N()
              match insured
      match )
  match or
  A()
    N()
      match bulk
AST: ('or', ('and', 'urgent', ('or', 'fragile', ('not', 'insured'))), 'bulk')
left associativity of  a or b xor c or d : ('or', ('xor', ('or', 'a', 'b'), 'c'), 'd')
```

**LL(1) table and stack trace**

```
6. LL(1) PARSING TABLE (only filled entries)
  S  : [id] S→id S2
  S2 : [=] S2→= B;  [(] S2→( L );  [[] S2→[ B ] = B
  L  : [id] L→B L2;  [(] L→B L2;  [not] L→B L2
  L2 : [)] L2→ε;  [,] L2→, L
  B  : [id] B→A B1;  [(] B→A B1;  [not] B→A B1
  B1 : [)] B1→ε;  []] B1→ε;  [,] B1→ε;  [or] B1→or A B1;  [xor] B1→xor A B1;  [$] B1→ε
  A  : [id] A→N A1;  [(] A→N A1;  [not] A→N A1
  A1 : [)] A1→ε;  []] A1→ε;  [,] A1→ε;  [or] A1→ε;  [xor] A1→ε;  [and] A1→and N A1;  [$] A1→ε
  N  : [id] N→id;  [(] N→( B );  [not] N→not N
conflicting cells: 0

STACK PARSER trace (start symbol B)
Stack (top first)      Input                            Action
B $                    id and ( id or not id ) or id $  B → A B1
A B1 $                 id and ( id or not id ) or id $  A → N A1
N A1 B1 $              id and ( id or not id ) or id $  N → id
id A1 B1 $             id and ( id or not id ) or id $  match id
A1 B1 $                and ( id or not id ) or id $     A1 → and N A1
and N A1 B1 $          and ( id or not id ) or id $     match and
N A1 B1 $              ( id or not id ) or id $         N → ( B )
( B ) A1 B1 $          ( id or not id ) or id $         match (
B ) A1 B1 $            id or not id ) or id $           B → A B1
A B1 ) A1 B1 $         id or not id ) or id $           A → N A1
N A1 B1 ) A1 B1 $      id or not id ) or id $           N → id
id A1 B1 ) A1 B1 $     id or not id ) or id $           match id
A1 B1 ) A1 B1 $        or not id ) or id $              A1 → ε
B1 ) A1 B1 $           or not id ) or id $              B1 → or A B1
or A B1 ) A1 B1 $      or not id ) or id $              match or
A B1 ) A1 B1 $         not id ) or id $                 A → N A1
N A1 B1 ) A1 B1 $      not id ) or id $                 N → not N
not N A1 B1 ) A1 B1 $  not id ) or id $                 match not
N A1 B1 ) A1 B1 $      id ) or id $                     N → id
id A1 B1 ) A1 B1 $     id ) or id $                     match id
A1 B1 ) A1 B1 $        ) or id $                        A1 → ε
B1 ) A1 B1 $           ) or id $                        B1 → ε
) A1 B1 $              ) or id $                        match )
A1 B1 $                or id $                          A1 → ε
B1 $                   or id $                          B1 → or A B1
or A B1 $              or id $                          match or
A B1 $                 id $                             A → N A1
N A1 B1 $              id $                             N → id
id A1 B1 $             id $                             match id
A1 B1 $                $                                A1 → ε
B1 $                   $                                B1 → ε
$                      $                                accept
```

**Error input**

```
7. ERROR input: urgent and or bulk
Stack (top first)  Input           Action
B $                id and or id $  B → A B1
A B1 $             id and or id $  A → N A1
N A1 B1 $          id and or id $  N → id
id A1 B1 $         id and or id $  match id
A1 B1 $            and or id $     A1 → and N A1
and N A1 B1 $      and or id $     match and
N A1 B1 $          or id $         ERROR at token 3 'or'
```

**Interpret.** The error is detected at the third token, `or`, where N expects `not`, `(` or `id`: the first point at which the input stops being a prefix of any sentence.

**Backtracking cost.** For S alone, backtracking re-reads only `id`. The serious case is an unfactored rule inside nesting, such as `B -> A or B | A`, `A -> ( B ) | id`, where each level parses A twice:

```
BACKTRACKING calls of B for nesting depth n (predictive needs n+1)
  n=1   backtracking=3        predictive=2
  n=5   backtracking=63       predictive=6
  n=10  backtracking=2047     predictive=11
  n=15  backtracking=65535    predictive=16
  n=18  backtracking=524287   predictive=19
```

That is 2^(n+1) - 1 calls, which is unusable for large filters.

- **LL(1) conditions:** for any two alternatives of one non-terminal, their FIRST sets are disjoint, and if one derives ε, the FIRST of the other is disjoint from FOLLOW of the head. The transformed grammar has no cell with two entries, so it is LL(1). My counter-example `P -> i t P P2 | a`, `P2 -> e P | ε` puts two entries in [P2, e], so it is not.
- **What is lost:** readability and the left-leaning tree; the loop (or passing the left subtree down) rebuilds it.
- **Comparison:** recursive descent is faster in my measurements (Q7), easy to read and gives tailored messages, but uses the call stack. The table parser has a generic driver and a compact table, and must be regenerated when the grammar changes.

**Decide.** Top-down stays comfortable for calls (factor `id` again) and for `?:` (factor after the condition; make it right associative). It does not stay comfortable for user-defined infix operators, because precedence is fixed in the grammar layers; an operator-precedence loop driven by a table should handle expressions, as Q7 shows.

# Q3. Bottom-up parsing

**Predict.** The handles will be reduced in the reverse order of a rightmost derivation, always at the top of the stack.

**Investigate.** A handle is the substring whose reduction is the previous step of the rightmost derivation.


|Sentential form|Handle|Production|Why|
|---|---|---|---|
|id or id and id|first id|F → id|leftmost, must be reduced before 'or'|
|F or id and id|F|T → F||
|T or id and id|T|E → T|'or' follows|
|E or id and id|id|F → id||
|E or F and id|F|T → F|'and' binds tighter, so not E|
|E or T and id|id|F → id||
|E or T and F|T and F|T → T and F||
|E or T|E or T|E → E or T|end of input|
|E|||accept|

**Design.** Push each token (shift); when the top of the stack is a handle, pop it and push the head (reduce); accept when the stack holds E and the input is `$`.

**Trace**

```
SHIFT-REDUCE for  id or id and id
Stack          Input              Action
               id or id and id $  shift 5
id             or id and id $     reduce F → id
F              or id and id $     reduce T → F
T              or id and id $     reduce E → T
E              or id and id $     shift 6
E or           id and id $        shift 5
E or id        and id $           reduce F → id
E or F         and id $           reduce T → F
E or T         and id $           shift 7
E or T and     id $               shift 5
E or T and id  $                  reduce F → id
E or T and F   $                  reduce T → T and F
E or T         $                  reduce E → E or T
E              $                  accept
```

**Two conflicting grammars of my own**

```
shift/reduce:  E→E or E | id
  conflicts: {'state 4, lookahead or': ['s3', 'r1']}

reduce/reduce:  S→A | B ; A→id ; B→id
  conflicts: {'state 4, lookahead $': ['r4', 'r3']}
```

- `E -> E or E | id`: stack `$ E or E`, lookahead `or`. Both reducing and shifting are possible.
- `S -> A | B`, `A -> id`, `B -> id`: stack `$ id`, lookahead `$`. Reduce to A or to B?

**Precedence method.** Rules used for every entry, with priority `->` < `or` < `and` < `not`:

1. If the operators differ in priority, the higher one takes precedence (>), the lower yields (<).
2. Equal priority: `or` and `and` are left associative (>), `->` is right associative (<).
3. Before `id`, `(` or `not`, every operator yields (<). `id` and `)` take precedence over what follows them.
4. `(` yields to everything except `)`, where it is equal (=). Every operator takes precedence over `)` and `$`. `$` yields to all openers.

```
repeat: a = topmost terminal, b = next input
  if a = $ and b = $: accept
  if a < b or a = b: shift b
  if a > b: reduce the handle on top
  else: error
```


```
PRECEDENCE RELATION TABLE (row = terminal on stack, column = next input)
a\b  id   or  and  ->  not  (    )    $
id   err  >   >    >   err  err  >    >
or   <    >   <    >   <    <    >    >
and  <    >   >    >   <    <    >    >
->   <    <   <    <   <    <    >    >
not  <    >   >    >   <    <    >    >
(    <    <   <    <   <    <    =    err
)    err  >   >    >   err  err  >    >
$    <    <   <    <   <    <    err  acc
```


```
PARSE: id or id and id and id -> id -> id
Stack                                                       Input                                 Action
$                                                           id or id and id and id -> id -> id $  $ < id: shift
$ id                                                        or id and id and id -> id -> id $     id > or: reduce id
$ [id]                                                      or id and id and id -> id -> id $     $ < or: shift
$ [id] or                                                   id and id and id -> id -> id $        or < id: shift
$ [id] or id                                                and id and id -> id -> id $           id > and: reduce id
$ [id] or [id]                                              and id and id -> id -> id $           or < and: shift
$ [id] or [id] and                                          id and id -> id -> id $               and < id: shift
$ [id] or [id] and id                                       and id -> id -> id $                  id > and: reduce id
$ [id] or [id] and [id]                                     and id -> id -> id $                  and > and: reduce E and E
$ [id] or [[id] and [id]]                                   and id -> id -> id $                  or < and: shift
$ [id] or [[id] and [id]] and                               id -> id -> id $                      and < id: shift
$ [id] or [[id] and [id]] and id                            -> id -> id $                         id > ->: reduce id
$ [id] or [[id] and [id]] and [id]                          -> id -> id $                         and > ->: reduce E and E
$ [id] or [[[id] and [id]] and [id]]                        -> id -> id $                         or > ->: reduce E or E
$ [[id] or [[[id] and [id]] and [id]]]                      -> id -> id $                         $ < ->: shift
$ [[id] or [[[id] and [id]] and [id]]] ->                   id -> id $                            -> < id: shift
$ [[id] or [[[id] and [id]] and [id]]] -> id                -> id $                               id > ->: reduce id
$ [[id] or [[[id] and [id]] and [id]]] -> [id]              -> id $                               -> < ->: shift
$ [[id] or [[[id] and [id]] and [id]]] -> [id] ->           id $                                  -> < id: shift
$ [[id] or [[[id] and [id]] and [id]]] -> [id] -> id        $                                     id > $: reduce id
$ [[id] or [[[id] and [id]] and [id]]] -> [id] -> [id]      $                                     -> > $: reduce E -> E
$ [[id] or [[[id] and [id]] and [id]]] -> [[id] -> [id]]    $                                     -> > $: reduce E -> E
$ [[[id] or [[[id] and [id]] and [id]]] -> [[id] -> [id]]]  $                                     accept
Tree: [[[id] or [[[id] and [id]] and [id]]] -> [[id] -> [id]]]

PARSE: not id and ( id -> id ) or id
Stack                                        Input                            Action
$                                            not id and ( id -> id ) or id $  $ < not: shift
$ not                                        id and ( id -> id ) or id $      not < id: shift
$ not id                                     and ( id -> id ) or id $         id > and: reduce id
$ not [id]                                   and ( id -> id ) or id $         not > and: reduce not E
$ [not [id]]                                 and ( id -> id ) or id $         $ < and: shift
$ [not [id]] and                             ( id -> id ) or id $             and < (: shift
$ [not [id]] and (                           id -> id ) or id $               ( < id: shift
$ [not [id]] and ( id                        -> id ) or id $                  id > ->: reduce id
$ [not [id]] and ( [id]                      -> id ) or id $                  ( < ->: shift
$ [not [id]] and ( [id] ->                   id ) or id $                     -> < id: shift
$ [not [id]] and ( [id] -> id                ) or id $                        id > ): reduce id
$ [not [id]] and ( [id] -> [id]              ) or id $                        -> > ): reduce E -> E
$ [not [id]] and ( [[id] -> [id]]            ) or id $                        ( = ): shift
$ [not [id]] and ( [[id] -> [id]] )          or id $                          ) > or: reduce ( E )
$ [not [id]] and [[id] -> [id]]              or id $                          and > or: reduce E and E
$ [[not [id]] and [[id] -> [id]]]            or id $                          $ < or: shift
$ [[not [id]] and [[id] -> [id]]] or         id $                             or < id: shift
$ [[not [id]] and [[id] -> [id]]] or id      $                                id > $: reduce id
$ [[not [id]] and [[id] -> [id]]] or [id]    $                                or > $: reduce E or E
$ [[[not [id]] and [[id] -> [id]]] or [id]]  $                                accept
Tree: [[[not [id]] and [[id] -> [id]]] or [id]]
```

**Interpret.**

- The handle is always on top because bottom-up parsing traces a rightmost derivation backwards: everything to the right of the newest non-terminal is still unread terminals. The next handle therefore ends at or to the right of the current top, never deep inside the stack.
- Associativity is one entry: `or` against `or` is >, so the left pair reduces first; `->` against `->` is <, so the right pair reduces first.
- Operator precedence fails for grammars with adjacent non-terminals or ε-productions. Unary `not` strains the table because it has no left operand: nothing that ends an operand may precede it.

**Decide.** For this PLC use operator precedence: an 8 by 8 table (64 small entries) is tiny and fast. Its cost is weaker error detection (it can accept some ill-formed reductions unless checked) and a smaller grammar class than LR. It should not remain the only technique once timers, assignments and function blocks arrive: statements need an LL or LR parser, with precedence kept for the expressions.

# Q4. LR parsing and the SLR table

**Predict.** The settings grammar will be SLR(1) but not LR(0), because after the first L the state holds both `S -> L .` and `L -> L . , I`, so a lookahead is needed.

**Investigate.** An **item** is a production with a dot marking how much has been seen. A new start rule S' → S gives one unique reduction that means accept.


```
closure(I): repeat: for each item A -> x . B y in I, add B -> . z for every production of B
goto(I, X): closure of { A -> x X . y  |  A -> x . X y in I }
SLR table:  dot before terminal a with goto = j  ->  ACTION[i,a] = shift j
            completed A -> x (A != S')           ->  ACTION[i,a] = reduce for every a in FOLLOW(A)
            completed S' -> S                    ->  ACTION[i,$] = accept
            goto on non-terminal                 ->  GOTO[i,A] = j
```


```
ALL LR(0) ITEMS
  S' → • S
  S' → S •
  S → • L
  S → L •
  L → • L , I
  L → L • , I
  L → L , • I
  L → L , I •
  L → • I
  L → I •
  I → • id
  I → id •
  I → • [ L ]
  I → [ • L ]
  I → [ L • ]
  I → [ L ] •
```


```
Settings grammar: productions
  (0) S' → S
  (1) S → L
  (2) L → L , I
  (3) L → I
  (4) I → id
  (5) I → [ L ]
I0: I → • [ L ] | I → • id | L → • I | L → • L , I | S → • L | S' → • S
I1: L → I •
I2: L → L • , I | S → L •
I3: S' → S •
I4: I → [ • L ] | I → • [ L ] | I → • id | L → • I | L → • L , I
I5: I → id •
I6: I → • [ L ] | I → • id | L → L , • I
I7: I → [ L • ] | L → L • , I
I8: L → L , I •
I9: I → [ L ] •
GOTO: I0-I->I1, I0-L->I2, I0-S->I3, I0-[->I4, I0-id->I5, I2-,->I6, I4-I->I1, I4-L->I7, I4-[->I4, I4-id->I5, I6-I->I8, I6-[->I4, I6-id->I5, I7-,->I6, I7-]->I9
```

**State graph (DFA)**

![](Task04/outputs/dfa.png){width=6.3in}

**Table**

```
FOLLOW
  S     { $ }
  L     { $ , ] }
  I     { $ , ] }

SLR(1) ACTION / GOTO
state  ,   id  [   ]   $    S  L  I
0          s5  s4           3  2  1
1      r3          r3  r3
2      s6              r1
3                      acc
4          s5  s4              7  1
5      r4          r4  r4
6          s5  s4                 8
7      s6          s9
8      r2          r2  r2
9      r5          r5  r5
```


|Reduction|In states|Why: FOLLOW of the head|
|---|---|---|
|(1) S → L|2|FOLLOW(S) = { $ }|
|(2) L → L , I|8|FOLLOW(L) = { $ , ] }|
|(3) L → I|1|FOLLOW(L) = { $ , ] }|
|(4) I → id|5|FOLLOW(I) = { $ , ] }|
|(5) I → [ L ]|9|FOLLOW(I) = { $ , ] }|

**Traces**

```
TRACE [ id , id ] $
States     Symbols   Input          Action
0                    [ id , id ] $  shift 4
0 4        [         id , id ] $    shift 5
0 4 5      [ id      , id ] $       reduce I → id
0 4 1      [ I       , id ] $       reduce L → I
0 4 7      [ L       , id ] $       shift 6
0 4 7 6    [ L ,     id ] $         shift 5
0 4 7 6 5  [ L , id  ] $            reduce I → id
0 4 7 6 8  [ L , I   ] $            reduce L → L , I
0 4 7      [ L       ] $            shift 9
0 4 7 9    [ L ]     $              reduce I → [ L ]
0 1        I         $              reduce L → I
0 2        L         $              reduce S → L
0 3        S         $              accept

TRACE [ id id ] $
States  Symbols  Input        Action
0                [ id id ] $  shift 4
0 4     [        id id ] $    shift 5
0 4 5   [ id     id ] $       ERROR at token 3 'id'
```

The invalid string is rejected at token 3 (the second `id`): state 5 has entries only for `,`, `]` and `$`.

**A grammar that is not SLR(1)**

```
Non-SLR grammar: productions
  (0) S' → S
  (1) S → A a
  (2) S → b A c
  (3) S → d c
  (4) S → b d a
  (5) A → d
I0: A → • d | S → • A a | S → • b A c | S → • b d a | S → • d c | S' → • S
I1: S → A • a
I2: S' → S •
I3: A → • d | S → b • A c | S → b • d a
I4: A → d • | S → d • c
I5: S → A a •
I6: S → b A • c
I7: A → d • | S → b d • a
I8: S → d c •
I9: S → b A c •
I10: S → b d a •
GOTO: I0-A->I1, I0-S->I2, I0-b->I3, I0-d->I4, I1-a->I5, I3-A->I6, I3-d->I7, I4-c->I8, I6-c->I9, I7-a->I10
FOLLOW(A) = ['a', 'c']

LR FAMILY COMPARISON
  settings          LR0    states=10  conflicts=1 
  settings          SLR    states=10  conflicts=0 []
  settings          LALR   states=10  conflicts=0 
  settings          LR1    states=17  conflicts=0 
  S→Aa|bAc|dc|bda   LR0    states=11  conflicts=2 
  S→Aa|bAc|dc|bda   SLR    states=11  conflicts=2 [('I4', 'c', ['s8', 'r5']), ('I7', 'a', ['s10', 'r5'])]
  S→Aa|bAc|dc|bda   LALR   states=11  conflicts=0 
  S→Aa|bAc|dc|bda   LR1    states=11  conflicts=0
```

**Interpret.** The SLR table has a shift/reduce conflict in I4 (`S -> d . c` against `A -> d .` on `c`) and in I7 (`S -> b d . a` against `A -> d .` on `a`). FOLLOW(A) = {a, c} merges every context in which A can appear, although after `d` alone only `a` can follow A, and after `b d` only `c`. LALR(1) and LR(1) carry the lookahead inside each item, so each state reduces on just one of them and the conflict disappears.

- The state on top of the stack summarises the whole stack: the stack spells a **viable prefix**, and the DFA state records which items are valid for it.
- Power: LR(0) < SLR(1) < LALR(1) < LR(1). LALR has the same number of states as LR(0); canonical LR(1) needs more (17 against 10 for the settings grammar; for the step-5 grammar all four methods happen to give 11 states, so the extra precision costs nothing there).
- LR and LL(1) parsers both run in O(n).
- LR(1) is strictly more powerful than LL(1). The language {a^i b^j : i ≥ j} has an LR(1) grammar but no LL(k) grammar. Every LL(1) grammar is also LR(1).

**Decide.** Use a tool (Bison). With about 250 productions, hand construction is error-prone and must be repeated for every change; a self-written generator (like the one here) is useful for learning but lacks table compression, precedence declarations and conflict explanations.

# Q5. Error handling and recovery

**Predict.** For a missing comma and for `SELEC`, a parser without recovery prints one message and stops; a naive restart at the next token prints many (about one per remaining clause).

**Investigate.** The Q2 (LL) and Q4 (SLR) table generators were applied to a beginner SELECT grammar, since the errors to be tested are SQL errors.

**Design: grammar**

```
Q    -> select Cols from id W ;
Cols -> * | id CR
CR   -> , id CR | ε
W    -> where C | ε
C    -> R CT
CT   -> and R CT | or R CT | ε
R    -> ( C ) | O relop O
O    -> id | num
```

**Error catalogue and detection points**

```
DETECTION POINTS
error            LL(1) detects at  SLR(1) detects at  SLR reductions just before
missing comma    3 'age'           3 'age'            0
missing FROM     3 'student'       3 'student'        0
unmatched (      10 ';'            10 ';'             4
== for =         7 '=='            7 '=='             0
missing operand  8 ';'             8 ';'              0
misspelt SELECT  1 'SELEC'         1 'SELEC'          0
missing ;        5 '$'             5 '$'              0
```

Both parsers detect each error at the same token, because both have the viable-prefix property. They differ in what they do first: the SLR parser may perform reductions on a FOLLOW lookahead before reporting (4 for the unmatched parenthesis).

**Panic mode.** Synchronising set = FOLLOW(A) plus `;`, `from`, `where`, `$`. On an error: pop A if the token synchronises or can start A, otherwise skip the token; pop an unmatched terminal.

```
SYNCHRONISING SETS (FOLLOW ∪ { ; from where $ })
  Q    ['$', ';', 'from', 'where']
  Cols ['$', ';', 'from', 'where']
  CR   ['$', ';', 'from', 'where']
  W    ['$', ';', 'from', 'where']
  C    ['$', ')', ';', 'from', 'where']
  CT   ['$', ')', ';', 'from', 'where']
  R    ['$', ')', ';', 'and', 'from', 'or', 'where']
  O    ['$', ')', ';', 'and', 'from', 'or', 'relop', 'where']
```


```
PANIC-MODE RECOVERY TRACE: SELECT name age FROM student WHERE age > 18 ;
Stack (top first)          Input                                            Action
Q $                        SELECT name age FROM student WHERE age > 18 ; $  Q → select Cols from id W ;
select Cols from id W ; $  SELECT name age FROM student WHERE age > 18 ; $  match
Cols from id W ; $         name age FROM student WHERE age > 18 ; $         Cols → id CR
id CR from id W ; $        name age FROM student WHERE age > 18 ; $         match
CR from id W ; $           age FROM student WHERE age > 18 ; $              error: skip 'age'
CR from id W ; $           FROM student WHERE age > 18 ; $                  CR → ε
from id W ; $              FROM student WHERE age > 18 ; $                  match
id W ; $                   student WHERE age > 18 ; $                       match
W ; $                      WHERE age > 18 ; $                               W → where C
where C ; $                WHERE age > 18 ; $                               match
C ; $                      age > 18 ; $                                     C → R CT
R CT ; $                   age > 18 ; $                                     R → O relop O
O relop O CT ; $           age > 18 ; $                                     O → id
id relop O CT ; $          age > 18 ; $                                     match
relop O CT ; $             > 18 ; $                                         match
O CT ; $                   18 ; $                                           O → num
num CT ; $                 18 ; $                                           match
CT ; $                     ; $                                              CT → ε
; $                        ; $                                              match
[(3, "expected ,/from, found 'age'")]
```

**Phrase-level recovery** repairs one token according to the stack top and lookahead: insert the missing `,`, `)`, `;`, FROM or value, or replace `==` with `=` and a misspelt SELECT.

**Error productions** add the common mistakes to the grammar (the table stays LL(1)):

```
CR -> , id CR | id CR | ε        (second alternative reports a missing comma)
R  -> ( C ) | O Op O
Op -> relop | ==                 (== reports: use '=')
```

**Measurements** (messages / spurious / first message correct)

```
RECOVERY MEASUREMENT  (messages / spurious / first message names the real mistake)
error            naive restart  panic mode   phrase-level  error productions
missing comma    8/7/yes        1/0/yes      1/0/yes       1/0/yes
missing FROM     6/5/yes        2/1/yes      3/2/no        2/1/no
unmatched (      1/0/yes        1/0/yes      1/0/yes       1/0/yes
== for =         3/2/yes        3/2/yes      1/0/yes       1/0/yes
missing operand  1/0/no         1/0/no       1/0/yes       1/0/no
misspelt SELECT  5/4/yes        3/2/yes      1/0/yes       3/2/yes
missing ;        1/0/yes        1/0/yes      1/0/yes       1/0/yes
TOTAL            25/18/6 of 7   12/5/6 of 7  9/2/6 of 7    10/3/5 of 7
```


```
PHRASE-LEVEL MESSAGES
  missing comma     [(3, "missing ',' before 'age'")]
  missing FROM      [(3, "missing ',' before 'student'"), (5, "expected ,/from, found 'WHERE'"), (6, "expected id, found 'WHERE'")]
  unmatched (       [(10, "missing ')' before ';'")]
  == for =          [(7, "found '==', expected '='")]
  missing operand   [(8, "missing value before ';'")]
  misspelt SELECT   [(1, "'SELEC' is not a keyword, did you mean SELECT?")]
  missing ;         [(5, "expected ;/where, found 'end of input'")]
```

**Interpret.** Naive restart is the worst (18 spurious). Phrase-level is best (2), but it guessed wrongly for the missing FROM, reading `student` as a second column.

- Skipping input can skip over a later real error. Inserting tokens can loop forever unless every recovery step consumes input or shrinks/advances the stack towards acceptance.
- Global least-cost correction finds the fewest edits that make the whole input valid; it costs about O(n³) for general grammars and may still not match what the user meant.
- A beginner message needs position, what was expected, what was found and a suggestion. The parser knows only where the input stopped fitting the grammar, not the intention.

**Decide.** Use phrase-level repairs for the common mistakes with panic mode as the fallback, show at most three messages, report nothing again until three tokens have matched, and allow one message per position. It gave the fewest messages and spurious messages above. The cap and three-token rule are design choices that this prototype does not measure.

# Q6. YACC

**Predict.** The ambiguous expression grammar has 8 binary operator tokens and 2 prefix operators. Each of the 10 states that end such a rule conflicts on all 8 operators: **80 shift/reduce** conflicts, plus **1** for dangling else, total **81**, and no reduce/reduce conflicts. All comparisons share one token, CMP.

**Investigate.** Declarations name the tokens and `%union`; rules carry actions that build the tree; user code supplies `yyerror` and `main`. LEX supplies `yylex` and `yylval`.

**Design and trace.** Sample run of the precedence version:

```
== sample run (precedence.y)
(decl limit)
(decl price)
(decl qty)
(decl fee)
(= limit (- (* price (** qty 2)) fee))
(ifelse (and (> limit 1000) (not (== qty 0))) (then-else (= limit (neg (** 2 2))) (= limit (** 2 (** 3 2)))))
mid-rule action: condition reduced, body not yet read
(while (< qty 10) (seq  (= qty (+ qty 1))))
errors reported: 0
```

**Predicted versus reported**

```
== ambiguous.y
../ambiguous.y: warning: 81 shift/reduce conflicts [-Wconflicts-sr]
#define YYNSTATES  55
#define YYNRULES  26
#define YYNNTS  6
#define YYLAST   122
```

Reported: 81, as predicted. Conflicts per state:

```
== states with conflicts in ambiguous.y
State 27 conflicts: 8 shift/reduce
State 29 conflicts: 8 shift/reduce
State 42 conflicts: 8 shift/reduce
State 43 conflicts: 8 shift/reduce
State 44 conflicts: 8 shift/reduce
State 45 conflicts: 8 shift/reduce
State 46 conflicts: 1 shift/reduce
State 47 conflicts: 8 shift/reduce
State 48 conflicts: 8 shift/reduce
State 49 conflicts: 8 shift/reduce
State 50 conflicts: 8 shift/reduce
```

Example, state 29: after `- expr` the parser can reduce by `expr: '-' expr` or shift any of the eight operators:

```
State 29

   13 expr: expr • '+' expr
   14     | expr • '-' expr
   15     | expr • '*' expr
   16     | expr • '/' expr
   17     | expr • POW expr
   18     | expr • CMP expr
   19     | expr • AND expr
   20     | expr • OR expr
   21     | '-' expr •  [CMP, AND, OR, POW, ';', ')', '+', '-', '*', '/']

    CMP  shift, and go to state 30
    AND  shift, and go to state 31
    OR   shift, and go to state 32
    POW  shift, and go to state 33
    '+'  shift, and go to state 35
    '-'  shift, and go to state 36
    '*'  shift, and go to state 37
    '/'  shift, and go to state 38

    CMP       [reduce using rule 21 (expr)]
    AND       [reduce using rule 21 (expr)]
    OR        [reduce using rule 21 (expr)]
    POW       [reduce using rule 21 (expr)]
    '+'       [reduce using rule 21 (expr)]
    '-'       [reduce using rule 21 (expr)]
    '*'       [reduce using rule 21 (expr)]
    '/'       [reduce using rule 21 (expr)]
    $default  reduce using rule 21 (expr)
```

**Two resolutions**

|Version|Conflicts|States|Rules|Non-terminals|YYLAST (packed table)|
|---|---|---|---|---|---|
|Ambiguous (default)|81|55|26|6|122|
|(a) Rewritten layers|0|63|34|14|71|
|(b) %left, %right, %prec|0|55|26|6|137|

The declarations are shorter and easier to read; the layered grammar needs more states and rules but has a smaller packed table and shows precedence in the grammar itself.

**Default resolutions**

```
== rr.y
rr.y: warning: 1 reduce/reduce conflict [-Wconflicts-rr]
rr.y: note: rerun with option '-Wcounterexamples' to generate conflict counterexamples
rr.y:5.5-35: warning: rule useless in parser due to conflicts [-Wother]
    5 | b : ID { puts("reduced b -> ID"); } ;
State 1

    3 a: ID •  [$end]
    4 b: ID •  [$end]

    $end      reduce using rule 3 (a)
    $end      [reduce using rule 4 (b)]
    $default  reduce using rule 3 (a)

    reduce/reduce conflict on token $end:
        3 a: ID •
        4 b: ID •
      Example: ID •
      First reduce derivation
        s
        ↳ 1: a
             ↳ 3: ID •
      Second reduce derivation
        s
        ↳ 2: b
             ↳ 4: ID •




== ifelse.y
ifelse.y: warning: 1 shift/reduce conflict [-Wconflicts-sr]
ifelse.y: note: rerun with option '-Wcounterexamples' to generate conflict counterexamples
State 6

    1 s: IF COND s •  [$end, ELSE]
    2  | IF COND s • ELSE s

    ELSE  shift, and go to state 7

    ELSE      [reduce using rule 1 (s)]
    $default  reduce using rule 1 (s)

    shift/reduce conflict on token ELSE:
        1 s: IF COND s •
        2 s: IF COND s • ELSE s
      Example: IF COND IF COND s • ELSE s
      Shift derivation
        s
        ↳ 1: IF COND s
                     ↳ 2: IF COND s • ELSE s
      Reduce derivation
        s
        ↳ 2: IF COND s                ELSE s
                     ↳ 1: IF COND s •
```

- Reduce/reduce: Bison keeps the rule written first (`a`), so `b` is never used.
- if/else: Bison shifts, so `else` joins the nearest `if`. If the writer meant the outer one, braces fix it.

**A wrong tree from the default, and the fix**

```
== wrong-tree input with ambiguous.y
(decl x)
(= x (* 2 (+ 3 4)))
(= x (- 10 (- 3 2)))
errors reported: 0

== wrong-tree input with precedence.y
(decl x)
(= x (+ (* 2 3) 4))
(= x (- (- 10 3) 2))
errors reported: 0

== wrong-tree input with layered.y
(decl x)
(= x (+ (* 2 3) 4))
(= x (- (- 10 3) 2))
errors reported: 0
```

The default shifts, giving `2*(3+4) = 14` instead of 10, and `10-(3-2) = 9` instead of 5. Both fixes give the right trees.

**Error recovery** (file with three mistakes)

```
== three mistakes (precedence.y)
(decl a)
(decl b)
line 2: syntax error, unexpected '+'
(error)
line 3: syntax error, unexpected ')'
(error)
line 4: syntax error, unexpected ID
(error)
(= b 3)
errors reported: 3
```

The rule `stmt: error ';' { yyerrok; }` skips to the next semicolon: 3 mistakes, 3 messages.

**Interpret.**

- Bison builds the same LR(0) item automaton as Q4 but computes LALR(1) lookaheads: nearly the precision of LR(1) with the state count of SLR.
- Actions run at the moment of reduction, so children run before parents, left to right. A mid-rule action runs when its position is reached (see the `while` trace). Inherited attributes are limited because a parent is reduced after its children.
- The tool cannot enforce context rules such as declared-before-use (done here with my own name list) or write good messages; those remain the programmer's job.

**Decide.** Generate with YACC. Trading rules change often: a new rule is a few lines and the tool reports any new conflict. A hand-written parser can give better messages and be faster, but each change risks silent precedence mistakes.

# Q7. Diagnose, redesign and validate

**Selected solution:** the Q2 recursive-descent filter parser, under the cloud-service requirement.

## A. Diagnosis

```
A. DIAGNOSIS
  recursive descent: deepest nesting parsed = 331 (Python recursion limit 1000, 3 frames per level); required 100000
  LL(1) table parser at depth 100000: maximum stack 300004 entries
```

- Stack depth grows with nesting: three call frames per parenthesis level, so it fails far below 100,000.
- It stops at the first error, so with three mistakes it finds only about a third.
- Restarting naively finds more but floods the user with spurious messages.
- Operator precedence is fixed in the procedures, so every plug-in operator means new code. The Q2 table parser survives depth but still needs the grammar re-factored and the table regenerated.

## B. Objective

1. No recursion; parse nesting of 100,000.
2. At most 1 spurious message per genuine mistake.
3. A new infix operator added by one table row.
4. Under 72 ms per file per core (50,000 files per hour), parser memory under 64 MB.

## C. Revised strategy

An iterative operator-precedence parser with an explicit operator stack, two states (want an operand / want an operator) and a plug-in table `name → (binding power, associativity)`. It exploits the fact that the language is only prefix, infix and parentheses.

```
state = WANT_OPERAND
for each token t:
  WANT_OPERAND: ( or prefix -> push;  operand -> output, state = WANT_OPERATOR
                otherwise   -> report "missing operand", output "?", flip state (do not consume)
  WANT_OPERATOR: binary -> pop stronger operators to output, push t, state = WANT_OPERAND
                 )      -> pop to "("; if none, report "unmatched )"
                 other  -> report "missing operator", assume "and", flip state (do not consume)
at end: report unclosed "(" once; pop everything
```

A step that does not consume a token always flips the state, so the next step consumes it: no infinite loop. One message is allowed per position.

**Costs:** memory still grows with depth (on the heap); output is postfix rather than a nested tree; only prefix and infix operators are pluggable, so `?:` or calls need extra cases; plug-in conflicts (two rows for one name) need a registry check, which is not built here.

## D. Prediction (made before measuring)

The redesign will parse depth 100,000 where recursive descent fails, will report no more than 1 spurious message per mistake where naive restart reports cascades, and will run in time proportional to the number of tokens.

## E. Validation

```
E. DEPTH, TIME AND PARSER MEMORY (best of 5; memory excludes the input token list)
depth   tokens  recursive descent  LL(1) table          redesign            redesign stack
100     401     0.04 ms / 0.00 MB  0.19 ms / 0.01 MB    0.06 ms / 0.00 MB   200
300     1201    0.14 ms / 0.01 MB  0.58 ms / 0.02 MB    0.18 ms / 0.02 MB   600
1000    4001    CRASH              2.09 ms / 0.06 MB    0.60 ms / 0.06 MB   2000
10000   40001   CRASH              20.35 ms / 0.57 MB   6.10 ms / 0.66 MB   20000
100000  400001  CRASH              203.17 ms / 5.84 MB  63.55 ms / 6.52 MB  200000
```


```
E. ERROR REPORTING: 1000 files, 3 injected mistakes each (seed 2026)
parser                     messages  genuine mistakes found  spurious  spurious per mistake  worst file
original (stops at first)  1000      996/3000 (33.2%)        4         0.001                 1
LL(1) naive restart        5065      2653/3000 (88.4%)       2412      0.804                 6
redesign                   2774      2772/3000 (92.4%)       2         0.001                 1
```


```
PLUG-IN TEST: add 'implies' with one table row
  postfix of a implies b implies c or d : ['a', 'b', 'c', 'd', 'or', 'implies', 'implies']
  postfix of a or b xor c and not d     : ['a', 'b', 'or', 'c', 'd', 'not', 'and', 'xor']

SAME TREES: 500/500 random valid filters give identical postfix in both designs

THROUGHPUT: budget at 50,000 files/hour = 72.0 ms per file per core; worst-case file = 64.1 ms -> 0.9 cores if every file were worst case
```

## F. Defence

The prediction was supported. Depth 100,000 parses (recursive descent crashed beyond a few hundred levels), time grows linearly and was about three times lower than the LL(1) table parser, and spurious messages fell from thousands (naive restart) to the handful shown, while more genuine mistakes were found. Valid inputs give identical results in both designs.

Trade-offs: parser memory is slightly higher than the LL(1) table parser's; for shallow inputs recursive descent is a little faster and easier to read, so it remains reasonable for small trusted filters. About 1 in 13 injected mistakes was not separately reported, mostly where two mistakes cancel or sit close together. Mistake matching used a 3-token window, and the mistakes were synthetic, so real user errors may behave differently. The throughput figure is for this parser alone, without file reading or lexing, so it is not a capacity guarantee.

**Conclusion:** adopt the iterative precedence parser for the expression part of the service, with a validated plug-in registry; keep an LL or LR parser for statement syntax.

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

**Task01/q1.py**

```
import subprocess
from toolkit import *
g = Grammar('''S -> M | U
M -> if ( C ) M else M | dose E ;
U -> if ( C ) S | if ( C ) M else U
C -> C || D | D
D -> D && K | K
K -> ! K | R
R -> E relop E | E
E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( C ) | id | num''')
toks = "if ( id > num ) dose num * id ; else dose num ;".split()
REL = {">",">=","<"}
def norm(w): return ["relop" if x in REL else x for x in w]
ok, _, tree = lr_parse(g, norm(toks), "lalr"); assert ok
print("RULE:", " ".join(toks), "   (relop stands for the > in the rule)\n")
def deriv(tree, left=True):
    form = [tree]; out = [tree[0]]
    while True:
        idx = [i for i, n in enumerate(form) if n[1]]
        if not idx: return out
        i = idx[0] if left else idx[-1]
        form[i:i+1] = form[i][1]; out.append(" ".join(n[0] for n in form))
for name, l in (("LEFTMOST", True), ("RIGHTMOST", False)):
    print(name, "DERIVATION"); print("  " + "\n  => ".join(deriv(tree, l))); print()
def dot(t, name):
    out = ["digraph G{node[shape=plaintext,fontname=Helvetica,height=.25];ranksep=.2;"]; c = [0]
    def walk(n):
        i = c[0]; c[0] += 1; out.append(f'n{i}[label="{n[0]}"];')
        for k in n[1]: out.append(f"n{i}->n{walk(k)};")
        return i
    walk(tree if t is None else t); out.append("}")
    open(name+".dot","w").write("\n".join(out))
    subprocess.run(["dot","-Tpng","-Gdpi=130",name+".dot","-o",f"outputs/{name}.png"],check=True)
dot(None, "parse_tree")
L = lambda s: (s, [])
dot(("+", [("*", [L("2"), L("weight")]), L("5")]), "tree_A")
dot(("*", [L("2"), ("+", [L("weight"), L("5")])]), "tree_B")
for w in (40, 70):
    print(f"weight={w}:  tree A (2*weight)+5 = {2*w+5}    tree B 2*(weight+5) = {2*(w+5)}")
print()
for kind in ("lr0","slr","lalr","lr1"):
    n, c = g.conflicts(kind); print(f"repaired grammar {kind.upper():<5}: {n} states, {len(c)} conflicting table cells")
print("\nTEST RULES")
tests = [("if ( id >= num && ! id ) dose num * id + num ; else if ( id < num || id < num ) dose id / num ; else dose num ;", True),
 ("if ( id ) if ( id ) dose num ; else dose num ;", True), ("dose ( id + num ) * num ;", True),
 ("if ( id >= ) dose num ;", False), ("dose num", False), ("if id dose num ;", False)]
for s, exp in tests:
    ok = lr_parse(g, norm(s.split()), "lalr")[0]; print(f"  {'PASS' if ok==exp else 'FAIL'} {'accept' if ok else 'reject'}  {s}")
count = lambda n: 1 + sum(count(k) for k in n[1])
print(f"\nTREE SIZE for the sample rule: parse tree {count(tree)} nodes, abstract syntax tree 10 nodes")
```

**Task02/q2.py**

```
import sys
from toolkit import *
g = Grammar('''S -> id S2
S2 -> = B | ( L ) | [ B ] = B
L -> B L2
L2 -> , L | ε
B -> A B1
B1 -> or A B1 | xor A B1 | ε
A -> N A1
A1 -> and N A1 | ε
N -> not N | ( B ) | id''')
gb = Grammar('''B -> A B1
B1 -> or A B1 | xor A B1 | ε
A -> N A1
A1 -> and N A1 | ε
N -> not N | ( B ) | id''')
src = "urgent and ( fragile or not insured ) or bulk"
KW = {"and","or","xor","not","(",")",",","[","]","=","$"}
kinds = [w if w in KW else "id" for w in src.split()]
def naive():
    depth = [0]
    def B(toks):                 # follows B -> B or A first
        depth[0] += 1; B(toks)
    try: B(["id","$"])
    except RecursionError: return depth[0]
print(f"1. NAIVE procedure on 'bulk $': RecursionError after {naive()} nested calls, 0 tokens consumed\n")
class RD:
    def __init__(s, words):
        s.w = words + ["$"]; s.i = 0; s.log = []; s.d = 0
    def peek(s):
        t = s.w[s.i]; return t if t in KW else "id"
    def say(s, m): s.log.append("  " * s.d + m)
    def eat(s, t):
        if s.peek() != t: raise SyntaxError(f"token {s.i+1}: expected {t}, found {s.w[s.i]}")
        s.say(f"match {s.w[s.i]}"); s.i += 1; return s.w[s.i-1]
    def B(s):
        s.say("B()"); s.d += 1; t = s.A()
        while s.peek() in ("or","xor"):          # B1 written as a loop: builds a left-leaning tree
            op = s.eat(s.peek()); t = (op, t, s.A())
        if s.peek() not in ("$",")",",","]"): raise SyntaxError(f"token {s.i+1}: unexpected {s.w[s.i]}")
        s.d -= 1; return t
    def A(s):
        s.say("A()"); s.d += 1; t = s.N()
        while s.peek() == "and": s.eat("and"); t = ("and", t, s.N())
        s.d -= 1; return t
    def N(s):
        s.say("N()"); s.d += 1
        if s.peek() == "not": s.eat("not"); t = ("not", s.N())
        elif s.peek() == "(": s.eat("("); t = s.B(); s.eat(")")
        else: t = s.eat("id")
        s.d -= 1; return t
p = RD(src.split()); t = p.B()
print("5. RECURSIVE DESCENT call trace for:", src, "$"); print("\n".join(p.log)); print("AST:", t)
p = RD("a or b xor c or d".split()); print("left associativity of  a or b xor c or d :", p.B())
print("\n4. FIRST iterations")
for i, d in enumerate(g.first_iter, 1): print(f" pass {i}\n" + sets(d, g))
print("FOLLOW iterations")
for i, d in enumerate(g.follow_iter, 1): print(f" pass {i}\n" + sets(d, g))
M = g.ll1()
print("\n6. LL(1) PARSING TABLE (only filled entries)")
for n in g.N:
    print(f"  {n:<3}: " + ";  ".join(f"[{a}] {n}→{' '.join(M[n,a][0]) or EPS}" for a in g.T+['$'] if (n,a) in M))
print("conflicting cells:", sum(len(v) > 1 for v in M.values()))
ok, rows = ll_parse(gb, kinds); print("\nSTACK PARSER trace (start symbol B)"); print(fmt(rows, ["Stack (top first)","Input","Action"]))
print("\n7. ERROR input: urgent and or bulk")
ok, rows = ll_parse(gb, ["id","and","or","id"]); print(fmt(rows, ["Stack (top first)","Input","Action"]))
bad = Grammar('''P -> i t P P2 | a
P2 -> e P | ε''')
print("\nNon-LL(1) example  P→ i t P P2 | a ; P2→ e P | ε   table[P2,e] =", [" ".join(b) or EPS for b in bad.ll1()["P2","e"]])
def bt(n):      # backtracking over unfactored  B -> A or B | A ,  A -> ( B ) | id
    w = ["("]*n + ["id"] + [")"]*n; calls = [0]
    def B(i):
        calls[0] += 1; j = A(i)
        if j < len(w) and w[j] == "or": return B(j+1)
        return A(i)              # backtrack: parse the same A again
    def A(i): return B(i+1) + 1 if w[i] == "(" else i + 1
    B(0); return calls[0]
print("\nBACKTRACKING calls of B for nesting depth n (predictive needs n+1)")
for n in (1,5,10,15,18): print(f"  n={n:<3} backtracking={bt(n):<8} predictive={n+1}")
```

**Task03/q3.py**

```
from toolkit import *
g = Grammar('''E -> E or T | T
T -> T and F | F
F -> ( E ) | id''')
ok, rows, _ = lr_parse(g, "id or id and id".split())
print("SHIFT-REDUCE for  id or id and id"); print(fmt([r[1:] for r in rows], ["Stack","Input","Action"]))
for name, gr in (("shift/reduce:  E→E or E | id", "E -> E or E | id"), ("reduce/reduce:  S→A | B ; A→id ; B→id", "S -> A | B\nA -> id\nB -> id")):
    x = Grammar(gr); n, c = x.conflicts("slr"); print("\n"+name); print("  conflicts:", {f"state {k[0]}, lookahead {k[1]}": v for k, v in c.items()})
T = ["id","or","and","->","not","(",")","$"]
PREC = {"->":1, "or":2, "and":3, "not":4}; RIGHT = {"->","not"}
def rel(a, b):
    if a == "$": return "" if b in (")",) else ("acc" if b == "$" else "<")
    if a == "(": return "=" if b == ")" else ("" if b == "$" else "<")
    if a in ("id", ")"): return "" if b in ("id","(","not") else ">"
    if b in ("id","(","not"): return "<"
    if b in (")","$"): return ">"
    if PREC[a] != PREC[b]: return ">" if PREC[a] > PREC[b] else "<"
    return "<" if a in RIGHT else ">"
print("\nPRECEDENCE RELATION TABLE (row = terminal on stack, column = next input)")
print(fmt([[a] + [rel(a,b) or "err" for b in T] for a in T], ["a\\b"] + T))
def opp(s):
    w = s.split() + ["$"]; st = ["$"]; ops = []; i = 0; rows = []
    while True:
        top = next(x for x in reversed(st) if x in T); a = w[i]; r = rel(top, a)
        cfg = [" ".join(st), " ".join(w[i:])]
        if r == "acc": rows.append(cfg+["accept"]); return rows, st[1]
        if r in ("<","="): rows.append(cfg+[f"{top} {r} {a}: shift"]); st.append(a); i += 1; continue
        assert r == ">", cfg
        if st[-1] == "id": st[-1] = "[id]"; h = "id"
        elif st[-1] == ")": e = st[-2]; del st[-3:]; st.append(e); h = "( E )"
        elif st[-2] == "not": e = f"[not {st[-1]}]"; del st[-2:]; st.append(e); h = "not E"
        else: op = st[-2]; e = f"[{st[-3]} {op} {st[-1]}]"; del st[-3:]; st.append(e); h = f"E {op} E"
        rows.append(cfg+[f"{top} > {a}: reduce {h}"])
for s in ("id or id and id and id -> id -> id", "not id and ( id -> id ) or id"):
    rows, tree = opp(s); print("\nPARSE:", s); print(fmt(rows, ["Stack","Input","Action"])); print("Tree:", tree)
```

**Task04/q4.py**

```
import subprocess
from toolkit import *
def show(g, label, kind="slr", full=True):
    S, goto, A, G = g.table(kind)
    if full:
        print(f"{label}: productions"); 
        for i,(h,b) in enumerate(g.aug()): print(f"  ({i}) {h} → {' '.join(b)}")
        for i,s in enumerate(S):
            print(f"I{i}: " + " | ".join(sorted(g.item(p,d) for p,d,_ in s)))
        print("GOTO:", ", ".join(f"I{i}-{x}->I{j}" for (i,x),j in goto.items()))
    return S, goto, A, G
g = Grammar('''S -> L
L -> L , I | I
I -> id | [ L ]''')
print("ALL LR(0) ITEMS")
for p,(h,b) in enumerate(g.aug()):
    for d in range(len(b)+1): print("  " + g.item(p,d))
S, goto, A, G = show(g, "Settings grammar")
print("\nFIRST\n"+sets(g.FIRST,g)+"\nFOLLOW\n"+sets(g.FOLLOW,g))
cols = [t for t in g.T]+["$"]; nts = g.N
print("\nSLR(1) ACTION / GOTO")
print(fmt([[i]+["/".join(A.get((i,t),[])) for t in cols]+[G.get((i,n),"") for n in nts] for i in range(len(S))], ["state"]+cols+nts))
out=["digraph D{rankdir=LR;node[shape=box,fontname=Courier,fontsize=10];"]
for i,s in enumerate(S): out.append(f'{i}[label="I{i}\\n'+"\\l".join(sorted(g.item(p,d) for p,d,_ in s))+'\\l"];')
out += [f'{i}->{j}[label="{x}"];' for (i,x),j in goto.items()]+["}"]
open("dfa.dot","w").write("\n".join(out)); subprocess.run(["dot","-Tpng","-Gdpi=130","dfa.dot","-o","outputs/dfa.png"],check=True)
for s in ("[ id , id ]", "[ id id ]"):
    ok, rows, _ = lr_parse(g, s.split()); print(f"\nTRACE {s} $"); print(fmt(rows, ["States","Symbols","Input","Action"]))
h = Grammar('''S -> A a | b A c | d c | b d a
A -> d''')
print(); show(h, "Non-SLR grammar")
print("FOLLOW(A) =", sorted(h.FOLLOW["A"]))
print("\nLR FAMILY COMPARISON")
for name, x in (("settings", g), ("S→Aa|bAc|dc|bda", h)):
    for k in ("lr0","slr","lalr","lr1"):
        n, c = x.conflicts(k); print(f"  {name:<18}{k.upper():<6} states={n:<3} conflicts={len(c)} {[(f'I{i}',a,v) for (i,a),v in c.items()] if k=='slr' else ''}")
```

**Task05/q5.py**

```
import re
from toolkit import *
G = '''Q -> select Cols from id W ;
Cols -> * | id CR
CR -> , id CR | ε
W -> where C | ε
C -> R CT
CT -> and R CT | or R CT | ε
R -> ( C ) | O relop O
O -> id | num'''
g = Grammar(G)
KW = {"select","from","where","and","or"}
def lex(s):
    out = []
    for w in re.findall(r"==|>=|<=|<>|[A-Za-z_]\w*|\d+|\S", s):
        l = w.lower()
        out.append((l if l in KW else "num" if w.isdigit() else "id" if w[0].isalpha() else "relop" if w in ("=",">","<",">=","<=","<>") else w, w))
    return out
ERR = [("missing comma","SELECT name age FROM student WHERE age > 18 ;"),("missing FROM","SELECT name student WHERE age > 18 ;"),
 ("unmatched (","SELECT name FROM student WHERE ( age > 18 ;"),("== for =","SELECT name FROM student WHERE age == 18 ;"),
 ("missing operand","SELECT name FROM student WHERE age > ;"),("misspelt SELECT","SELEC name FROM student ;"),("missing ;","SELECT name FROM student")]
M = g.ll1()
G2 = G.replace("CR -> , id CR | ε", "CR -> , id CR | id CR | ε").replace("R -> ( C ) | O relop O", "R -> ( C ) | O Op O\nOp -> relop | ==")
g2 = Grammar(G2); M2 = g2.ll1()
assert all(len(v) == 1 for v in M2.values()), "error productions must keep LL(1)"
def parse(toks, mode):
    """mode: restart | panic | phrase | errprod. returns list of (token position, message), trace"""
    g_, M_ = (g2, M2) if mode == "errprod" else (g, M)
    w = toks + [("$","end of input")]; st = ["$","Q"]; i = 0; msgs = []; tr = []; quiet = -1
    def report(m):
        nonlocal quiet
        if i != quiet: msgs.append((i+1, m)); quiet = i
    for _ in range(500):
        X, (a, lexeme) = st[-1], w[i]
        cfg = [" ".join(st[::-1]), " ".join(x[1] for x in w[i:-1])+" $"]
        if X == "$" and a == "$": return msgs, tr
        if X in g_.N and (X,a) in M_:
            b = M_[X,a][0]; st.pop(); st += b[::-1]
            if mode == "errprod" and X == "CR" and b[:1] == ("id",): report(f"missing ',' before '{lexeme}'"); quiet = -1
            if mode == "errprod" and b == ("==",): report("use '=' to compare, not '=='")
            tr.append(cfg+[f"{X} → {' '.join(b) or EPS}"]); continue
        if X == a: st.pop(); i += 1; tr.append(cfg+["match"]); continue
        exp = X if X not in g_.N else "/".join(sorted(t for n,t in M_ if n == X))
        if mode == "phrase":           # local repair chosen from (top of stack, lookahead)
            if a == "==": report("found '==', expected '='"); w[i] = ("relop","="); continue
            if X == "CR" and a == "id": report(f"missing ',' before '{lexeme}'"); w.insert(i, (",", ",")); continue
            if X == "select" or X == "Q" and a == "id": report(f"'{lexeme}' is not a keyword, did you mean SELECT?"); w[i] = ("select","SELECT"); continue
            if X == ")" : report(f"missing ')' before '{lexeme}'"); st.pop(); continue
            if X == ";" and a == "$": report("missing ';' at end of query"); st.pop(); continue
            if X == "from": report(f"expected FROM before '{lexeme}'"); w.insert(i, ("from","FROM")); continue
            if X in ("O","R") and a in (";",")"): report(f"missing value before '{lexeme}'"); w.insert(i, ("num","0")); continue
        report(f"expected {exp}, found '{lexeme}'")
        if mode == "restart":          # naive: throw the parser away and start again at the next token
            st = ["$","Q"]; i += 1; quiet = -1
            if i >= len(toks): return msgs, tr
            continue
        # panic mode
        sync = g_.FOLLOW.get(X, set()) | {";","from","where","$"}
        if X in g_.N:
            if a in sync or (X,a) in M_: st.pop(); tr.append(cfg+[f"error: pop {X} (synch)"]) 
            else: i += 1; tr.append(cfg+[f"error: skip '{lexeme}'"])
        else:
            if a in ("$",) or a in sync: st.pop(); tr.append(cfg+[f"error: pop {X}"])
            else: i += 1; tr.append(cfg+[f"error: skip '{lexeme}'"])
        if st[-1] == "$" and w[i][0] != "$": i = len(w)-1
    raise RuntimeError("no progress")
if __name__ == "__main__":
    print("LL(1) conflicts:", sum(len(v)>1 for v in M.values()), "  SLR(1) conflicts:", len(g.conflicts("slr")[1]))
    print("\nSYNCHRONISING SETS (FOLLOW ∪ { ; from where $ })")
    for n in g.N: print(f"  {n:<5}{sorted(g.FOLLOW[n] | {';','from','where','$'})}")
    print("\nDETECTION POINTS")
    rows = []
    for name, q in ERR:
        t = [k for k,_ in lex(q)]; words = [x for _,x in lex(q)]+["$"]
        def pos(r): return int(re.search(r"token (\d+)", r[-1]).group(1))
        a = ll_parse(g, t)[1][-1]; r = lr_parse(g, t)[1]
        k = 0
        for row in r[:-1][::-1]:
            if row[-1].startswith("reduce"): k += 1
            else: break
        rows.append([name, f"{pos(a)} '{words[pos(a)-1]}'", f"{pos(r[-1])} '{words[pos(r[-1])-1]}'", k])
    print(fmt(rows, ["error","LL(1) detects at","SLR(1) detects at","SLR reductions just before"]))
    print("\nRECOVERY MEASUREMENT  (messages / spurious / first message names the real mistake)")
    good = {"missing comma":",","missing FROM":"FROM","unmatched (":")","== for =":"==","missing operand":"value","misspelt SELECT":"SELECT","missing ;":";"}
    rows = []; total = {m:[0,0,0] for m in ("restart","panic","phrase","errprod")}
    for name, q in ERR:
        row = [name]
        for m in total:
            msgs,_ = parse(lex(q), m); n = len(msgs); sp = max(n-1,0); ok = good[name].lower() in msgs[0][1].lower()
            total[m][0]+=n; total[m][1]+=sp; total[m][2]+=ok; row.append(f"{n}/{sp}/{'yes' if ok else 'no'}")
        rows.append(row)
    rows.append(["TOTAL"]+[f"{a}/{b}/{c} of {len(ERR)}" for a,b,c in total.values()])
    print(fmt(rows, ["error","naive restart","panic mode","phrase-level","error productions"]))
    print("\nPHRASE-LEVEL MESSAGES")
    for name,q in ERR: print(f"  {name:<17}", parse(lex(q),"phrase")[0])
    print("\nPANIC-MODE RECOVERY TRACE:", ERR[0][1]); msgs,tr = parse(lex(ERR[0][1]),"panic"); print(fmt(tr,["Stack (top first)","Input","Action"])); print(msgs)
```

**Task06/make_y.py**

```
"""Writes the YACC/LEX variants of Q6 from one template."""
LEX = r'''%{
#include <stdlib.h>
#include <string.h>
#include "y.tab.h"
%}
%option noyywrap yylineno noinput nounput
%%
[ \t\r\n]+   ;
"//".*       ;
"int"        return INT;
"if"         return IF;
"else"       return ELSE;
"while"      return WHILE;
"and"        return AND;
"or"         return OR;
"not"        return NOT;
"**"         return POW;
"<="|">="|"=="|"!="|"<"|">"  { yylval.s = strdup(yytext); return CMP; }
[0-9]+       { yylval.s = strdup(yytext); return NUM; }
[A-Za-z_][A-Za-z0-9_]*  { yylval.s = strdup(yytext); return ID; }
.            return yytext[0];
%%
'''
HEAD = r'''%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int yylex(void); void yyerror(const char *m); extern int yylineno; extern FILE *yyin;
static int nerr = 0; static char *names[200]; static int nn = 0;
static char *node(const char *op, const char *a, const char *b){   /* syntax tree as an S-expression */
  char *r = malloc(strlen(op)+(a?strlen(a):0)+(b?strlen(b):0)+6);
  if(b) sprintf(r,"(%s %s %s)",op,a,b); else if(a) sprintf(r,"(%s %s)",op,a); else sprintf(r,"(%s)",op);
  return r; }
static void declare(char *s){ names[nn++] = s; }
static void use(const char *s){ int i; for(i=0;i<nn;i++) if(!strcmp(names[i],s)) return;
  printf("line %d: semantic error: '%s' used before declaration\n", yylineno, s); nerr++; }
%}
%define parse.error verbose
%union { char *s; }
%token INT IF ELSE WHILE
%token <s> ID NUM CMP
%token AND OR NOT POW
%type <s> stmt stmts expr
'''
STMT = r'''
prog  : /* empty */ | prog stmt      { printf("%s\n", $2); } ;
stmts : /* empty */                  { $$ = strdup(""); }
      | stmts stmt                   { $$ = node("seq",$1,$2); } ;
stmt  : INT ID ';'                   { declare($2); $$ = node("decl",$2,0); }
      | ID '=' expr ';'              { use($1); $$ = node("=",$1,$3); }
      | IF '(' expr ')' stmt @PREC   { $$ = node("if",$3,$5); }
      | IF '(' expr ')' stmt ELSE stmt { $$ = node("ifelse",$3,node("then-else",$5,$7)); }
      | WHILE '(' expr ')' { if(getenv("TRACE")) puts("mid-rule action: condition reduced, body not yet read"); } stmt
                                     { $$ = node("while",$3,$6); }
      | '{' stmts '}'                { $$ = $2; }
      | error ';'                    { yyerrok; $$ = strdup("(error)"); }
      ;
'''
TAIL = r'''
%%
void yyerror(const char *m){ nerr++; printf("line %d: %s\n", yylineno, m); }
int main(int c, char **v){ if(c>1) yyin = fopen(v[1],"r"); yyparse(); printf("errors reported: %d\n", nerr); return nerr!=0; }
'''
def bin_(op, name, lhs="expr", rhs="expr"): return f'{lhs} {op} {rhs} {{ $$ = node("{name}",$1,$3); }}'
AMB = "expr : " + "\n     | ".join([bin_("'+'","+"), bin_("'-'","-"), bin_("'*'","*"), bin_("'/'","/"), bin_("POW","**"),
  'expr CMP expr { $$ = node($2,$1,$3); }', bin_("AND","and"), bin_("OR","or"),
  "'-' expr @UM { $$ = node(\"neg\",$2,0); }", "NOT expr @NOT { $$ = node(\"not\",$2,0); }",
  "'(' expr ')' { $$ = $2; }", "ID { use($1); $$ = $1; }", "NUM { $$ = $1; }"]) + " ;\n"
PREC = "%nonassoc THEN\n%nonassoc ELSE\n%left OR\n%left AND\n%right NOT\n%nonassoc CMP\n%left '+' '-'\n%left '*' '/'\n%right UMINUS\n%right POW\n"
LAYER = r'''
expr  : expr OR conj      { $$ = node("or",$1,$3); }   | conj ;
conj  : conj AND neg      { $$ = node("and",$1,$3); }  | neg ;
neg   : NOT neg           { $$ = node("not",$2,0); }   | cmp ;
cmp   : sum CMP sum       { $$ = node($2,$1,$3); }     | sum ;
sum   : sum '+' term      { $$ = node("+",$1,$3); }    | sum '-' term { $$ = node("-",$1,$3); } | term ;
term  : term '*' unary    { $$ = node("*",$1,$3); }    | term '/' unary { $$ = node("/",$1,$3); } | unary ;
unary : '-' unary         { $$ = node("neg",$2,0); }   | power ;
power : prim POW unary    { $$ = node("**",$1,$3); }   | prim ;
prim  : '(' expr ')'      { $$ = $2; } | ID { use($1); $$ = $1; } | NUM { $$ = $1; } ;
'''
def fill(t, p, u, n): return t.replace("@PREC",p).replace("@UM",u).replace("@NOT",n)
files = {
 "ambiguous.y": HEAD+"%%\n"+fill(STMT,"","","")+fill(AMB,"","","")+TAIL,
 "precedence.y": HEAD+PREC+"%%\n"+fill(STMT,"%prec THEN","","")+fill(AMB,"","%prec UMINUS","%prec NOT")+TAIL,
 "layered.y": HEAD+"%type <s> conj neg cmp sum term unary power prim\n%nonassoc THEN\n%nonassoc ELSE\n%%\n"+STMT.replace("@PREC","%prec THEN")+LAYER+TAIL,
 "rr.y": "%token ID\n%%\ns : a | b ;\na : ID { puts(\"reduced a -> ID\"); } ;\nb : ID { puts(\"reduced b -> ID\"); } ;\n%%\n",
 "ifelse.y": "%token IF ELSE OTHER COND\n%%\ns : IF COND s | IF COND s ELSE s | OTHER ;\n%%\n",
}
for k, v in files.items(): open(k,"w").write(v)
open("scan.l","w").write(LEX)
```

**Task06/q6.sh**

```
python3 make_y.py
for g in ambiguous precedence layered; do
  d=build_$g; mkdir -p $d; cp scan.l $d/
  (cd $d && bison -d -o y.tab.c --report=all --report-file=y.output ../$g.y 2> bison.txt; flex scan.l; gcc -w -o parser y.tab.c lex.yy.c)
  echo "== $g.y"; grep -E 'warning: [0-9]+ (shift|reduce)' $d/bison.txt || echo "conflicts: none"
  for s in YYNSTATES YYNRULES YYNNTS YYLAST; do grep -m1 "define $s " $d/y.tab.c; done
done
echo; echo "== states with conflicts in ambiguous.y"; grep '^State .* conflicts' build_ambiguous/y.output
echo; echo "== one conflicting state"; S=$(grep -m2 '^State .* conflicts' build_ambiguous/y.output | tail -1 | awk '{print $2}'); awk -v s="$S" '/^State [0-9]+$/ {p=($2==s)} p' build_ambiguous/y.output
for g in rr ifelse; do echo; echo "== $g.y"; bison --report=all --report-file=$g.output -o $g.tab.c $g.y 2>&1 | grep -v '^ *|' ; S=$(grep -m1 '^State .* conflicts' $g.output | awk '{print $2}'); awk -v s="$S" '/^State [0-9]+$/ {p=($2==s)} p' $g.output; done
echo; echo "== sample run (precedence.y)"; TRACE=1 ./build_precedence/parser good.src
echo; echo "== sample run (layered.y)"; ./build_layered/parser good.src
for g in ambiguous precedence layered; do echo; echo "== wrong-tree input with $g.y"; ./build_$g/parser wrong.src; done
echo; echo "== three mistakes (precedence.y)"; ./build_precedence/parser errors.src || true
```

**Task07/redesign.py**

```
"""Redesigned filter parser: iterative operator precedence, plug-in operator table, two-state recovery."""
# plug-ins add one row:   name: (binding power, right_associative)
BINARY = {"or": (1, False), "xor": (1, False), "and": (2, False)}
PREFIX = {"not": 3}
RESERVED = {"(", ")", "$"}

def parse(tokens, binary=BINARY, prefix=PREFIX, max_errors=None):
    """returns (postfix list, errors[(position, text)], max stack depth). No recursion."""
    out, ops, errors, depth = [], [], [], 0
    want_operand = True
    opened = []                                  # positions of unmatched '('
    def error(i, text):
        if not errors or errors[-1][0] != i: errors.append((i, text))
    def reduce_while(cond):
        while ops and ops[-1] != "(" and cond(ops[-1]): out.append(ops.pop())
    i, n = 0, len(tokens)
    while i < n:
        t = tokens[i]
        if want_operand:
            if t == "(": ops.append(t); opened.append(i)
            elif t in prefix: ops.append(t)
            elif t not in binary and t != ")": out.append(t); want_operand = False
            else:
                error(i, f"missing operand before '{t}'"); out.append("?"); want_operand = False
                continue                          # state has flipped, so progress is guaranteed
        else:
            if t in binary:
                p, right = binary[t]
                bp = lambda o: prefix[o] if o in prefix else binary[o][0]
                reduce_while(lambda o: bp(o) > p or (bp(o) == p and not right))
                ops.append(t); want_operand = True
            elif t == ")":
                reduce_while(lambda o: True)
                if ops: ops.pop(); opened.pop()
                else: error(i, "unmatched ')'")
            else:
                error(i, f"missing operator before '{t}'")
                reduce_while(lambda o: (prefix[o] if o in prefix else binary[o][0]) > 0)
                ops.append(next(iter(binary))); want_operand = True
                continue
        if len(ops) > depth: depth = len(ops)
        i += 1
    if want_operand: error(n, "missing operand at end")
    if opened: error(n, f"'(' opened at token {opened[-1]+1} is never closed")
    while ops:
        o = ops.pop()
        if o != "(": out.append(o)
    return out, errors[:max_errors], depth
```

**Task07/q7.py**

```
import sys, time, random, tracemalloc
from toolkit import *
from redesign import parse, BINARY
g = Grammar('''B -> A B1
B1 -> or A B1 | xor A B1 | ε
A -> N A1
A1 -> and N A1 | ε
N -> not N | ( B ) | id''')
M = g.ll1()
def original(t):                      # Q2 recursive descent, recogniser
    t = t + ["$"]; i = 0
    def eat(x):
        nonlocal i
        if t[i] != x: raise SyntaxError(i)
        i += 1
    def B():
        A()
        while t[i] in ("or","xor"): eat(t[i]); A()
    def A():
        N()
        while t[i] == "and": eat("and"); N()
    def N():
        if t[i] == "not": eat("not"); N()
        elif t[i] == "(": eat("("); B(); eat(")")
        else: eat("id")
    B()
    if t[i] != "$": raise SyntaxError(i)
def table(t):                         # Q2 table-driven LL(1), explicit stack
    t = t + ["$"]; st = ["$","B"]; i = 0; d = 0
    while st:
        X = st.pop(); a = t[i]
        if X in g.N: st += M[X,a][0][::-1]
        else:
            assert X == a; i += 1
        if len(st) > d: d = len(st)
    return d
def nested(n): return ["(", "id", "or"]*n + ["id"] + [")"]*n
print("A. DIAGNOSIS")
lo, hi = 1, 5000
while lo < hi:
    mid = (lo+hi+1)//2
    try: original(nested(mid)); lo = mid
    except RecursionError: hi = mid-1
print(f"  recursive descent: deepest nesting parsed = {lo} (Python recursion limit {sys.getrecursionlimit()}, 3 frames per level); required 100000")
print(f"  LL(1) table parser at depth 100000: maximum stack {table(nested(100000))} entries")
def measure(f, t):
    best = 1e9
    for _ in range(5):
        a = time.perf_counter(); f(t); best = min(best, time.perf_counter()-a)
    tracemalloc.start(); f(t); peak = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
    return best*1000, peak/1e6
print("\nE. DEPTH, TIME AND PARSER MEMORY (best of 5; memory excludes the input token list)")
rows = []
for n in (100, 300, 1000, 10000, 100000):
    t = nested(n); row = [n, len(t)]
    for f in (original, table, parse):
        try: ms, mb = measure(f, t); row.append(f"{ms:.2f} ms / {mb:.2f} MB")
        except RecursionError: row.append("CRASH")
    row.append(parse(t)[2]); rows.append(row)
print(fmt(rows, ["depth","tokens","recursive descent","LL(1) table","redesign","redesign stack"]))
def restart(t):                       # LL(1) with naive restart after each error
    w = t + ["$"]; st = ["$","B"]; i = 0; errs = []
    while i < len(w):
        X = st[-1]; a = w[i]
        if X == "$" and a == "$": break
        if X in g.N and (X,a) in M: st.pop(); st += M[X,a][0][::-1]
        elif X == a: st.pop(); i += 1
        else: errs.append((i, "syntax error")); st = ["$","B"]; i += 1
    return errs
def first_only(t):
    try: original(t); return []
    except SyntaxError as e: return [(e.args[0], "syntax error")]
def make(rng, k):
    t = []
    for c in range(40):                 # 40 clauses joined by and/or
        if c: t.append(rng.choice(["and","or","xor"]))
        t += rng.choice([["id"], ["not","id"], ["(","id","or","id",")"]])
    assert not parse(t)[1]
    marks = []; spots = sorted(rng.sample(range(2, 38), k), reverse=True)
    starts = [0]; d = 0
    for i, x in enumerate(t):
        d += x == "("; d -= x == ")"
        if d == 0 and x in ("and","or","xor"): starts.append(i+1)
    for c in spots:
        s = starts[c]; e = starts[c+1]-1
        kind = rng.choice(["del_operand","del_operator","extra_close","del_close"])
        j = next(q for q in range(s, e) if t[q] == "id")
        if kind == "del_close" and ")" not in t[s:e]: kind = "extra_close"
        before = len(t)
        if kind == "del_operand": del t[j]; p = j
        elif kind == "del_operator": del t[s-1]; p = s-1
        elif kind == "extra_close": t.insert(e, ")"); p = e
        else: p = s + t[s:e].index(")"); del t[p]
        delta = len(t)-before
        marks = [(q+delta, kk) for q, kk in marks] + [(p, kind)]
    return t, marks
def score(msgs, marks):
    free = list(marks); spurious = 0
    for pos, text in msgs:
        hit = next((m for m in free if abs(m[0]-pos) <= 3), None)
        if hit is None and "never closed" in text: hit = next((m for m in free if m[1] == "del_close"), None)
        if hit: free.remove(hit)
        else: spurious += 1
    return len(marks)-len(free), spurious
print("\nE. ERROR REPORTING: 1000 files, 3 injected mistakes each (seed 2026)")
rows = []
for name, f in (("original (stops at first)", first_only), ("LL(1) naive restart", restart), ("redesign", lambda t: parse(t)[1])):
    rng = random.Random(2026); msgs = found = sp = worst = 0
    for _ in range(1000):
        t, marks = make(rng, 3); m = f(t); a, b = score(m, marks); msgs += len(m); found += a; sp += b; worst = max(worst, b)
    rows.append([name, msgs, f"{found}/3000 ({found/30:.1f}%)", sp, f"{sp/3000:.3f}", worst])
print(fmt(rows, ["parser","messages","genuine mistakes found","spurious","spurious per mistake","worst file"]))
print("\nPLUG-IN TEST: add 'implies' with one table row")
ext = dict(BINARY); ext["implies"] = (0.5, True)
print("  postfix of a implies b implies c or d :", parse("a implies b implies c or d".split(), binary=ext)[0])
print("  postfix of a or b xor c and not d     :", parse("a or b xor c and not d".split())[0])
print("\nSAME TREES: ", end="")
def post(t):
    p = 0
    def B():
        nonlocal p
        r = A()
        while p < len(t) and t[p] in ("or","xor"): o = t[p]; p += 1; r = r + A() + [o]
        return r
    def A():
        nonlocal p
        r = N()
        while p < len(t) and t[p] == "and": p += 1; r = r + N() + ["and"]
        return r
    def N():
        nonlocal p
        x = t[p]; p += 1
        if x == "not": return N() + ["not"]
        if x == "(": r = B(); p += 1; return r
        return [x]
    return B()
rng = random.Random(7); same = sum(parse(t)[0] == post(t) for t in (make(rng, 0)[0] for _ in range(500)))
print(f"{same}/500 random valid filters give identical postfix in both designs")
ms = measure(parse, nested(100000))[0]
print(f"\nTHROUGHPUT: budget at 50,000 files/hour = 72.0 ms per file per core; worst-case file = {ms:.1f} ms -> {ms/72:.1f} cores if every file were worst case")
```

# Appendix B. Program output

**Q1**

```
RULE: if ( id > num ) dose num * id ; else dose num ;    (relop stands for the > in the rule)

LEFTMOST DERIVATION
  S
  => M
  => if ( C ) M else M
  => if ( D ) M else M
  => if ( K ) M else M
  => if ( R ) M else M
  => if ( E relop E ) M else M
  => if ( T relop E ) M else M
  => if ( F relop E ) M else M
  => if ( id relop E ) M else M
  => if ( id relop T ) M else M
  => if ( id relop F ) M else M
  => if ( id relop num ) M else M
  => if ( id relop num ) dose E ; else M
  => if ( id relop num ) dose T ; else M
  => if ( id relop num ) dose T * F ; else M
  => if ( id relop num ) dose F * F ; else M
  => if ( id relop num ) dose num * F ; else M
  => if ( id relop num ) dose num * id ; else M
  => if ( id relop num ) dose num * id ; else dose E ;
  => if ( id relop num ) dose num * id ; else dose T ;
  => if ( id relop num ) dose num * id ; else dose F ;
  => if ( id relop num ) dose num * id ; else dose num ;

RIGHTMOST DERIVATION
  S
  => M
  => if ( C ) M else M
  => if ( C ) M else dose E ;
  => if ( C ) M else dose T ;
  => if ( C ) M else dose F ;
  => if ( C ) M else dose num ;
  => if ( C ) dose E ; else dose num ;
  => if ( C ) dose T ; else dose num ;
  => if ( C ) dose T * F ; else dose num ;
  => if ( C ) dose T * id ; else dose num ;
  => if ( C ) dose F * id ; else dose num ;
  => if ( C ) dose num * id ; else dose num ;
  => if ( D ) dose num * id ; else dose num ;
  => if ( K ) dose num * id ; else dose num ;
  => if ( R ) dose num * id ; else dose num ;
  => if ( E relop E ) dose num * id ; else dose num ;
  => if ( E relop T ) dose num * id ; else dose num ;
  => if ( E relop F ) dose num * id ; else dose num ;
  => if ( E relop num ) dose num * id ; else dose num ;
  => if ( T relop num ) dose num * id ; else dose num ;
  => if ( F relop num ) dose num * id ; else dose num ;
  => if ( id relop num ) dose num * id ; else dose num ;

weight=40:  tree A (2*weight)+5 = 85    tree B 2*(weight+5) = 90
weight=70:  tree A (2*weight)+5 = 145    tree B 2*(weight+5) = 150

repaired grammar LR0  : 43 states, 14 conflicting table cells
repaired grammar SLR  : 43 states, 0 conflicting table cells
repaired grammar LALR : 43 states, 0 conflicting table cells
repaired grammar LR1  : 83 states, 0 conflicting table cells

TEST RULES
  PASS accept  if ( id >= num && ! id ) dose num * id + num ; else if ( id < num || id < num ) dose id / num ; else dose num ;
  PASS accept  if ( id ) if ( id ) dose num ; else dose num ;
  PASS accept  dose ( id + num ) * num ;
  PASS reject  if ( id >= ) dose num ;
  PASS reject  dose num
  PASS reject  if id dose num ;

TREE SIZE for the sample rule: parse tree 37 nodes, abstract syntax tree 10 nodes
```

**Q2**

```
1. NAIVE procedure on 'bulk $': RecursionError after 998 nested calls, 0 tokens consumed

5. RECURSIVE DESCENT call trace for: urgent and ( fragile or not insured ) or bulk $
B()
  A()
    N()
      match urgent
    match and
    N()
      match (
      B()
        A()
          N()
            match fragile
        match or
        A()
          N()
            match not
            N()
              match insured
      match )
  match or
  A()
    N()
      match bulk
AST: ('or', ('and', 'urgent', ('or', 'fragile', ('not', 'insured'))), 'bulk')
left associativity of  a or b xor c or d : ('or', ('xor', ('or', 'a', 'b'), 'c'), 'd')

4. FIRST iterations
 pass 1
  S     { id }
  S2    { ( = [ }
  L     {  }
  L2    { , ε }
  B     {  }
  B1    { or xor ε }
  A     {  }
  A1    { and ε }
  N     { ( id not }
 pass 2
  S     { id }
  S2    { ( = [ }
  L     {  }
  L2    { , ε }
  B     {  }
  B1    { or xor ε }
  A     { ( id not }
  A1    { and ε }
  N     { ( id not }
 pass 3
  S     { id }
  S2    { ( = [ }
  L     {  }
  L2    { , ε }
  B     { ( id not }
  B1    { or xor ε }
  A     { ( id not }
  A1    { and ε }
  N     { ( id not }
 pass 4
  S     { id }
  S2    { ( = [ }
  L     { ( id not }
  L2    { , ε }
  B     { ( id not }
  B1    { or xor ε }
  A     { ( id not }
  A1    { and ε }
  N     { ( id not }
 pass 5
  S     { id }
  S2    { ( = [ }
  L     { ( id not }
  L2    { , ε }
  B     { ( id not }
  B1    { or xor ε }
  A     { ( id not }
  A1    { and ε }
  N     { ( id not }
FOLLOW iterations
 pass 1
  S     { $ }
  S2    { $ }
  L     { ) }
  L2    { ) }
  B     { $ ) , ] }
  B1    { $ ) , ] }
  A     { $ ) , ] or xor }
  A1    { $ ) , ] or xor }
  N     { $ ) , ] and or xor }
 pass 2
  S     { $ }
  S2    { $ }
  L     { ) }
  L2    { ) }
  B     { $ ) , ] }
  B1    { $ ) , ] }
  A     { $ ) , ] or xor }
  A1    { $ ) , ] or xor }
  N     { $ ) , ] and or xor }

6. LL(1) PARSING TABLE (only filled entries)
  S  : [id] S→id S2
  S2 : [=] S2→= B;  [(] S2→( L );  [[] S2→[ B ] = B
  L  : [id] L→B L2;  [(] L→B L2;  [not] L→B L2
  L2 : [)] L2→ε;  [,] L2→, L
  B  : [id] B→A B1;  [(] B→A B1;  [not] B→A B1
  B1 : [)] B1→ε;  []] B1→ε;  [,] B1→ε;  [or] B1→or A B1;  [xor] B1→xor A B1;  [$] B1→ε
  A  : [id] A→N A1;  [(] A→N A1;  [not] A→N A1
  A1 : [)] A1→ε;  []] A1→ε;  [,] A1→ε;  [or] A1→ε;  [xor] A1→ε;  [and] A1→and N A1;  [$] A1→ε
  N  : [id] N→id;  [(] N→( B );  [not] N→not N
conflicting cells: 0

STACK PARSER trace (start symbol B)
Stack (top first)      Input                            Action
B $                    id and ( id or not id ) or id $  B → A B1
A B1 $                 id and ( id or not id ) or id $  A → N A1
N A1 B1 $              id and ( id or not id ) or id $  N → id
id A1 B1 $             id and ( id or not id ) or id $  match id
A1 B1 $                and ( id or not id ) or id $     A1 → and N A1
and N A1 B1 $          and ( id or not id ) or id $     match and
N A1 B1 $              ( id or not id ) or id $         N → ( B )
( B ) A1 B1 $          ( id or not id ) or id $         match (
B ) A1 B1 $            id or not id ) or id $           B → A B1
A B1 ) A1 B1 $         id or not id ) or id $           A → N A1
N A1 B1 ) A1 B1 $      id or not id ) or id $           N → id
id A1 B1 ) A1 B1 $     id or not id ) or id $           match id
A1 B1 ) A1 B1 $        or not id ) or id $              A1 → ε
B1 ) A1 B1 $           or not id ) or id $              B1 → or A B1
or A B1 ) A1 B1 $      or not id ) or id $              match or
A B1 ) A1 B1 $         not id ) or id $                 A → N A1
N A1 B1 ) A1 B1 $      not id ) or id $                 N → not N
not N A1 B1 ) A1 B1 $  not id ) or id $                 match not
N A1 B1 ) A1 B1 $      id ) or id $                     N → id
id A1 B1 ) A1 B1 $     id ) or id $                     match id
A1 B1 ) A1 B1 $        ) or id $                        A1 → ε
B1 ) A1 B1 $           ) or id $                        B1 → ε
) A1 B1 $              ) or id $                        match )
A1 B1 $                or id $                          A1 → ε
B1 $                   or id $                          B1 → or A B1
or A B1 $              or id $                          match or
A B1 $                 id $                             A → N A1
N A1 B1 $              id $                             N → id
id A1 B1 $             id $                             match id
A1 B1 $                $                                A1 → ε
B1 $                   $                                B1 → ε
$                      $                                accept

7. ERROR input: urgent and or bulk
Stack (top first)  Input           Action
B $                id and or id $  B → A B1
A B1 $             id and or id $  A → N A1
N A1 B1 $          id and or id $  N → id
id A1 B1 $         id and or id $  match id
A1 B1 $            and or id $     A1 → and N A1
and N A1 B1 $      and or id $     match and
N A1 B1 $          or id $         ERROR at token 3 'or'

Non-LL(1) example  P→ i t P P2 | a ; P2→ e P | ε   table[P2,e] = ['e P', 'ε']

BACKTRACKING calls of B for nesting depth n (predictive needs n+1)
  n=1   backtracking=3        predictive=2
  n=5   backtracking=63       predictive=6
  n=10  backtracking=2047     predictive=11
  n=15  backtracking=65535    predictive=16
  n=18  backtracking=524287   predictive=19
```

**Q3**

```
SHIFT-REDUCE for  id or id and id
Stack          Input              Action
               id or id and id $  shift 5
id             or id and id $     reduce F → id
F              or id and id $     reduce T → F
T              or id and id $     reduce E → T
E              or id and id $     shift 6
E or           id and id $        shift 5
E or id        and id $           reduce F → id
E or F         and id $           reduce T → F
E or T         and id $           shift 7
E or T and     id $               shift 5
E or T and id  $                  reduce F → id
E or T and F   $                  reduce T → T and F
E or T         $                  reduce E → E or T
E              $                  accept

shift/reduce:  E→E or E | id
  conflicts: {'state 4, lookahead or': ['s3', 'r1']}

reduce/reduce:  S→A | B ; A→id ; B→id
  conflicts: {'state 4, lookahead $': ['r4', 'r3']}

PRECEDENCE RELATION TABLE (row = terminal on stack, column = next input)
a\b  id   or  and  ->  not  (    )    $
id   err  >   >    >   err  err  >    >
or   <    >   <    >   <    <    >    >
and  <    >   >    >   <    <    >    >
->   <    <   <    <   <    <    >    >
not  <    >   >    >   <    <    >    >
(    <    <   <    <   <    <    =    err
)    err  >   >    >   err  err  >    >
$    <    <   <    <   <    <    err  acc

PARSE: id or id and id and id -> id -> id
Stack                                                       Input                                 Action
$                                                           id or id and id and id -> id -> id $  $ < id: shift
$ id                                                        or id and id and id -> id -> id $     id > or: reduce id
$ [id]                                                      or id and id and id -> id -> id $     $ < or: shift
$ [id] or                                                   id and id and id -> id -> id $        or < id: shift
$ [id] or id                                                and id and id -> id -> id $           id > and: reduce id
$ [id] or [id]                                              and id and id -> id -> id $           or < and: shift
$ [id] or [id] and                                          id and id -> id -> id $               and < id: shift
$ [id] or [id] and id                                       and id -> id -> id $                  id > and: reduce id
$ [id] or [id] and [id]                                     and id -> id -> id $                  and > and: reduce E and E
$ [id] or [[id] and [id]]                                   and id -> id -> id $                  or < and: shift
$ [id] or [[id] and [id]] and                               id -> id -> id $                      and < id: shift
$ [id] or [[id] and [id]] and id                            -> id -> id $                         id > ->: reduce id
$ [id] or [[id] and [id]] and [id]                          -> id -> id $                         and > ->: reduce E and E
$ [id] or [[[id] and [id]] and [id]]                        -> id -> id $                         or > ->: reduce E or E
$ [[id] or [[[id] and [id]] and [id]]]                      -> id -> id $                         $ < ->: shift
$ [[id] or [[[id] and [id]] and [id]]] ->                   id -> id $                            -> < id: shift
$ [[id] or [[[id] and [id]] and [id]]] -> id                -> id $                               id > ->: reduce id
$ [[id] or [[[id] and [id]] and [id]]] -> [id]              -> id $                               -> < ->: shift
$ [[id] or [[[id] and [id]] and [id]]] -> [id] ->           id $                                  -> < id: shift
$ [[id] or [[[id] and [id]] and [id]]] -> [id] -> id        $                                     id > $: reduce id
$ [[id] or [[[id] and [id]] and [id]]] -> [id] -> [id]      $                                     -> > $: reduce E -> E
$ [[id] or [[[id] and [id]] and [id]]] -> [[id] -> [id]]    $                                     -> > $: reduce E -> E
$ [[[id] or [[[id] and [id]] and [id]]] -> [[id] -> [id]]]  $                                     accept
Tree: [[[id] or [[[id] and [id]] and [id]]] -> [[id] -> [id]]]

PARSE: not id and ( id -> id ) or id
Stack                                        Input                            Action
$                                            not id and ( id -> id ) or id $  $ < not: shift
$ not                                        id and ( id -> id ) or id $      not < id: shift
$ not id                                     and ( id -> id ) or id $         id > and: reduce id
$ not [id]                                   and ( id -> id ) or id $         not > and: reduce not E
$ [not [id]]                                 and ( id -> id ) or id $         $ < and: shift
$ [not [id]] and                             ( id -> id ) or id $             and < (: shift
$ [not [id]] and (                           id -> id ) or id $               ( < id: shift
$ [not [id]] and ( id                        -> id ) or id $                  id > ->: reduce id
$ [not [id]] and ( [id]                      -> id ) or id $                  ( < ->: shift
$ [not [id]] and ( [id] ->                   id ) or id $                     -> < id: shift
$ [not [id]] and ( [id] -> id                ) or id $                        id > ): reduce id
$ [not [id]] and ( [id] -> [id]              ) or id $                        -> > ): reduce E -> E
$ [not [id]] and ( [[id] -> [id]]            ) or id $                        ( = ): shift
$ [not [id]] and ( [[id] -> [id]] )          or id $                          ) > or: reduce ( E )
$ [not [id]] and [[id] -> [id]]              or id $                          and > or: reduce E and E
$ [[not [id]] and [[id] -> [id]]]            or id $                          $ < or: shift
$ [[not [id]] and [[id] -> [id]]] or         id $                             or < id: shift
$ [[not [id]] and [[id] -> [id]]] or id      $                                id > $: reduce id
$ [[not [id]] and [[id] -> [id]]] or [id]    $                                or > $: reduce E or E
$ [[[not [id]] and [[id] -> [id]]] or [id]]  $                                accept
Tree: [[[not [id]] and [[id] -> [id]]] or [id]]
```

**Q4**

```
ALL LR(0) ITEMS
  S' → • S
  S' → S •
  S → • L
  S → L •
  L → • L , I
  L → L • , I
  L → L , • I
  L → L , I •
  L → • I
  L → I •
  I → • id
  I → id •
  I → • [ L ]
  I → [ • L ]
  I → [ L • ]
  I → [ L ] •
Settings grammar: productions
  (0) S' → S
  (1) S → L
  (2) L → L , I
  (3) L → I
  (4) I → id
  (5) I → [ L ]
I0: I → • [ L ] | I → • id | L → • I | L → • L , I | S → • L | S' → • S
I1: L → I •
I2: L → L • , I | S → L •
I3: S' → S •
I4: I → [ • L ] | I → • [ L ] | I → • id | L → • I | L → • L , I
I5: I → id •
I6: I → • [ L ] | I → • id | L → L , • I
I7: I → [ L • ] | L → L • , I
I8: L → L , I •
I9: I → [ L ] •
GOTO: I0-I->I1, I0-L->I2, I0-S->I3, I0-[->I4, I0-id->I5, I2-,->I6, I4-I->I1, I4-L->I7, I4-[->I4, I4-id->I5, I6-I->I8, I6-[->I4, I6-id->I5, I7-,->I6, I7-]->I9

FIRST
  S     { [ id }
  L     { [ id }
  I     { [ id }
FOLLOW
  S     { $ }
  L     { $ , ] }
  I     { $ , ] }

SLR(1) ACTION / GOTO
state  ,   id  [   ]   $    S  L  I
0          s5  s4           3  2  1
1      r3          r3  r3
2      s6              r1
3                      acc
4          s5  s4              7  1
5      r4          r4  r4
6          s5  s4                 8
7      s6          s9
8      r2          r2  r2
9      r5          r5  r5

TRACE [ id , id ] $
States     Symbols   Input          Action
0                    [ id , id ] $  shift 4
0 4        [         id , id ] $    shift 5
0 4 5      [ id      , id ] $       reduce I → id
0 4 1      [ I       , id ] $       reduce L → I
0 4 7      [ L       , id ] $       shift 6
0 4 7 6    [ L ,     id ] $         shift 5
0 4 7 6 5  [ L , id  ] $            reduce I → id
0 4 7 6 8  [ L , I   ] $            reduce L → L , I
0 4 7      [ L       ] $            shift 9
0 4 7 9    [ L ]     $              reduce I → [ L ]
0 1        I         $              reduce L → I
0 2        L         $              reduce S → L
0 3        S         $              accept

TRACE [ id id ] $
States  Symbols  Input        Action
0                [ id id ] $  shift 4
0 4     [        id id ] $    shift 5
0 4 5   [ id     id ] $       ERROR at token 3 'id'

Non-SLR grammar: productions
  (0) S' → S
  (1) S → A a
  (2) S → b A c
  (3) S → d c
  (4) S → b d a
  (5) A → d
I0: A → • d | S → • A a | S → • b A c | S → • b d a | S → • d c | S' → • S
I1: S → A • a
I2: S' → S •
I3: A → • d | S → b • A c | S → b • d a
I4: A → d • | S → d • c
I5: S → A a •
I6: S → b A • c
I7: A → d • | S → b d • a
I8: S → d c •
I9: S → b A c •
I10: S → b d a •
GOTO: I0-A->I1, I0-S->I2, I0-b->I3, I0-d->I4, I1-a->I5, I3-A->I6, I3-d->I7, I4-c->I8, I6-c->I9, I7-a->I10
FOLLOW(A) = ['a', 'c']

LR FAMILY COMPARISON
  settings          LR0    states=10  conflicts=1 
  settings          SLR    states=10  conflicts=0 []
  settings          LALR   states=10  conflicts=0 
  settings          LR1    states=17  conflicts=0 
  S→Aa|bAc|dc|bda   LR0    states=11  conflicts=2 
  S→Aa|bAc|dc|bda   SLR    states=11  conflicts=2 [('I4', 'c', ['s8', 'r5']), ('I7', 'a', ['s10', 'r5'])]
  S→Aa|bAc|dc|bda   LALR   states=11  conflicts=0 
  S→Aa|bAc|dc|bda   LR1    states=11  conflicts=0 
```

**Q5**

```
LL(1) conflicts: 0   SLR(1) conflicts: 0

SYNCHRONISING SETS (FOLLOW ∪ { ; from where $ })
  Q    ['$', ';', 'from', 'where']
  Cols ['$', ';', 'from', 'where']
  CR   ['$', ';', 'from', 'where']
  W    ['$', ';', 'from', 'where']
  C    ['$', ')', ';', 'from', 'where']
  CT   ['$', ')', ';', 'from', 'where']
  R    ['$', ')', ';', 'and', 'from', 'or', 'where']
  O    ['$', ')', ';', 'and', 'from', 'or', 'relop', 'where']

DETECTION POINTS
error            LL(1) detects at  SLR(1) detects at  SLR reductions just before
missing comma    3 'age'           3 'age'            0
missing FROM     3 'student'       3 'student'        0
unmatched (      10 ';'            10 ';'             4
== for =         7 '=='            7 '=='             0
missing operand  8 ';'             8 ';'              0
misspelt SELECT  1 'SELEC'         1 'SELEC'          0
missing ;        5 '$'             5 '$'              0

RECOVERY MEASUREMENT  (messages / spurious / first message names the real mistake)
error            naive restart  panic mode   phrase-level  error productions
missing comma    8/7/yes        1/0/yes      1/0/yes       1/0/yes
missing FROM     6/5/yes        2/1/yes      3/2/no        2/1/no
unmatched (      1/0/yes        1/0/yes      1/0/yes       1/0/yes
== for =         3/2/yes        3/2/yes      1/0/yes       1/0/yes
missing operand  1/0/no         1/0/no       1/0/yes       1/0/no
misspelt SELECT  5/4/yes        3/2/yes      1/0/yes       3/2/yes
missing ;        1/0/yes        1/0/yes      1/0/yes       1/0/yes
TOTAL            25/18/6 of 7   12/5/6 of 7  9/2/6 of 7    10/3/5 of 7

PHRASE-LEVEL MESSAGES
  missing comma     [(3, "missing ',' before 'age'")]
  missing FROM      [(3, "missing ',' before 'student'"), (5, "expected ,/from, found 'WHERE'"), (6, "expected id, found 'WHERE'")]
  unmatched (       [(10, "missing ')' before ';'")]
  == for =          [(7, "found '==', expected '='")]
  missing operand   [(8, "missing value before ';'")]
  misspelt SELECT   [(1, "'SELEC' is not a keyword, did you mean SELECT?")]
  missing ;         [(5, "expected ;/where, found 'end of input'")]

PANIC-MODE RECOVERY TRACE: SELECT name age FROM student WHERE age > 18 ;
Stack (top first)          Input                                            Action
Q $                        SELECT name age FROM student WHERE age > 18 ; $  Q → select Cols from id W ;
select Cols from id W ; $  SELECT name age FROM student WHERE age > 18 ; $  match
Cols from id W ; $         name age FROM student WHERE age > 18 ; $         Cols → id CR
id CR from id W ; $        name age FROM student WHERE age > 18 ; $         match
CR from id W ; $           age FROM student WHERE age > 18 ; $              error: skip 'age'
CR from id W ; $           FROM student WHERE age > 18 ; $                  CR → ε
from id W ; $              FROM student WHERE age > 18 ; $                  match
id W ; $                   student WHERE age > 18 ; $                       match
W ; $                      WHERE age > 18 ; $                               W → where C
where C ; $                WHERE age > 18 ; $                               match
C ; $                      age > 18 ; $                                     C → R CT
R CT ; $                   age > 18 ; $                                     R → O relop O
O relop O CT ; $           age > 18 ; $                                     O → id
id relop O CT ; $          age > 18 ; $                                     match
relop O CT ; $             > 18 ; $                                         match
O CT ; $                   18 ; $                                           O → num
num CT ; $                 18 ; $                                           match
CT ; $                     ; $                                              CT → ε
; $                        ; $                                              match
[(3, "expected ,/from, found 'age'")]
```

**Q6**

```
== ambiguous.y
../ambiguous.y: warning: 81 shift/reduce conflicts [-Wconflicts-sr]
#define YYNSTATES  55
#define YYNRULES  26
#define YYNNTS  6
#define YYLAST   122
== precedence.y
conflicts: none
#define YYNSTATES  55
#define YYNRULES  26
#define YYNNTS  6
#define YYLAST   137
== layered.y
conflicts: none
#define YYNSTATES  63
#define YYNRULES  34
#define YYNNTS  14
#define YYLAST   71

== states with conflicts in ambiguous.y
State 27 conflicts: 8 shift/reduce
State 29 conflicts: 8 shift/reduce
State 42 conflicts: 8 shift/reduce
State 43 conflicts: 8 shift/reduce
State 44 conflicts: 8 shift/reduce
State 45 conflicts: 8 shift/reduce
State 46 conflicts: 1 shift/reduce
State 47 conflicts: 8 shift/reduce
State 48 conflicts: 8 shift/reduce
State 49 conflicts: 8 shift/reduce
State 50 conflicts: 8 shift/reduce

== one conflicting state
State 29

   13 expr: expr • '+' expr
   14     | expr • '-' expr
   15     | expr • '*' expr
   16     | expr • '/' expr
   17     | expr • POW expr
   18     | expr • CMP expr
   19     | expr • AND expr
   20     | expr • OR expr
   21     | '-' expr •  [CMP, AND, OR, POW, ';', ')', '+', '-', '*', '/']

    CMP  shift, and go to state 30
    AND  shift, and go to state 31
    OR   shift, and go to state 32
    POW  shift, and go to state 33
    '+'  shift, and go to state 35
    '-'  shift, and go to state 36
    '*'  shift, and go to state 37
    '/'  shift, and go to state 38

    CMP       [reduce using rule 21 (expr)]
    AND       [reduce using rule 21 (expr)]
    OR        [reduce using rule 21 (expr)]
    POW       [reduce using rule 21 (expr)]
    '+'       [reduce using rule 21 (expr)]
    '-'       [reduce using rule 21 (expr)]
    '*'       [reduce using rule 21 (expr)]
    '/'       [reduce using rule 21 (expr)]
    $default  reduce using rule 21 (expr)

    shift/reduce conflict on token '+':
       21 expr: '-' expr •
       13 expr: expr • '+' expr
      Example: '-' expr • '+' expr
      Shift derivation
        expr
        ↳ 21: '-' expr
                  ↳ 13: expr • '+' expr
      Reduce derivation
        expr
        ↳ 13: expr             '+' expr
              ↳ 21: '-' expr •

    shift/reduce conflict on token '-':
       21 expr: '-' expr •
       14 expr: expr • '-' expr
      Example: '-' expr • '-' expr
      Shift derivation
        expr
        ↳ 21: '-' expr
                  ↳ 14: expr • '-' expr
      Reduce derivation
        expr
        ↳ 14: expr             '-' expr
              ↳ 21: '-' expr •

    shift/reduce conflict on token '*':
       21 expr: '-' expr •
       15 expr: expr • '*' expr
      Example: '-' expr • '*' expr
      Shift derivation
        expr
        ↳ 21: '-' expr
                  ↳ 15: expr • '*' expr
      Reduce derivation
        expr
        ↳ 15: expr             '*' expr
              ↳ 21: '-' expr •

    shift/reduce conflict on token '/':
       21 expr: '-' expr •
       16 expr: expr • '/' expr
      Example: '-' expr • '/' expr
      Shift derivation
        expr
        ↳ 21: '-' expr
                  ↳ 16: expr • '/' expr
      Reduce derivation
        expr
        ↳ 16: expr             '/' expr
              ↳ 21: '-' expr •

    shift/reduce conflict on token POW:
       21 expr: '-' expr •
       17 expr: expr • POW expr
      Example: '-' expr • POW expr
      Shift derivation
        expr
        ↳ 21: '-' expr
                  ↳ 17: expr • POW expr
      Reduce derivation
        expr
        ↳ 17: expr             POW expr
              ↳ 21: '-' expr •

    shift/reduce conflict on token CMP:
       21 expr: '-' expr •
       18 expr: expr • CMP expr
      Example: '-' expr • CMP expr
      Shift derivation
        expr
        ↳ 21: '-' expr
                  ↳ 18: expr • CMP expr
      Reduce derivation
        expr
        ↳ 18: expr             CMP expr
              ↳ 21: '-' expr •

    shift/reduce conflict on token AND:
       21 expr: '-' expr •
       19 expr: expr • AND expr
      Example: '-' expr • AND expr
      Shift derivation
        expr
        ↳ 21: '-' expr
                  ↳ 19: expr • AND expr
      Reduce derivation
        expr
        ↳ 19: expr             AND expr
              ↳ 21: '-' expr •

    shift/reduce conflict on token OR:
       21 expr: '-' expr •
       20 expr: expr • OR expr
      Example: '-' expr • OR expr
      Shift derivation
        expr
        ↳ 21: '-' expr
                  ↳ 20: expr • OR expr
      Reduce derivation
        expr
        ↳ 20: expr             OR expr
              ↳ 21: '-' expr •




== rr.y
rr.y: warning: 1 reduce/reduce conflict [-Wconflicts-rr]
rr.y: note: rerun with option '-Wcounterexamples' to generate conflict counterexamples
rr.y:5.5-35: warning: rule useless in parser due to conflicts [-Wother]
    5 | b : ID { puts("reduced b -> ID"); } ;
State 1

    3 a: ID •  [$end]
    4 b: ID •  [$end]

    $end      reduce using rule 3 (a)
    $end      [reduce using rule 4 (b)]
    $default  reduce using rule 3 (a)

    reduce/reduce conflict on token $end:
        3 a: ID •
        4 b: ID •
      Example: ID •
      First reduce derivation
        s
        ↳ 1: a
             ↳ 3: ID •
      Second reduce derivation
        s
        ↳ 2: b
             ↳ 4: ID •




== ifelse.y
ifelse.y: warning: 1 shift/reduce conflict [-Wconflicts-sr]
ifelse.y: note: rerun with option '-Wcounterexamples' to generate conflict counterexamples
State 6

    1 s: IF COND s •  [$end, ELSE]
    2  | IF COND s • ELSE s

    ELSE  shift, and go to state 7

    ELSE      [reduce using rule 1 (s)]
    $default  reduce using rule 1 (s)

    shift/reduce conflict on token ELSE:
        1 s: IF COND s •
        2 s: IF COND s • ELSE s
      Example: IF COND IF COND s • ELSE s
      Shift derivation
        s
        ↳ 1: IF COND s
                     ↳ 2: IF COND s • ELSE s
      Reduce derivation
        s
        ↳ 2: IF COND s                ELSE s
                     ↳ 1: IF COND s •




== sample run (precedence.y)
(decl limit)
(decl price)
(decl qty)
(decl fee)
(= limit (- (* price (** qty 2)) fee))
(ifelse (and (> limit 1000) (not (== qty 0))) (then-else (= limit (neg (** 2 2))) (= limit (** 2 (** 3 2)))))
mid-rule action: condition reduced, body not yet read
(while (< qty 10) (seq  (= qty (+ qty 1))))
errors reported: 0

== sample run (layered.y)
(decl limit)
(decl price)
(decl qty)
(decl fee)
(= limit (- (* price (** qty 2)) fee))
(ifelse (and (> limit 1000) (not (== qty 0))) (then-else (= limit (neg (** 2 2))) (= limit (** 2 (** 3 2)))))
(while (< qty 10) (seq  (= qty (+ qty 1))))
errors reported: 0

== wrong-tree input with ambiguous.y
(decl x)
(= x (* 2 (+ 3 4)))
(= x (- 10 (- 3 2)))
errors reported: 0

== wrong-tree input with precedence.y
(decl x)
(= x (+ (* 2 3) 4))
(= x (- (- 10 3) 2))
errors reported: 0

== wrong-tree input with layered.y
(decl x)
(= x (+ (* 2 3) 4))
(= x (- (- 10 3) 2))
errors reported: 0

== three mistakes (precedence.y)
(decl a)
(decl b)
line 2: syntax error, unexpected '+'
(error)
line 3: syntax error, unexpected ')'
(error)
line 4: syntax error, unexpected ID
(error)
(= b 3)
errors reported: 3
```

**Q7**

```
A. DIAGNOSIS
  recursive descent: deepest nesting parsed = 331 (Python recursion limit 1000, 3 frames per level); required 100000
  LL(1) table parser at depth 100000: maximum stack 300004 entries

E. DEPTH, TIME AND PARSER MEMORY (best of 5; memory excludes the input token list)
depth   tokens  recursive descent  LL(1) table          redesign            redesign stack
100     401     0.04 ms / 0.00 MB  0.19 ms / 0.01 MB    0.06 ms / 0.00 MB   200
300     1201    0.14 ms / 0.01 MB  0.58 ms / 0.02 MB    0.18 ms / 0.02 MB   600
1000    4001    CRASH              2.09 ms / 0.06 MB    0.60 ms / 0.06 MB   2000
10000   40001   CRASH              20.35 ms / 0.57 MB   6.10 ms / 0.66 MB   20000
100000  400001  CRASH              203.17 ms / 5.84 MB  63.55 ms / 6.52 MB  200000

E. ERROR REPORTING: 1000 files, 3 injected mistakes each (seed 2026)
parser                     messages  genuine mistakes found  spurious  spurious per mistake  worst file
original (stops at first)  1000      996/3000 (33.2%)        4         0.001                 1
LL(1) naive restart        5065      2653/3000 (88.4%)       2412      0.804                 6
redesign                   2774      2772/3000 (92.4%)       2         0.001                 1

PLUG-IN TEST: add 'implies' with one table row
  postfix of a implies b implies c or d : ['a', 'b', 'c', 'd', 'or', 'implies', 'implies']
  postfix of a or b xor c and not d     : ['a', 'b', 'or', 'c', 'd', 'not', 'and', 'xor']

SAME TREES: 500/500 random valid filters give identical postfix in both designs

THROUGHPUT: budget at 50,000 files/hour = 72.0 ms per file per core; worst-case file = 64.1 ms -> 0.9 cores if every file were worst case
```

