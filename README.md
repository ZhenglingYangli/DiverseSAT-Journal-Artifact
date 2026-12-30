# DiverseSAT

Code and results for *When Models Agree to Disagree: Seeking Maximal Diversity in Satisfiability*.

## Repository layout

| Directory | Contents |
| --- | --- |
| [benchmarks/](benchmarks/instances.txt) | Input filenames |
| [codes/](codes/) | CNF conversion, CPLEX models and sequential baselines |
| [examples/](examples/) | Example CNF |
| [results/](results/README.md) | Data, table generation and individual plotting scripts |
| [tests/](tests/) | Code checks |

## Reproduce the results

Use Python 3.10+ and run all commands from the repository root unless noted.

```console
python results/reproduce.py
```

This step uses only the standard library. See [results](results/README.md)
for the output files and commands to draw Figures 9–12.

## Run the example

```console
python -m pip install -r requirements.txt
python codes/cnf_to_wcnf.py examples/running_example.cnf example.wcnf 2 UNA LEX
python -m pysat.examples.rc2 example.wcnf
```

The compiler prints an offset of **3**. RC2 reports `s OPTIMUM FOUND` and
`o 0`, so the optimum is **3 − 0 = 3**. Models `010` and `101` differ in
all three positions. Use a fresh output path each time.

## Solve a CNF

Replace the example path with a DIMACS CNF and `2` with the required number
of solutions. Select `OH`, `UNA` or `BIN` and either `LEX` or `DIAG`.
CPLEX also supports `QIP`.

### CPLEX

Install the IBM CPLEX Python API separately.

```console
python codes/cplex_diversesat.py examples/running_example.cnf 2 UNA DIAG
python codes/cplex_diversesat.py examples/running_example.cnf 2 QIP LEX
```

### MaxSAT

```console
python codes/cnf_to_wcnf.py examples/running_example.cnf modern.wcnf 2 BIN DIAG
python codes/cnf_to_wcnf.py examples/running_example.cnf legacy.wcnf 2 OH LEX --legacy
```

The default format uses `h` for hard clauses. Use `--legacy` for solvers
that require a `p wcnf` header. Run each launcher from its own directory
with the absolute path to a compatible WCNF file. Use paths without spaces
for the original competition launchers.

| Solver | Example command from its binary directory |
| --- | --- |
| MaxHS 5.0.0 | `./maxhs /absolute/path/to/legacy.wcnf` |
| UWrMaxSAT2026 | `./run_EXACT-W /absolute/path/to/modern.wcnf` |
| WMaxCDCL2026S6 | `./run_EXACT-W_wmaxcdclS6 /absolute/path/to/modern.wcnf` |
| EvalMaxRes | `./run_EXACT-W_eval /absolute/path/to/modern.wcnf` |

For a proven optimum, subtract the cost from `c diversity-offset`.
Each `c row` lists the WCNF variable IDs for one assignment in CNF order.

## Sequential baselines

Both baselines use [CaDiCaL 3.1.0](https://github.com/arminbiere/cadical/releases/tag/rel-3.1.0).
Enumeration needs a shared library exposing the CaDiCaL C API. Greedy needs
the standalone executable for its first model and uses PySAT RC2 thereafter.
On Linux, set the paths for the baselines you intend to run.

```sh
export CADICAL_LIBRARY=/absolute/path/to/libcadical.so
export CADICAL_EXECUTABLE=/absolute/path/to/cadical
python codes/cadical_enumerate.py examples/running_example.cnf 2
python codes/cadical_greedy.py examples/running_example.cnf 2
```

## Benchmark files

[benchmarks/instances.txt](benchmarks/instances.txt) lists the 289 input
filenames. The sources are the hardware verification benchmarks of Nadel
(2011), [SATLIB](https://www.cs.ubc.ca/~hoos/SATLIB/benchm.html) and the
[2024 Model Counting Competition](https://mccompetition.org/past_iterations).
For the 20 `sw100` formulas use [SATLIB lp0](https://www.cs.ubc.ca/~hoos/SATLIB/Benchmarks/SAT/SW-GCP/sw100-8-lp0-c5.tar.gz).
Obtain the CNFs and solver binaries separately.

## Tests

```console
python -m unittest discover -s tests -v
```
