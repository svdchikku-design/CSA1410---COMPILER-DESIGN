#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
python3 q1.py > outputs/q1.txt
rm -f *.dot; rm -rf __pycache__
