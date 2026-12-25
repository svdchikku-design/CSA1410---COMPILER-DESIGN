#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=../src python3 task9.py > outputs/task9.txt
rm -f *.dot
