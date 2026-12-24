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
