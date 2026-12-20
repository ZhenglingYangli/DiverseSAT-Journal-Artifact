#!/usr/bin/env python3
"""Diversity-aware greedy SAT baseline using PySAT RC2.

Choose one SAT model with CaDiCaL, then
iteratively choose a distinct model maximizing distance to the models selected so far.
It is heuristic and does not prove optimality.
"""

from __future__ import annotations

import argparse
import os
import time

from pysat.formula import WCNF
from pysat.examples.rc2 import RC2

from common.dimacs import load_cnf, report_selection
from common.external_sat import ExternalSAT


def normalize_model(model: list[int], n: int) -> list[int]:
    """Return a complete {-1, 1} assignment for variables 1..n."""
    assigned = {abs(lit): 1 if lit > 0 else -1 for lit in model if abs(lit) <= n}
    return [assigned.get(var, -1) for var in range(1, n + 1)]


def blocking_clause(model: list[int]) -> list[int]:
    """Forbid selecting this full assignment again."""
    return [-(var + 1) if value > 0 else var + 1 for var, value in enumerate(model)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_path")
    parser.add_argument("k", type=int)
    parser.add_argument("--cutoff", type=int, default=7200, help="seconds checked between selections")
    args = parser.parse_args()
    if args.k < 2:
        parser.error("k must be at least 2")
    if args.cutoff <= 0:
        parser.error("cutoff must be positive")
    if not os.environ.get("CADICAL_EXECUTABLE"):
        parser.error("Set CADICAL_EXECUTABLE to the CaDiCaL 3.1.0 binary")

    start = time.time()
    base_cnf = load_cnf(args.input_path)
    models: list[list[int]] = []

    solver = ExternalSAT(base_cnf.clauses, base_cnf.nv)
    if solver.solve():
        models.append(normalize_model(solver.get_model(), base_cnf.nv))

    one_counts = [0] * (base_cnf.nv + 1)
    zero_counts = [0] * (base_cnf.nv + 1)
    for var, val in enumerate(models[0] if models else [], 1):
        if val > 0:
            one_counts[var] += 1
        else:
            zero_counts[var] += 1

    while models and len(models) < args.k and time.time() - start < args.cutoff:
        wcnf = WCNF()
        for clause in base_cnf.clauses:
            wcnf.append(clause)
        for selected in models:
            wcnf.append(blocking_clause(selected))
        for var in range(1, base_cnf.nv + 1):
            if one_counts[var]:
                wcnf.append([-var], one_counts[var])
            if zero_counts[var]:
                wcnf.append([var], zero_counts[var])
        with RC2(wcnf, solver="g3") as rc2:
            model = rc2.compute()
        if model is None:
            break
        trimmed = normalize_model(model, base_cnf.nv)
        models.append(trimmed)
        for var, val in enumerate(trimmed, 1):
            if val > 0:
                one_counts[var] += 1
            else:
                zero_counts[var] += 1

    report_selection(base_cnf, models, args.k)


if __name__ == "__main__":
    main()
