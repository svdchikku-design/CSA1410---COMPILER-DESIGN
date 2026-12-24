#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs
flex -o dronescript.yy.c dronescript.l
gcc -O2 -o scanner dronescript.yy.c
./scanner -s sample.ds > outputs/sample_tokens.txt
rm -f scanner dronescript.yy.c
