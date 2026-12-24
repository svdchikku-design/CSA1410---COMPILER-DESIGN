#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p outputs
python3 q2.py > outputs/q2.txt
rm -f *.dot; rm -rf __pycache__
