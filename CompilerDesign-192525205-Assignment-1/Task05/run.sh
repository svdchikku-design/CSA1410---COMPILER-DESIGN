#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs
flex -o dronescript.yy.c dronescript.l
gcc -O2 -o scanner dronescript.yy.c
./scanner faulty.ds > outputs/faulty_lines.txt || true
rm -f scanner dronescript.yy.c
