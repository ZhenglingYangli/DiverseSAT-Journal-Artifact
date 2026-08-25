# Benchmark Instances

The benchmark CNF files used in the accompanying paper are not redistributed
in this repository. They retain the terms of their original sources and may
also be too large for an ordinary source-code repository.

After obtaining the instances from their original sources, store them in any
local directory. All solver and transformation programs accept explicit input
paths, so the benchmark files do not need to be copied into this repository.

For example, transform one local instance with

```bash
python solvers/transform/cnf_to_wcnf.py \
  /path/to/benchmarks/instance.cnf \
  output.wcnf \
  5 OH SEv1
```

The expected input format is standard DIMACS CNF. Generated WCNF files, solver
logs, and experimental outputs should remain outside version control.
