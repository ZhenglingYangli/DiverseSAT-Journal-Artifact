# DiverseSAT Journal Artifact

This repository contains the core implementations accompanying the journal
version of DiverseSAT. It includes the distinctness formulations and solver
interfaces used to find diverse satisfying assignments.

Benchmark instances, solver binaries, experimental results, analysis files,
and cluster-specific job files are not distributed in this repository.

## Formulations

The historical implementation names correspond to the paper terminology as
follows.

| Implementation name | Paper name | Distinctness realization |
|---|---|---|
| `SEv1` | LEX | strict lexicographic ordering |
| `SEv3` | DIAG | direct pairwise distinctness with diagonal ordering |

The optimization formulations are `QIP`, `OH`, `UNA`, and `BIN`. The legacy
command-line name `QP` remains available as an alias for `QIP`. The MaxSAT
transformation supports `OH`, `UNA`, and `BIN`.

## Repository structure

```text
solvers/
  cadical/          CaDiCaL enumeration
  cadical_greedy/   greedy CaDiCaL baseline
  cash/             CASH runner
  common/           shared DIMACS, formulation, and runner utilities
  cplex/            CPLEX implementation of QIP, OH, UNA, and BIN
  maxhs/            MaxHS runner
  transform/        CNF-to-WCNF transformations
  wmaxcdcl/         WMaxCDCL runner
```

## Requirements

Python 3.10 or later is recommended. Install the open-source Python dependency
with

```bash
python -m pip install -r requirements.txt
```

The CPLEX implementation additionally requires the IBM CPLEX Python API. The
MaxSAT runners require the corresponding CASH, MaxHS, or WMaxCDCL executable.
External solvers are not included.

## Basic usage

Transform a CNF instance into WCNF using one of the linear formulations.

```bash
python solvers/transform/cnf_to_wcnf.py input.cnf output.wcnf K OH SEv1
```

Run the CPLEX implementation.

```bash
python solvers/cplex/cplex_diversesat.py input.cnf K OH SEv1
```

Replace `OH` with another supported formulation and replace `SEv1` with
`SEv3` to select DIAG.

## License

This project is released under the MIT License. See `LICENSE`.
