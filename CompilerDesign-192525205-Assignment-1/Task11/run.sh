#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs
python3 summary.py > outputs/scaling_summary.txt
