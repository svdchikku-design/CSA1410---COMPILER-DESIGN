#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=../src python3 task8.py > outputs/task8.txt
rm -f *.dot
