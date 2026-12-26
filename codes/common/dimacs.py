#!/usr/bin/env python3
"""Read DIMACS formulas, including trailing free variables."""

from __future__ import annotations

from pathlib import Path

from pysat.formula import CNF


def declared_var_count(path: str | Path) -> int | None:
    """Return the variable count declared by the DIMACS ``p cnf`` header."""
    # Several benchmarks contain millions of clauses. Stop at the header
    # instead of materializing another copy of the entire formula.
    with Path(path).open(encoding="ascii", errors="replace") as stream:
        for line in stream:
            parts = line.split()
            if not parts or parts[0] == "c":
                continue
            if len(parts) >= 4 and parts[:2] == ["p", "cnf"]:
                return int(parts[2])
            break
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
