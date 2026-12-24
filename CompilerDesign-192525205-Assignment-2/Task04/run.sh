#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
python3 q4.py > outputs/q4.txt
rm -f *.dot; rm -rf __pycache__
