#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 INPUT_CNF K" >&2
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

"$PYTHON_BIN" "$REPO_ROOT/solvers/cadical/cadical_enumerate.py" "$1" "$2"
"$PYTHON_BIN" "$REPO_ROOT/solvers/cadical_greedy/cadical_greedy.py" "$1" "$2"
