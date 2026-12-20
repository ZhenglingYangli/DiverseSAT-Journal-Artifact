# DiverseSAT

Core implementations for *Exact Approaches for the Diverse Satisfiability Problem*.
Given a DIMACS CNF formula and `k >= 2`, select `k` distinct satisfying assignments
that maximize the sum of their pairwise Hamming distances.

## Quick start

Use Python 3.10+ and run from the repository root.

```console
python -m pip install -r requirements.txt
python codes/cnf_to_wcnf.py examples/running_example.cnf figure1.wcnf 2 OH LEX
```

Figure 1 has optimum **3**, attained by `010` and `101`. The command writes a
fresh WCNF file. For an optimal MaxSAT solution, subtract the reported cost
from the printed offset. The `c row` comments map assignments to CNF variables.

## Exact formulations

Choose `OH`, `UNA` or `BIN` and either `LEX` or `DIAG`. CPLEX also supports `QIP`.

```console
python codes/cplex_diversesat.py examples/running_example.cnf 2 UNA DIAG
```

Install the CPLEX Python API separately. The paper used CPLEX 22.1.1 and
reports discrepancies for QIP in Appendix B. Run MaxHS or the official
2026 launchers from their solver directories with the absolute WCNF path.
Use `--legacy` when generating input for solvers requiring a `p wcnf` header.

| Solver | Entry point |
|---|---|
| MaxHS | `maxhs` |
| UWrMaxSAT | `run_EXACT-W` |
| WMaxCDCL S6 | `run_EXACT-W_wmaxcdclS6` |
| EvalMaxRes | `run_EXACT-W_eval` |

## Baselines

Set `CADICAL_LIBRARY` and `CADICAL_EXECUTABLE` to the absolute paths of the
[CaDiCaL 3.1.0](https://github.com/arminbiere/cadical/releases/tag/rel-3.1.0)
shared library and executable. Enumeration reuses one solver. Greedy uses
CaDiCaL for the first model and RC2 for subsequent choices.

```console
python codes/cadical_enumerate.py examples/running_example.cnf 2
python codes/cadical_greedy.py examples/running_example.cnf 2
```

The baselines report diversity for complete selections without certifying optimality.
For the three 2026 MaxSAT solvers, the paper reused 7,800 WCNFs and regenerated
870 with PySAT 1.9.dev24. Solver binaries, benchmarks and cluster jobs are excluded.
