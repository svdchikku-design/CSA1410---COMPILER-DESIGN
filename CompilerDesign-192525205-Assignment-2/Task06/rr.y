%token ID
%%
s : a | b ;
a : ID { puts("reduced a -> ID"); } ;
b : ID { puts("reduced b -> ID"); } ;
%%
