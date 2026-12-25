#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=../src python3 task3.py > outputs/task3.txt
rm -f *.dot
