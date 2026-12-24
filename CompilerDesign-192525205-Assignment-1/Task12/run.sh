#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs
flex -o dronescript.yy.c dronescript.l
gcc -O2 -o scanner dronescript.yy.c
flex -o dronescript_v1.yy.c dronescript_v1.l
gcc -O2 -o scanner_v1 dronescript_v1.yy.c
gcc -O2 -o handscan handscan.c 2>/dev/null
flex -Cf -o f.c dronescript.l; gcc -O2 -o scanner_full f.c
flex -Cem -o c.c dronescript.l; gcc -O2 -o scanner_small c.c
./scanner_v1 feed.ds > outputs/v1_on_feed.txt || true
./scanner feed.ds > outputs/v2_on_feed.txt
python3 bench.py outputs/original_data.csv plain scanner_v1 scanner handscan scanner_full scanner_small
python3 bench.py outputs/feed_data.csv feed scanner scanner_full
python3 bench.py outputs/feed_errors.csv errors scanner
stat -c '%n %s bytes' scanner scanner_full scanner_small > outputs/binary_sizes.txt
rm -f scanner scanner_v1 handscan scanner_full scanner_small *.yy.c f.c c.c m.ds
