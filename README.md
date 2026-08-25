# DiverseSAT: Formulations and Solvers

**Exact Approaches for the Diverse Satisfiability Problem**

This repository provides the core implementations of the formulations and
solver interfaces described in the accompanying journal paper. It includes a
quadratic integer program, three linear encodings, two distinctness systems,
MaxSAT transformations, and two SAT-based baselines for Diverse
Satisfiability.

Benchmark instances, solver binaries, experimental results, analysis files,
and cluster-specific job files are not distributed in this repository.

---

## Problem Description

Diverse Satisfiability asks for `k` pairwise-distinct models of a Boolean
formula in conjunctive normal form. The objective is to maximize the sum of
the pairwise Hamming distances between the selected models.

For models `alpha_1, ..., alpha_k`, the objective is

```text
sum_{1 <= i < h <= k} Hamming(alpha_i, alpha_h).
```

### Input Format (`.cnf`)

The implementations read formulas in the standard DIMACS CNF format.

```text
c optional comment
p cnf <number_of_variables> <number_of_clauses>
<literal> <literal> ... 0
...
```

Positive integers denote positive literals, negative integers denote negated
literals, and every clause ends with `0`. See
[`examples/small_example.cnf`](examples/small_example.cnf) for a small input.

---

## Repository Structure

```text
DiverseSAT-Journal-Artifact/
├── README.md
├── LICENSE
├── requirements.txt
├── .gitignore
├── benchmarks/
│   └── README.md                  # Instructions for local benchmark data
├── examples/
│   └── small_example.cnf         # Small DIMACS example
├── scripts/
│   ├── run_baselines.sh          # Run both SAT-based baselines
│   ├── run_cplex.sh              # Run all four CPLEX formulations
│   └── run_maxsat.sh             # Generate OH, UNA, and BIN WCNFs
└── solvers/
    ├── cadical/
    │   ├── cadical_enumerate.py   # Sequential enumeration baseline
    │   └── run_solver.py          # Batch runner entry point
    ├── cadical_greedy/
    │   ├── cadical_greedy.py      # Greedy SAT-based baseline
    │   └── run_solver.py          # Batch runner entry point
    ├── cash/
    │   └── run_solver.py          # CASH batch runner
    ├── common/
    │   ├── config.py              # Shared runtime limits
    │   ├── dimacs.py              # DIMACS reader
    │   ├── se_constraints.py      # LEX and DIAG constraints
    │   └── solver_runner.py       # Shared batch execution logic
    ├── cplex/
    │   ├── cplex_diversesat.py    # QIP, OH, UNA, and BIN models
    │   └── run_solver.py          # CPLEX batch runner
    ├── maxhs/
    │   └── run_solver.py          # MaxHS batch runner
    ├── transform/
    │   ├── cnf_to_wcnf.py         # OH, UNA, and BIN WCNF encodings
    │   └── run_transformer.py     # Batch transformation utility
    └── wmaxcdcl/
        └── run_solver.py          # WMaxCDCL batch runner
```

---

## Methods Overview

### Optimization Formulations

| Formulation | Type | Main representation | Supported interface |
|---|---|---|---|
| **QIP** | Quadratic integer program | Direct quadratic diversity objective | CPLEX |
| **OH** | Linear | One-hot representation of the number of true assignments | CPLEX and MaxSAT |
| **UNA** | Linear | Unary threshold representation | CPLEX and MaxSAT |
| **BIN** | Linear | Binary representation with product variables | CPLEX and MaxSAT |

The legacy command-line name `QP` remains available as an alias for `QIP`.

### Distinctness Systems

| Implementation name | Paper name | Description |
|---|---|---|
| `SEv1` | **LEX** | Strict lexicographic ordering of the selected models |
| `SEv3` | **DIAG** | Direct pairwise distinctness with diagonal ordering |

Both systems ensure that the selected models are pairwise distinct. LEX gives
a complete ordering of the models, whereas the diagonal ordering in DIAG is a
partial symmetry-breaking device.

### SAT-Based Baselines

- **CaDiCaL enumeration** returns the first `k` distinct models produced by
  sequential SAT enumeration.
- **CaDiCaL-Greedy** constructs a diverse model set greedily. It is a
  heuristic baseline and does not prove optimality.

---

## Installation

### Core Dependency

Python 3.10 or later is recommended.

```bash
python -m pip install -r requirements.txt
```

This installs **PySAT**, which is used to read CNF formulas, run the SAT-based
baselines, and construct the MaxSAT encodings.

### Optional CPLEX Dependency

The QIP, OH, UNA, and BIN mathematical-programming implementations require the
IBM CPLEX Python API and a valid CPLEX installation.

```bash
python -m pip install cplex
```

### External MaxSAT Solvers

The transformation code generates WCNF files. Solving them requires an
external MaxSAT solver such as CASH, MaxHS, or WMaxCDCL. These executables are
not included. Public solver releases are listed by the
[MaxSAT Evaluations](https://maxsat-evaluations.github.io/).

---

## Usage

In the commands below, replace `input.cnf` with a DIMACS CNF instance and
replace `K` with the required number of models.

### Small Example

After installing PySAT, run both SAT-based baselines on the included example.

```bash
bash scripts/run_baselines.sh examples/small_example.cnf 3
```

### CPLEX Formulations

Run QIP with LEX.

```bash
python solvers/cplex/cplex_diversesat.py input.cnf K QIP SEv1
```

Run a linear formulation with DIAG.

```bash
python solvers/cplex/cplex_diversesat.py input.cnf K OH SEv3
python solvers/cplex/cplex_diversesat.py input.cnf K UNA SEv3
python solvers/cplex/cplex_diversesat.py input.cnf K BIN SEv3
```

The default cutoff is 7,200 seconds. It can be changed with `--cutoff`.

```bash
python solvers/cplex/cplex_diversesat.py input.cnf K OH SEv1 --cutoff 3600
```

### MaxSAT Encodings

Generate a WCNF file with OH and LEX.

```bash
python solvers/transform/cnf_to_wcnf.py input.cnf output.wcnf K OH SEv1
```

Generate UNA or BIN with DIAG.

```bash
python solvers/transform/cnf_to_wcnf.py input.cnf output.wcnf K UNA SEv3
python solvers/transform/cnf_to_wcnf.py input.cnf output.wcnf K BIN SEv3
```

The generated file can then be passed to a compatible MaxSAT solver.

```bash
/path/to/maxhs output.wcnf
```

The shared batch runner can process a directory of generated WCNF files. For
example, run MaxHS with

```bash
python solvers/maxhs/run_solver.py \
  --solver MaxHS \
  --solver-bin /path/to/maxhs \
  --input-dir /path/to/wcnf-files \
  --out-dir /path/to/output \
  --suffix .wcnf \
  --timeout 7200 \
  --workers 1
```

The CASH and WMaxCDCL entry points use the same options. Replace the entry
point, solver name, and executable path accordingly.

Generate all three MaxSAT encodings for one instance with the helper script.

```bash
bash scripts/run_maxsat.sh input.cnf output/ K SEv1
```

### SAT-Based Baselines

Run sequential CaDiCaL enumeration.

```bash
python solvers/cadical/cadical_enumerate.py input.cnf K
```

Run the greedy baseline.

```bash
python solvers/cadical_greedy/cadical_greedy.py input.cnf K
```

Both commands use PySAT's `Cadical195` interface by default. Use
`--solver-name` to select another compatible PySAT solver.

When CPLEX is installed, all four mathematical-programming formulations can
be run sequentially with

```bash
bash scripts/run_cplex.sh input.cnf K SEv1
```

### Batch Transformation

For a text file containing one CNF filename per line, multiple instances can
be transformed with

```bash
python solvers/transform/run_transformer.py \
  --bench-dir /path/to/cnf-files \
  --instance-list instances.txt \
  --out-dir /path/to/wcnf-files \
  --k K \
  --encoding OH \
  --se-mode SEv1 \
  --workers 1
```

---

## Output Format

The CPLEX and SAT baseline programs print a status line beginning with `@@@`
and a summary line beginning with `>>> Benchmark`.

```text
@@@ <status>
>>> Benchmark <name> k <K> ... OPT <value> TimeCost <seconds> ...
```

- `status` reports whether the run completed, proved optimality, timed out, or
  terminated with a solver error.
- `OPT` is the diversity value reported for the selected models.
- `TimeCost` is the total elapsed time.
- `TimeSolve`, `TimeRead`, and `TimeTrans` separate the main runtime components
  when available.

The WCNF transformer reports the benchmark name, encoding, distinctness
system, objective constant, number of added distinctness clauses, and
transformation times.

---

## Data Availability

The benchmark CNF files retain the terms of their original sources and are not
redistributed here. Generated WCNF files, solver binaries, raw logs, processed
results, and analysis outputs are also excluded from this code repository. See
[`benchmarks/README.md`](benchmarks/README.md) for local-use instructions.

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file
for details.
