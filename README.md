# DiverseSAT

Companion code for *When Models Agree to Disagree: Seeking Maximal Diversity in Satisfiability*.

Given a DIMACS CNF formula and an integer `k >= 2`, the goal is to select
`k` distinct satisfying assignments that maximize the sum of the Hamming
distances over all unordered pairs. All variables in the DIMACS header
contribute to the distance, including variables absent from the clauses.

## Reproduce the running example

Use Python 3.10 or later and run the commands from the repository root.
The last command checks the example with the RC2 solver bundled with PySAT.
It does not require a separate MaxSAT executable.

```console
python -m pip install -r requirements.txt
python codes/cnf_to_wcnf.py examples/running_example.cnf example.wcnf 2 UNA LEX
python -m pysat.examples.rc2 example.wcnf
```

The compiler prints an offset of **3**. RC2 reports `s OPTIMUM FOUND` and
`o 0`. The maximum diversity is therefore **3 − 0 = 3**. The models
`010` and `101` satisfy the formula and differ in all three positions.
The compiler requires a fresh output path on each invocation.
RC2 serves only as a quick check here. The four MaxSAT solvers used in
the main comparison are listed below.

## Formulations and solvers

Choose one count encoding and one ordering. The command line accepts
`LEX` and `DIAG` as well as their earlier names `SEv1` and `SEv3`.

| Encoding | Representation of the number of ones in a column | CPLEX | MaxSAT |
| --- | --- | --- | --- |
| OH | One hot | Yes | Yes |
| UNA | Unary | Yes | Yes |
| BIN | Binary | Yes | Yes |
| QIP | Integer count with a quadratic objective | Yes | No |

### Integer programming

Install the IBM CPLEX Python API separately. The experiments used CPLEX
22.1.1.0 with one thread, zero integrality tolerance and zero relative and
absolute MIP gaps. The default solver time limit is 7,200 CPU seconds.

```console
python codes/cplex_diversesat.py examples/running_example.cnf 2 UNA DIAG
python codes/cplex_diversesat.py examples/running_example.cnf 2 QIP LEX
```

The script checks the returned assignments and recomputes their diversity.
This check establishes feasibility. A claim of optimality also depends on
the solver's bound. The paper evaluates QIP separately because some QIP
reports conflicted with known feasible solutions.

### Weighted partial MaxSAT

OH and UNA use PySAT cardinality constraints. OH and BIN use the
pseudo-Boolean encoder in `pindakaas`. The versions in
[requirements.txt](requirements.txt) support all three encodings.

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

Compute **optimal diversity = offset − optimum cost** using the offset in
`c diversity-offset`. Each `c row` lists the WCNF variable IDs for one
model in original CNF variable order. Read those IDs from the solver's
assignment to recover each row. For an interrupted run, validate the
recovered rows and compute their distances directly. A feasible set alone
does not certify optimality.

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

A complete selection prints `k` witness rows and a diversity value.
Neither baseline proves optimality. Apply an external time limit to the
whole process to bound the total runtime. Greedy checks its own
`--cutoff` only between selections.

## Experimental protocol

[benchmarks/instances.txt](benchmarks/instances.txt) lists the 289 input
filenames. The sources are the hardware verification benchmarks of Nadel
(2011), [SATLIB](https://www.cs.ubc.ca/~hoos/SATLIB/benchm.html) and the
[2024 Model Counting Competition](https://mccompetition.org/past_iterations).
With `k` in `{2, 3, 4, 5, 10}`, these give 1,445 problems.

For each problem, three encodings and two orderings give six linear
CPLEX configurations. Applying the same combinations to four MaxSAT solvers
gives 24 MaxSAT configurations. The main comparison therefore comprises
43,350 runs. The two CPLEX QIP configurations and the two sequential
baselines are evaluated separately.

The experiment scripts requested an exclusive node in the MatriCS
`normal` partition, 10 CPU cores and 120 GB of memory per job. Up to
10 independent runs shared the allocation. The time limit was 7,200
seconds per run. The commands above run individual instances without Slurm.

The archived MaxHS log for `mc2024_track1_187` (OH, LEX, `k = 4`) dated
July 15, 2026 reports `c MaxHS 5.0.0`. The runner passed only the WCNF path
to MaxHS. It set no thread count on the command line and enforced the
7,200-second limit externally.

For the three [2026 MaxSAT Evaluation](https://maxsat-evaluations.github.io/2026/exact-weighted-ranking.html)
solvers, the experiments reused 7,800 WCNF inputs and regenerated 870
with PySAT 1.9.dev24. Regenerating every input with the current dependencies
may change auxiliary variables and clause ordering.

This repository includes the formulations, baselines, example and benchmark
filenames. The benchmark formulas, external solvers, cluster jobs and raw
logs are not bundled.

## Checks

```console
python -m unittest discover -s tests -v
```

The tests compare MaxSAT optima and decoded assignments with exhaustive
enumeration on the example for both orderings, including the infeasible
case `k = 6`. They also check trailing free variables, both WCNF formats,
invalid selections and protection against overwriting files. With only
`python-sat==1.9.dev24` installed, the UNA example works and the OH and BIN
checks are skipped. Install the full requirements to run all checks.
