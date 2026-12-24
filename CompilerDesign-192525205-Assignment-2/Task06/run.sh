#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
bash q6.sh > outputs/q6.txt 2>&1
cp ambiguous.y precedence.y layered.y outputs/
rm -rf build_* *.tab.c *.output *.y scan.l
