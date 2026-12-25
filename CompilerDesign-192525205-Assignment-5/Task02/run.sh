#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=../src python3 task2.py > outputs/task2.txt
rm -f *.dot
