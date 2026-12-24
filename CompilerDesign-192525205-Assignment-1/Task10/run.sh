#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs
flex -o dronescript.yy.c dronescript.l
gcc -O2 -o scanner dronescript.yy.c
python3 bench.py outputs/performance.csv errors scanner
python3 plot.py
rm -f scanner dronescript.yy.c m.ds
