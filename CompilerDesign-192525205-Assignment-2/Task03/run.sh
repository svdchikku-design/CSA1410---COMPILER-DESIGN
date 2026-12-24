#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
python3 q3.py > outputs/q3.txt
rm -f *.dot; rm -rf __pycache__
