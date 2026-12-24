%{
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
%nonassoc THEN
%nonassoc ELSE
%left OR
%left AND
%right NOT
%nonassoc CMP
%left '+' '-'
%left '*' '/'
%right UMINUS
%right POW
%%

prog  : /* empty */ | prog stmt      { printf("%s\n", $2); } ;
stmts : /* empty */                  { $$ = strdup(""); }
      | stmts stmt                   { $$ = node("seq",$1,$2); } ;
stmt  : INT ID ';'                   { declare($2); $$ = node("decl",$2,0); }
      | ID '=' expr ';'              { use($1); $$ = node("=",$1,$3); }
      | IF '(' expr ')' stmt %prec THEN   { $$ = node("if",$3,$5); }
      | IF '(' expr ')' stmt ELSE stmt { $$ = node("ifelse",$3,node("then-else",$5,$7)); }
      | WHILE '(' expr ')' { if(getenv("TRACE")) puts("mid-rule action: condition reduced, body not yet read"); } stmt
                                     { $$ = node("while",$3,$6); }
      | '{' stmts '}'                { $$ = $2; }
      | error ';'                    { yyerrok; $$ = strdup("(error)"); }
      ;
expr : expr '+' expr { $$ = node("+",$1,$3); }
     | expr '-' expr { $$ = node("-",$1,$3); }
     | expr '*' expr { $$ = node("*",$1,$3); }
     | expr '/' expr { $$ = node("/",$1,$3); }
     | expr POW expr { $$ = node("**",$1,$3); }
     | expr CMP expr { $$ = node($2,$1,$3); }
     | expr AND expr { $$ = node("and",$1,$3); }
     | expr OR expr { $$ = node("or",$1,$3); }
     | '-' expr %prec UMINUS { $$ = node("neg",$2,0); }
     | NOT expr %prec NOT { $$ = node("not",$2,0); }
     | '(' expr ')' { $$ = $2; }
     | ID { use($1); $$ = $1; }
     | NUM { $$ = $1; } ;

%%
void yyerror(const char *m){ nerr++; printf("line %d: %s\n", yylineno, m); }
int main(int c, char **v){ if(c>1) yyin = fopen(v[1],"r"); yyparse(); printf("errors reported: %d\n", nerr); return nerr!=0; }
