#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs
python3 test_regex.py > outputs/regex_check.txt
