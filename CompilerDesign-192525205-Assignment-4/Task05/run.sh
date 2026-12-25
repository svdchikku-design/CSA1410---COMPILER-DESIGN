#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=../src python3 task5.py > outputs/task5.txt
rm -f *.dot
