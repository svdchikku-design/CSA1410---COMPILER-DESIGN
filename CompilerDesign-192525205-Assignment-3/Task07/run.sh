#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
export PYTHONDONTWRITEBYTECODE=1
python3 q7.py > outputs/q7.txt
rm -f *.dot
