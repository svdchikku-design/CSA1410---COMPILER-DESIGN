#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs
dot -Tpng -Gdpi=150 language_system.dot -o outputs/language_system.png
