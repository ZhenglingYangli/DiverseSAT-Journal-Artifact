#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 4 ]]; then
  echo "Usage: $0 INPUT_CNF OUTPUT_DIR K {SEv1|SEv3}" >&2
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
INPUT_CNF="$1"
OUTPUT_DIR="$2"
K="$3"
SE_MODE="$4"
INSTANCE_NAME="$(basename "$INPUT_CNF" .cnf)"

mkdir -p "$OUTPUT_DIR"

for encoding in OH UNA BIN; do
  output_path="$OUTPUT_DIR/${INSTANCE_NAME}-k${K}-${encoding}-${SE_MODE}.wcnf"
  "$PYTHON_BIN" "$REPO_ROOT/solvers/transform/cnf_to_wcnf.py" \
    "$INPUT_CNF" "$output_path" "$K" "$encoding" "$SE_MODE"
done
