#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 3 ]]; then
  echo "Usage: $0 INPUT_CNF K {SEv1|SEv3}" >&2
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

for encoding in QIP OH UNA BIN; do
  "$PYTHON_BIN" "$REPO_ROOT/solvers/cplex/cplex_diversesat.py" \
    "$1" "$2" "$encoding" "$3"
done
