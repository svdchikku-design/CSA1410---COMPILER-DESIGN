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
