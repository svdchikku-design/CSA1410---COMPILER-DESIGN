#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs
dot -Tpng -Gdpi=150 grouping.dot -o outputs/grouping.png
