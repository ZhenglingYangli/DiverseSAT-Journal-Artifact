# Experimental results

Run commands from the repository root with Python 3.10+.

## Files

| Input | Coverage |
| --- | --- |
| [instances.csv](data/instances.csv) | 289 formulas in seven families |
| [runs.csv.gz](data/runs.csv.gz) | 43,350 solver runs and 2,890 baseline runs |
| [qip.csv.gz](data/qip.csv.gz) | 2,890 CPLEX runs, SEv1 = LEX and SEv3 = DIAG |
| [size.csv.gz](data/size.csv.gz) | 7,800 WCNF sizes for 260 matched formulas |
| [five.json](data/five.json) | Certificates for the five implication graphs |

## Tables and plot data

```console
python results/reproduce.py
```

This prints the solver summary and writes ten CSV files to `results/output/`.
No external packages or solvers are needed.

- Tables: `benchmarks.csv`, `overall.csv`, `solvers.csv`, `baselines.csv`, `ordering.csv`, `families.csv`
- Plot data: `fig09.csv` through `fig12.csv`

## Figures 9–12

After generating the CSV files, run `python -m pip install matplotlib numpy`.
Each script reads the corresponding CSV and saves a PDF in `results/output/`.

| Figure | Run from the repository root | Output |
| --- | --- | --- |
| 9. Cumulative proofs | `python results/plot09.py` | fig09.pdf |
| 10. QIP outcomes | `python results/plot10.py` | fig10.pdf |
| 11. Encoding sizes and outcomes | `python results/plot11.py` | fig11.pdf |
| 12. Paired proof times | `python results/plot12.py` | fig12.pdf |

## Implication graph table

```console
python results/verify_five.py CNF_DIRECTORY
```

Replace `CNF_DIRECTORY` with the folder containing the [Track 1](https://mccompetition.org/past_iterations)
files `mc2024_track1_NNN.cnf` for IDs 179, 180, 181, 183 and 184.
