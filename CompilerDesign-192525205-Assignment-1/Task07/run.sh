#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs
dot -Tpng -Gdpi=150 relop.dot -o outputs/relop.png
dot -Tpng -Gdpi=150 identifier.dot -o outputs/identifier.png
dot -Tpng -Gdpi=150 number.dot -o outputs/number.png
dot -Tpng -Gdpi=150 time.dot -o outputs/time.png
