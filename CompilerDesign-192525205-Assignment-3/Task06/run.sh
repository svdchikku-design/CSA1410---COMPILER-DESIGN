#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
export PYTHONDONTWRITEBYTECODE=1
python3 q6.py > outputs/q6.txt
rm -f *.dot
