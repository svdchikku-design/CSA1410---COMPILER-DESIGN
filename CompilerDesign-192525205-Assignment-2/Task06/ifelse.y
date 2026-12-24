%token IF ELSE OTHER COND
%%
s : IF COND s | IF COND s ELSE s | OTHER ;
%%
