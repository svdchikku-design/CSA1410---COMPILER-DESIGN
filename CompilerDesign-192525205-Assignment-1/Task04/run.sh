#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs
flex -v -o lex.yy.c dronescript.l 2> outputs/flex_statistics.txt
wc -l dronescript.l lex.yy.c > outputs/size_comparison.txt
rm lex.yy.c
