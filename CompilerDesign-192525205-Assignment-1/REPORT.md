---
title: "Assignment 1 (CO1): A DroneScript Compiler Front-End using LEX"
subtitle: "Compiler Design, Unit I · SIMATS Engineering"
---

|Item|Details|
|---|---|
|Student name|Saai Vardhan D|
|Register number|192525205|
|Faculty|Dr. G. Appasami|
|Nature|Individual|
|Total marks|50|

# Task 1: Language processors


|Processor|What it does|Fit for DroneScript|
|---|---|---|
|Compiler|Translates the whole program before execution and reports errors|Unsafe missions are rejected before take-off; small run-time load|
|Interpreter|Reads and executes statement by statement|An error may appear only in flight; costs processor time and battery|
|Assembler|Translates assembly mnemonics to machine code|Useful only as the last step for a controller|
|Hybrid|Compiles to intermediate bytecode, which a virtual machine interprets|One checked bytecode runs on different controllers|

The **preprocessor** expands depot constants and included files before compilation. The **linker** joins the compiled mission with shared modules such as approved routes and geofences. The **loader** places the final image into the drone's memory, adjusting addresses, before execution.

**Choice: a hybrid compiler.** All analysis runs on the ATMC server, so the drone spends no battery parsing text and never receives a mission that failed a check. The drone runs only a small interpreter for compact bytecode, which still reads battery, wind and time at run time.

![](Task01/outputs/language_system.png){width=3.6in}

# Task 2: Phases of a compiler

Output for the sample mission at each phase, produced by `Task02/phases.py`. The tokens come from the real LEX scanner; the later phases are a small demonstration written for this single mission form, and the target code is for an illustrative controller.

```
PHASE 1 - LEXICAL ANALYSIS (token stream)
<MISSION,MISSION> <IDENTIFIER,med_run> <IF,IF> <IDENTIFIER,battery> <RELOP,>=> <INTEGER,40> <AND,AND> <IDENTIFIER,wind> <RELOP,<> <INTEGER,25> <AND,AND> <IDENTIFIER,time> <RELOP,<=> <TIME,18:30> <THEN,THEN> <GOTO,GOTO> <DECIMAL,13.0827> <DECIMAL,80.2707> <ALT,ALT> <INTEGER,120> <LOG,LOG> <STRING,"Deliver medicine"> <SEMI,;>

PHASE 2 - SYNTAX ANALYSIS (syntax tree)
Mission(med_run)
|-- If
|   |-- AND
|   |   |-- >=(battery, 40)
|   |   |-- <(wind, 25)
|   |   |-- <=(time, 18:30)
|-- Then
    |-- Goto(lat=13.0827, lon=80.2707)
    |-- Alt(120)
    |-- Log("Deliver medicine")

PHASE 3 - SEMANTIC ANALYSIS
  PASS  battery is declared (int percent)
  PASS  battery >= 40 has compatible types
  PASS  wind is declared (int km/h)
  PASS  wind < 25 has compatible types
  PASS  time is declared (time of day)
  PASS  time <= 18:30 has compatible types
  PASS  battery threshold within 0..100
  PASS  latitude within -90..90
  PASS  longitude within -180..180
  PASS  altitude within 0..120 m

PHASE 4 - INTERMEDIATE CODE (three-address code)
  t1 = battery >= 40
  t2 = wind < 25
  t3 = time <= 18:30
  t4 = t1 && t2
  t5 = t4 && t3
  ifFalse t5 goto L1
  goto_wp 13.0827, 80.2707
  set_alt 120
  log "Deliver medicine"
L1:

PHASE 5 - OPTIMISATION (short-circuit jumps, no temporaries, time folded to minutes)
  ifFalse battery >= 40 goto L1
  ifFalse wind < 25 goto L1
  ifFalse time <= 1110 goto L1
  goto_wp 13.0827, 80.2707
  set_alt 120
  log "Deliver medicine"
L1:

PHASE 6 - CODE GENERATION (illustrative flight-controller bytecode)
  LOAD  BATTERY
  CMPI  40
  JLT   END
  LOAD  WIND
  CMPI  25
  JGE   END
  LOAD  TIME
  CMPI  1110
  JGT   END
  WAYPT 13.0827 80.2707
  ALT   120
  LOG   "Deliver medicine"
END:
  HALT

SYMBOL TABLE
  name      kind        type
  med_run   mission     -
  battery   sensor      int percent
  wind      sensor      int km/h
  time      sensor      time of day

ERROR HANDLER: receives lexical, syntax and semantic errors with line numbers; this mission has none.
```

The **symbol table** holds each identifier and its type; lexical analysis inserts it, semantic analysis fills in the type, and code generation reads it. The **error handler** collects errors from every phase with line numbers and blocks upload if any exist.
# Task 3: Grouping of phases

The **front end** (lexical, syntax, semantic analysis and intermediate code) depends only on DroneScript. The **back end** (optimisation and code generation) depends on the flight controller. With one common front end, a new controller needs only a new back end, and every depot's mission is checked by the same rules.

![](Task03/outputs/grouping.png){width=4.2in}


A **pass** is one complete reading of the source or of an intermediate form. DroneScript declares nothing before use and has no forward jumps, so lexical, syntax and semantic analysis can share **one pass**, with the parser calling `yylex()` for each token. A second pass over the intermediate code is used for optimisation and target code. This keeps memory use low for large files while keeping the back ends separate.


# Task 4: Compiler construction tools

|Tool category|Example|Place in DroneScript compiler|
|---|---|---|
|Scanner generator|LEX / Flex|Builds the token recogniser|
|Parser generator|YACC / Bison|Builds the mission grammar checker|
|Syntax-directed translation engine|Bison actions|Builds the tree and three-address code|
|Code generator generator|iburg, LLVM TableGen|Maps intermediate code to each controller|
|Data-flow analysis engine|LLVM analysis passes|Finds unreachable or contradictory conditions|
|Compiler construction toolkit|LLVM, ANTLR|Integrates the phases|

**Why LEX instead of a hand-written scanner:** patterns are declared, not coded, so a new token is one rule; longest match and rule priority are handled automatically; and the rules match the written specification line for line. Here `dronescript.l` is 111 lines and Flex generates a C file many times larger (2237 lines). A hand-written scanner can be faster (see Task 12B) but is harder to change safely.
# Task 5: Role of the lexical analyzer

The lexical analyzer reads characters, groups them into lexemes and returns tokens. The parser requests the next token with `yylex()`; identifiers are installed in the symbol table and the entry is passed back in `yylval`. It also removes white space and comments and counts lines.

|Term|Meaning|DroneScript example|
|---|---|---|
|Token|Category|TIME, RELOP, IDENTIFIER|
|Pattern|Rule for the category|([01][0-9]\|2[0-3]):[0-5][0-9]|
|Lexeme|Matched text|18:30, >=, med_run|

**Why separate from syntax analysis:** simpler grammar, one place for comments and white space, faster specialised input handling, and input-format changes do not touch the parser.

**Input buffering:** the input is held in two halves (a buffer pair) of N characters. `lexemeBegin` marks the start of the current lexeme and `forward` scans ahead. Each half ends with a **sentinel** (EOF), so one test per character detects both end of buffer and end of file; the other half is reloaded only when the sentinel is met.

**Faulty lines**

|Line|Error|Recovery|
|---|---|---|
|time <= 25:61|Hour 25 and minute 61 are invalid|Consume 25:61 as one error token, report, continue|
|LOG "Battery low ;|String has no closing quote|Report, discard to end of line, resume on the next line|
|battery >= 40 $ wind < 25|$ is not in the alphabet|Delete the one character, report, continue (parser will then expect AND)|
Actual scanner output:

```
line 1     IDENTIFIER  time
line 1     RELOP       <=
line 1     LEXICAL ERROR: invalid time (00:00 to 23:59): 25:61
line 1     ERROR       25:61
line 2     LOG         LOG
line 2     LEXICAL ERROR: unterminated string: "Battery low ;
line 2     ERROR       "Battery low ;
line 3     IDENTIFIER  battery
line 3     RELOP       >=
line 3     INTEGER     40
line 3     LEXICAL ERROR: illegal character: $
line 3     ERROR       $
line 3     IDENTIFIER  wind
line 3     RELOP       <
line 3     INTEGER     25
SUMMARY missions=0 lines=3 tokens=12 lex_errors=3 range_errors=0 time_ms=0.028
```
# Task 6: Specification of tokens

A **string** is a finite sequence of symbols from an alphabet; a **language** is a set of strings. Languages combine by **union** (L ∪ M), **concatenation** (LM) and **closure** (L\* for zero or more, L+ for one or more). For example, IDENTIFIER is letter (letter ∪ digit)\*.

|Token|Pattern|Sample lexeme|Attribute|
|---|---|---|---|
|Keyword (10)|exact word|MISSION|none (token code)|
|IDENTIFIER|letter (letter\|digit)*|battery|symbol table entry|
|INTEGER|-?digit+|40|integer value|
|DECIMAL|-?digit+ . digit+|13.0827|real value|
|TIME|hour : minute|18:30|minutes after midnight|
|STRING|" [^"\n]* "|"Deliver medicine"|the text|
|RELOP|<=, >=, ==, !=, <, >|>=|operator|
|SEMI|;|;|none|
|COMMENT, white space|(# or //) [^\n]*|# note|removed, no token|

**Regular definitions**

```
keyword  -> MISSION|IF|AND|OR|THEN|GOTO|ALT|LOG|LAND|RETURN
letter_  -> [A-Za-z_]
digit    -> [0-9]
id       -> letter_ (letter_ | digit)*
integer  -> -? digit+
decimal  -> -? digit+ . digit+
hour     -> [01][0-9] | 2[0-3]
minute   -> [0-5][0-9]
time     -> hour : minute
string   -> " [^"\n]* "
relop    -> <= | >= | == | != | < | >
comment  -> (# | //) [^\n]*
altitude -> [0-9] | [1-9][0-9] | 1[01][0-9] | 120
```

**Keywords and identifiers:** both match the identifier pattern. In LEX the keyword rules are listed first, so on an equal-length match the keyword wins; `IFX` is longer and is therefore an identifier. Keywords are case-sensitive.

**Why altitude cannot rely on the scanner alone:** `121` is a legal INTEGER elsewhere (for example `battery >= 121` is lexically fine), and the scanner sees one token without knowing its role. The range is properly a semantic check after `ALT`. My scanner adds a small context hook for `GOTO` and `ALT` so that these are caught early, but it does not replace semantic analysis.

Exhaustive check of the time and altitude definitions:

```
TIME: 10000 strings tried, 1440 accepted, from 00:00 to 23:59
ALTITUDE: 0..999 tried, 121 accepted, from 0 to 120
```
# Task 7: Recognition of tokens

q0 is the start state, double circles are accepting states, and **\*** marks states that retract one character (the lookahead is returned to the input).

**Relational operators**

![](Task07/outputs/relop.png){width=3.8in}

**Identifiers and keywords**

![](Task07/outputs/identifier.png){width=4.5in}

**Integers and decimals**

![](Task07/outputs/number.png){width=6in}

**Time (HH:MM)**

![](Task07/outputs/time.png){width=6in}


A digit run can start either a number or a time, so the scanner follows both and keeps the longest match.

**Lookahead:** after `<`, one more character is read. If it is `=` the token is `<=`; otherwise that character is retracted and the token is `<`.

**Hand traces from the sample mission**

|Lexeme|Trace|Result|
|---|---|---|
|>=  (then space)|q0 →(>) q4 →(=) q5|RELOP GE, no retraction|
|< (then space)|q0 →(<) q1 →(space) q3*|RELOP LT, retract 1|
|18:30|q0 →(1) q1 →(8) q3 →(:) q4 →(3) q5 →(0) q6|TIME|
|40 (then space)|q0 →(4) q1 →(0) q1 →(space) q4*|INTEGER, retract 1|
# Task 8: The LEX specification

A LEX program has three sections separated by `%%`: **declarations** (C code, options, regular definitions), **translation rules** (pattern and action) and **auxiliary functions**.

- `yytext` is the matched lexeme and `yyleng` its length.
- `yylval` carries the attribute value to the parser.
- `yylineno` is the current line, maintained by `%option yylineno`.
- `install_id()` in `symtab.h` stores each identifier once in a hash table.
- **Conflicts:** the longest match wins; for equal lengths the earliest rule wins.
- `flex dronescript.l` converts the patterns to an NFA, then a DFA with tables, and writes them with the actions into `lex.yy.c`, which `gcc` compiles.

**Complete final program (`dronescript.l`)**. The rules marked as live-feed tokens were added in Task 12.

```c
%{
/* DroneScript scanner v2 (final: live-feed tokens, reports every error and continues) */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "common.h"
#include "symtab.h"

union { long ival; double dval; int minutes; char *sval; struct sym *symp; } yylval;
static long ntok = 0, nlexerr = 0, nrange = 0, nmission = 0;
static int quiet = 0;           /* -q : count only, used for timing */
static int expect = 0;          /* range hook: 1 = latitude, 2 = longitude, 3 = altitude */

static int emit(int t){
  ntok++;
  if(!quiet) printf("line %-5d %-11s %.*s\n", yylineno, tok_name(t), (int)yyleng, yytext);
  return t;
}
static void lex_error(const char *what){
  nlexerr++;
  if(!quiet) printf("line %-5d LEXICAL ERROR: %s: %s\n", yylineno, what, yytext);
}
/* Range hook. This is a context check, NOT part of the regular definitions:
   the same digits are legal elsewhere (battery >= 121 is a fine INTEGER). */
static void range_check(double v){
  const char *bad = NULL;
  if(expect==1){ if(v < -90 || v > 90) bad="latitude outside -90..90"; expect=2; }
  else if(expect==2){ if(v < -180 || v > 180) bad="longitude outside -180..180"; expect=0; }
  else if(expect==3){ if(v < 0 || v > 120) bad="altitude outside 0..120 m"; expect=0; }
  if(bad){ nrange++; if(!quiet) printf("line %-5d RANGE ERROR: %s: %s\n", yylineno, bad, yytext); }
}
%}

%option noyywrap yylineno noinput nounput

/* ---------- regular definitions ---------- */
DIGIT     [0-9]
LETTER    [A-Za-z_]
ID        {LETTER}({LETTER}|{DIGIT})*
INT       {DIGIT}+
DEC       -?{DIGIT}+"."{DIGIT}+
HOUR      ([01][0-9]|2[0-3])
MINUTE    [0-5][0-9]
TIME      {HOUR}":"{MINUTE}
STRING    \"[^"\n]*\"
RELOP     "<="|">="|"=="|"!="|"<"|">"
COMMENT   ("#"|"//")[^\n]*
HEX       [0-9A-F]
SERIAL    {HEX}{16}
ZONE      "NFZ-"[A-Z]{2}"-"{DIGIT}{4}
DATE      {DIGIT}{4}"-"(0[1-9]|1[0-2])"-"(0[1-9]|[12][0-9]|3[01])
STAMP     {DATE}"T"{HOUR}":"{MINUTE}":"{MINUTE}"Z"

%%
[ \t\r\n]+      { /* white space: yylineno counts the newlines */ }
{COMMENT}        { /* comment removed */ }

"MISSION"        { nmission++; expect=0; return emit(T_MISSION); }
"IF"             { return emit(T_IF); }
"AND"            { return emit(T_AND); }
"OR"             { return emit(T_OR); }
"THEN"           { return emit(T_THEN); }
"GOTO"           { expect=1; return emit(T_GOTO); }
"ALT"            { expect=3; return emit(T_ALT); }
"LOG"            { return emit(T_LOG); }
"LAND"           { return emit(T_LAND); }
"RETURN"         { return emit(T_RETURN); }

 /* live-feed tokens: placed before numbers and identifiers so they win ties */
{STAMP}          { return emit(T_TIMESTAMP); }
{ZONE}           { return emit(T_ZONE); }
{SERIAL}         { return emit(T_SERIAL); }
{DIGIT}{4}"-"{DIGIT}{2}"-"{DIGIT}{2}"T"[0-9:]*Z?  { lex_error("invalid timestamp"); return emit(T_ERROR); }
"NFZ-"[A-Za-z0-9-]*                              { lex_error("invalid zone code"); return emit(T_ERROR); }

{ID}             { yylval.symp = install_id(yytext, yylineno); return emit(T_IDENT); }
{TIME}           { yylval.minutes = atoi(yytext)*60 + atoi(yytext+3); return emit(T_TIME); }
{DIGIT}+":"{DIGIT}+   { lex_error("invalid time (00:00 to 23:59)"); return emit(T_ERROR); }
{DEC}            { yylval.dval = atof(yytext); range_check(yylval.dval); return emit(T_DECIMAL); }
-?{INT}          { yylval.ival = atol(yytext); range_check((double)yylval.ival); return emit(T_INTEGER); }
-?{DIGIT}+("."{DIGIT}*){2,}  |
-?{DIGIT}+"."                |
"."{DIGIT}+                  |
-?{DIGIT}+{LETTER}({LETTER}|{DIGIT})*   { lex_error("malformed number"); return emit(T_ERROR); }
{STRING}         { yylval.sval = yytext; return emit(T_STRING); }
\"[^"\n]*        { lex_error("unterminated string"); return emit(T_ERROR); }
{RELOP}          { yylval.sval = yytext; return emit(T_RELOP); }
";"              { expect=0; return emit(T_SEMI); }
.                { lex_error("illegal character"); return emit(T_ERROR); }
%%

/* ---------- auxiliary functions ---------- */
int main(int argc, char **argv){
  int i; const char *file = NULL; int show_sym = 0;
  struct timespec a, b;
  for(i=1;i<argc;i++){
    if(!strcmp(argv[i],"-q")) quiet=1;
    else if(!strcmp(argv[i],"-s")) show_sym=1;
    else file=argv[i];
  }
  if(file && !(yyin=fopen(file,"r"))){ perror(file); return 2; }
  clock_gettime(CLOCK_MONOTONIC,&a);
  while(yylex()!=T_EOF) ;
  clock_gettime(CLOCK_MONOTONIC,&b);
  if(show_sym) print_symtab();
  printf("SUMMARY missions=%ld lines=%d tokens=%ld lex_errors=%ld range_errors=%ld time_ms=%.3f\n",
    nmission, yylineno-1, ntok, nlexerr, nrange,
    (b.tv_sec-a.tv_sec)*1e3 + (b.tv_nsec-a.tv_nsec)/1e6);
  return (nlexerr||nrange) ? 1 : 0;
}
```
**Output for the sample mission**

```
line 2     MISSION     MISSION
line 2     IDENTIFIER  med_run
line 2     IF          IF
line 2     IDENTIFIER  battery
line 2     RELOP       >=
line 2     INTEGER     40
line 2     AND         AND
line 2     IDENTIFIER  wind
line 2     RELOP       <
line 2     INTEGER     25
line 2     AND         AND
line 2     IDENTIFIER  time
line 2     RELOP       <=
line 2     TIME        18:30
line 2     THEN        THEN
line 2     GOTO        GOTO
line 2     DECIMAL     13.0827
line 2     DECIMAL     80.2707
line 2     ALT         ALT
line 2     INTEGER     120
line 2     LOG         LOG
line 2     STRING      "Deliver medicine"
line 2     SEMI        ;

SYMBOL TABLE
index  name                 first_line uses
1      med_run              2          1
2      battery              2          1
4      time                 2          1
3      wind                 2          1
SUMMARY missions=1 lines=2 tokens=23 lex_errors=0 range_errors=0 time_ms=0.037
```
# Task 9: Implementation and testing

**Reproduce:** `bash Task09/run.sh` (needs flex, gcc, python3). It builds the scanner, runs `tests.py`, and generates files of 100 to 100,000 missions with `gen.py` (fixed random seed 2026). With `--errors`, one faulty line is inserted after every 100 missions.

**Valid, invalid and boundary cases**

```
case              expected  got       result
keywords          accept    accept    PASS
sample            accept    accept    PASS
comments          accept    accept    PASS
time 00:00        accept    accept    PASS
time 23:59        accept    accept    PASS
time 24:00        reject    reject    PASS
time 12:60        reject    reject    PASS
time 25:61        reject    reject    PASS
lat/lon 0.0       accept    accept    PASS
lat 90.0          accept    accept    PASS
lat -90.0         accept    accept    PASS
lon 180.0         accept    accept    PASS
lon -180.0        accept    accept    PASS
lat 90.1          reject    reject    PASS
lon -180.1        reject    reject    PASS
alt 0             accept    accept    PASS
alt 120           accept    accept    PASS
alt 121           reject    reject    PASS
121 outside ALT   accept    accept    PASS
open string       reject    reject    PASS
illegal $         reject    reject    PASS
13.08.27          reject    reject    PASS
12abc             reject    reject    PASS

23/23 passed
```
**Large files with injected errors** (errors found equal errors inserted)

```
100 missions: SUMMARY missions=100 lines=101 tokens=2303 lex_errors=1 range_errors=0 time_ms=0.127
1000 missions: SUMMARY missions=1000 lines=1010 tokens=23039 lex_errors=10 range_errors=0 time_ms=0.572
10000 missions: SUMMARY missions=10000 lines=10100 tokens=230399 lex_errors=100 range_errors=0 time_ms=5.430
100000 missions: SUMMARY missions=100000 lines=101000 tokens=2303999 lex_errors=1000 range_errors=0 time_ms=97.019
```
# Task 10: Scanner performance

Final scanner (default tables) on files with injected errors; times are the best of 7 runs on a single-core x86-64 Linux virtual machine, with token printing switched off.

|Missions|Lines|Tokens|Errors|Time (ms)|
|---|---|---|---|---|
|100|101|2303|1|0.127|
|1000|1010|23039|10|1.075|
|10000|10100|230399|100|10.933|
|100000|101000|2303999|1000|167.811|

![](Task10/outputs/performance.png){width=5in}

# Task 11: Recommendation

I recommend the **Flex-based scanner with continuous error reporting**, built with full tables (`flex -Cf`).

- **Suitability:** one rule per token, readable against the specification, line-numbered errors, all 23 test cases pass.
- **Performance:** with full tables, 100,000 feed-style missions (2.7 million tokens) scanned in 111 ms.
- **Limitations:** range checks after GOTO and ALT are only a context hook; no syntax checking yet; a 16-character all-digit or uppercase-hex word is read as a serial number; strings cannot contain quotes or span lines.
- **Scalability:** time grew roughly in proportion to file size from 100 to 100,000 missions, so larger volumes remain practical on the ATMC server, and files can be scanned in parallel.

# Task 12: Re-evaluate and adapt

## A. Impact analysis

The feeds add three token types (serial number, zone code, ISO-8601 timestamp), and scanning must continue after errors. The affected specifications are IDENTIFIER, INTEGER, TIME and the error rules.

- A serial starting with a digit, such as `3F9A1C07B2D4E86A`, is read by the original as a malformed number.
- A serial starting with a letter is silently accepted as an identifier, which is worse.
- An all-digit serial looks like an INTEGER.
- A zone code breaks into identifiers, illegal `-` characters and a number.
- A timestamp breaks into integers and fragments of a time.

Continuous reporting matters because one bad advisory must not hide the later ones, some of which may close airspace.

## B. Evaluation of the original design

The original (`dronescript_v1.l`) cannot read the new tokens and stops at the first error, so its error handling is not sufficient. On the feed sample:

```
line 1     LEXICAL ERROR: malformed number: 3F9A1C07B2D4E86A
Scanning stopped at first error.
```

Alternative designs were measured on the original token set (all produced the same token count):

|Missions|Original LEX (ms)|Final LEX, default tables|Final LEX, -Cf|Hand-written C|
|---|---|---|---|---|
|100|0.128|0.132|0.076|0.055|
|1000|1.085|1.094|0.518|0.432|
|10000|11.072|10.964|5.422|4.623|
|100000|167.795|168.044|103.183|88.074|

The hand-written scanner is fastest, but it does less work (no range checks, no attribute values, weaker validation), so the comparison favours it. Full tables give most of the speed gain while keeping the LEX specification.

## C. Adaptation

**Decision: MODIFY.** The LEX structure stays; new definitions and rules are added.

```
hex       -> [0-9A-F]
serial    -> hex{16}
zone      -> NFZ- [A-Z]{2} - digit{4}
date      -> digit{4} - (0[1-9]|1[0-2]) - (0[1-9]|[12][0-9]|3[01])
timestamp -> date T hour : minute : minute Z
```

- New rules are placed before numbers and identifiers. Longest match keeps a full timestamp or serial together; priority decides equal-length ties.
- Error rules consume a whole bad timestamp or zone code, so one mistake gives one message.
- The `exit` after an error was removed; errors are counted and scanning continues.
- Dates such as 30 February pass the pattern and must be rejected semantically.

## D. Evidence-based defence

The modified scanner on the same feed sample:

```
line 1     SERIAL      3F9A1C07B2D4E86A
line 1     ZONE        NFZ-TN-0421
line 1     TIMESTAMP   2026-11-20T14:30:00Z
line 2     SERIAL      ABCDEF0123456789
line 3     SERIAL      1234567890123456
SUMMARY missions=0 lines=3 tokens=5 lex_errors=0 range_errors=0 time_ms=0.023
```

|Feed missions|Default tables (ms)|Full tables -Cf (ms)|
|---|---|---|
|100|0.163|0.091|
|1000|1.374|0.622|
|10000|14.016|6.516|
|100000|187.902|110.9|

On original data the modified scanner took 168 ms against 168 ms for the original at 100,000 missions, so the new rules add no noticeable cost. Full tables roughly halve the time, at the price of a larger binary (76,712 against 35,888 bytes), which is unimportant on a server.

**Final decision:** retain LEX, modify the specification, continue after errors, and build with `-Cf`.
