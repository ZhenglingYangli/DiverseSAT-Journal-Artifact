#!/usr/bin/env python3
"""Read DIMACS formulas, including trailing free variables."""

from __future__ import annotations

from pathlib import Path

from pysat.formula import CNF


def declared_var_count(path: str | Path) -> int | None:
    """Return the variable count declared by the DIMACS ``p cnf`` header."""
    for line in Path(path).read_text(errors="replace").splitlines():
        parts = line.strip().split()
        if len(parts) >= 4 and parts[0] == "p" and parts[1] == "cnf":
            return int(parts[2])
    return None


def load_cnf(path: str | Path) -> CNF:
    """Load a CNF while preserving header-declared unconstrained variables."""
    cnf = CNF(from_file=str(path))
    declared = declared_var_count(path)
    if declared is not None and declared > cnf.nv:
        cnf.nv = declared
    return cnf


def report_selection(cnf: CNF, models: list[list[int]], k: int) -> None:
    """Validate model rows, then score a complete selection by column counts."""
    rows = [tuple(int(lit > 0) for lit in model) for model in models]
    if len(set(rows)) != len(rows):
        raise ValueError("Duplicate model")
    for row in rows:
        if len(row) != cnf.nv or not all(
            any(row[abs(lit) - 1] == (lit > 0) for lit in clause)
            for clause in cnf.clauses
        ):
            raise ValueError("Invalid model")
    for row in rows:
        print("c witness", "".join(map(str, row)))
    if len(rows) == k:
        score = sum(count * (k - count) for count in map(sum, zip(*rows)))
        print(f"completed: {k} models, diversity {score}")
    else:
        print(f"incomplete: {len(rows)} of {k} models")
