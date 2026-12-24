%{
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
