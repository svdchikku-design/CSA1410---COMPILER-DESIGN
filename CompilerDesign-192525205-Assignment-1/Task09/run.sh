#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs
flex -Cf -o dronescript.yy.c dronescript.l
gcc -O2 -o scanner dronescript.yy.c
python3 tests.py > outputs/test_results.txt
for n in 100 1000 10000 100000; do python3 gen.py $n m.ds --errors; echo "$n missions: $(./scanner -q m.ds || true)"; done > outputs/size_tests.txt
rm -f scanner dronescript.yy.c case.ds m.ds
