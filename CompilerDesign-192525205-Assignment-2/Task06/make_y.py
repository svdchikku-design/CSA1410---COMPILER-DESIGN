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
