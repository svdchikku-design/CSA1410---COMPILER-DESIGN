#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
python3 q7.py > outputs/q7.txt
rm -f *.dot; rm -rf __pycache__
