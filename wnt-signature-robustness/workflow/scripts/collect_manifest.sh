#!/usr/bin/env bash
# Concatenate per-file manifests into one table. Usage: collect_manifest.sh OUT IN1 [IN2 ...]
set -euo pipefail
out=$1; shift
head -n 1 "$1" > "$out"
for f in "$@"; do tail -n +2 "$f" >> "$out"; done
