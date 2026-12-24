#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
export PYTHONDONTWRITEBYTECODE=1
python3 q1.py > outputs/q1.txt
rm -f *.dot
