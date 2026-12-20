#!/usr/bin/env python3
"""CaDiCaL sequential enumeration baseline."""

from __future__ import annotations

import argparse
from itertools import product
import os
import signal

from common.dimacs import load_cnf, report_selection
from common.external_sat import IncrementalSAT


def expand_full_models(model: list[int], n: int):
    """Yield full assignments for header variables, including unconstrained ones."""
    assigned = {abs(lit): lit > 0 for lit in model if abs(lit) <= n}
    missing = [var for var in range(1, n + 1) if var not in assigned]
    for values in product([False, True], repeat=len(missing)):
        full = []
        free_values = dict(zip(missing, values))
        for var in range(1, n + 1):
            value = assigned.get(var, free_values.get(var, False))
            full.append(var if value else -var)
        yield full


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_path")
    parser.add_argument("k", type=int)
    args = parser.parse_args()
    if args.k < 2:
        parser.error("k must be at least 2")
    if not os.environ.get("CADICAL_LIBRARY"):
        parser.error("Set CADICAL_LIBRARY to the CaDiCaL 3.1.0 shared library")

    # Allow Ctrl-C to stop a native solver call.
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    cnf = load_cnf(args.input_path)
    models: list[list[int]] = []
    seen: set[tuple[int, ...]] = set()
    with IncrementalSAT(cnf.clauses) as solver:
        for model in solver.enum_models():
            for full in expand_full_models(model, cnf.nv):
                key = tuple(full)
                if key in seen:
                    continue
                seen.add(key)
                models.append(full)
                if len(models) == args.k:
                    break
            if len(models) == args.k:
                break
        print(f"c enumeration cadical-3.1.0 incremental expand calls {solver.calls}")

    report_selection(cnf, models, args.k)


if __name__ == "__main__":
    main()
