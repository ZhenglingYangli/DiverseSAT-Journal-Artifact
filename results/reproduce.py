"""Recompute the experimental tables and figure data using the accepted per-run records."""
from hashlib import sha256
from collections import Counter, defaultdict
import csv
import gzip
from itertools import product
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent
if not __debug__: raise SystemExit("Run without -O to keep checks enabled.")
K = (2, 3, 4, 5, 10)
SOLVERS = ("CPLEX", "MaxHS", "UWrMaxSAT", "WMaxCDCL S6", "EvalMaxRes")
ENC = ("OH", "UNA", "BIN")
ORD = ("LEX", "DIAG")
CFG = list(product(SOLVERS, ENC, ORD))


def read(name):
    opener = gzip.open if name.endswith(".gz") else open
    with opener(ROOT / "data" / name, "rt", encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


written = []


def write(name, header, rows):
    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    written.append(out / (name + ".csv"))
    with written[-1].open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([header.split(), *rows])


def slash(*values):
    return "/".join(map(str, values))


instances = list(read("instances.csv"))
names = {r["instance"] for r in instances}
assert len(names) == len(instances) == 289
problems = set(product(K, names))
groups = [(k, {(k, x) for x in names}) for k in K] + [("Total", problems)]
rows = []
for family in sorted({r["family"] for r in instances}) + ["All"]:
    group = [r for r in instances if family == "All" or family == r["family"]]
    stats = []
    for key in ("variables", "clauses"):
        values = [int(r[key]) for r in group]
        stats.extend((f"{mean(values):.0f}", f"{median(values):.1f}".removesuffix(".0")))
    length = mean(int(r["literals"]) / int(r["clauses"]) for r in group)
    rows.append([family, len(group), *stats, f"{length:.2f}"])
write("benchmarks", "family n variables_mean variables_median clauses_mean clauses_median mean_length", rows)

# Problem keys are (k, formula), configurations are (solver, encoding, ordering).
times, values = defaultdict(dict), defaultdict(dict)
optimal, seen = {}, set()
nvars = {r["instance"]: int(r["variables"]) for r in instances}
costs = set()
for r in read("runs.csv.gz"):
    c = r["method"], r["enc"], r["order"]
    if c not in CFG and c not in [("CaDiCaL", "", ""), ("CaDiCaL-Greedy", "", "")]:
        raise ValueError(c)
    p = int(r["k"]), r["instance"]
    assert p in problems and (c, p) not in seen
    seen.add((c, p))
    if r["cost_before_limit"]:
        assert c[0] == "UWrMaxSAT" and c[1] in ("OH", "UNA") and r["status"] == "timeout"
        k, x = p
        weight = sum(j*(k-j) for j in range(k+1)) if c[1] == "OH" else k*k//4
        assert nvars[x]*weight - int(r["cost_before_limit"]) == int(r["observed"])
        costs.add((c, p))
    if c not in CFG:
        assert bool(r["observed"]) == (r["success"] == "1")
    if r["observed"]:
        values[c][p] = int(r["observed"])
    if c in CFG and r["success"] == "1":
        times[c][p] = float(r["seconds"])
        assert 0 < times[c][p] <= 7200
        ref = optimal.setdefault(p, values[c][p])
        assert ref == values[c][p]
assert len(seen) == 32 * len(problems)
assert all(value <= optimal.get(p, value) for scores in values.values() for p, value in scores.items())

# QIP is a separate comparison. Count only timely claims corroborated by the linear runs.
qip = {"SEv1": set(), "SEv3": set()}
seen = set()
quadratic = {}
for r in read("qip.csv.gz"):
    p = int(r["k"]), r["Benchmark"]
    se = r["se"]
    assert se in qip and p in problems and (se, p) not in seen
    seen.add((se, p))
    quadratic[se, p] = r
    if r["within_limit_claim"] == "1" and float(r["BEST"]) == optimal.get(p):
        qip[se].add(p)
assert len(seen) == 2 * len(problems)

rows = []
for solver, enc in [("CPLEX", "QIP"), *product(SOLVERS, ENC)]:
    pair = qip.values() if enc == "QIP" else [times[solver, enc, o].keys() for o in ORD]
    rows.append([solver, enc, *(slash(*(len(b & s) for s in pair)) for _, b in groups)])
feasible = set().union(*(values[c] for c in CFG))
for label, s in [("optimal", optimal.keys()), ("feasible_only", feasible - optimal.keys()),
                 ("no_value", problems - feasible)]:
    rows.append([label, "", *(len(b & s) for _, b in groups)])
common = set.intersection(*[{x for k, x in optimal if k == j} for j in K])
proofs = Counter(p for c in CFG for p in times[c])
rows.append(["median_proofs", f"n={len(common)}",
             *(int(median(proofs[k, x] for x in common)) for k in K), ""])
write("overall", "solver_or_outcome encoding_or_sample k2 k3 k4 k5 k10 total", rows)

solved = {m: set().union(*(times[c] for c in CFG if c[0] == m)) for m in SOLVERS}
rows = []
for m in SOLVERS:
    t = [v for c in CFG if c[0] == m for v in times[c].values()]
    n = len(problems) * len(ENC) * len(ORD)
    par2 = (sum(t) + 14400 * (n - len(t))) / n
    exclusive = solved[m].difference(*(solved[s] for s in SOLVERS if s != m))
    rows.append([m, *(sum(v <= limit for v in t) for limit in (600, 1800, 7200)),
                 f"{par2:.2f}", len(solved[m]), len(exclusive)])
solver_table = rows
write("solvers", "solver s600 s1800 s7200 par2 solved exclusive", rows)

a = values["CaDiCaL", "", ""]
g = values["CaDiCaL-Greedy", "", ""]
u = values["UWrMaxSAT", "UNA", "LEX"]
rows = []
for k, b in groups:
    paired = b & a.keys() & g.keys() & u.keys()
    wins = []
    for base in (a, g):
        w = sum(u[p] > base[p] for p in paired)
        t = sum(u[p] == base[p] for p in paired)
        wins.append(slash(w, t, len(paired) - w - t))
    means = [f"{mean(s[p] for p in paired):.2f}" if k != "Total" else "" for s in (a, g, u)]
    rows.append([k, len(paired), *(len(b & s.keys()) for s in (a, g, u)), *means, *wins])
write("baselines", "k n enum greedy uwr mean_enum mean_greedy mean_uwr vs_enum vs_greedy", rows)
known = a.keys() & g.keys() & u.keys() & optimal.keys()

rows = []
for k, b in groups:
    lex, diag = [{(p, m, e): t for m, e in product(SOLVERS, ENC)
                  for p, t in times[m, e, o].items() if p in b} for o in ORD]
    l, d = ({p for p, _, _ in runs} for runs in (lex, diag))
    shared = lex.keys() & diag.keys()
    wins = [sum(x[i] < y[i] for i in shared) for x, y in ((lex, diag), (diag, lex))]
    rows.append([k, len(lex), len(diag), len(l & d), len(l - d), len(d - l), *wins])
write("ordering", "k lex diag both lex_only diag_only lex_faster diag_faster", rows)

# Family tables. Ranks use unrounded sums within one family, k and order.
families = defaultdict(set)
for r in instances:
    families[r["family"]].add(r["instance"])
rows = []
for k in K:
    for family in sorted(families) + ["Total"]:
        sample = {(k, x) for x in (names if family == "Total" else families[family])}
        for order in (*ORD, ""):
            data = []
            configs = [c for c in CFG if c[2] == order] if order else [
                ("CaDiCaL", "", ""), ("CaDiCaL-Greedy", "", "")]
            for c in configs:
                tt = [times[c][p] for p in sorted(sample) if p in times[c]]
                n = len(tt) if order else len(sample & values[c].keys())
                sec = "" if not order else "--" if not n else "<1" if sum(tt)<n else f"{mean(tt):.0f}"
                data.append((c, n, sec, sum(values[c].get(p, 0) for p in sample)))
            for (m,e,_), n, sec, score in data:
                bold = int(bool(order and n and n == max(x[1] for x in data)))
                line = int(bool(order and score and score == max(x[3] for x in data)))
                rows.append([k, family, len(sample & optimal.keys()), len(sample), order, m, e,
                             n, sec, f"{score/len(sample):.0f}", bold, line])
write("families", "k family covered formulas order method enc proofs_or_completions mean_proof_seconds mean_diversity bold underline", rows)

# Figure 9. Every step is one accepted proof, pooled over both orderings.
rows = []
for k,m,e in product(K,SOLVERS,ENC):
    t = sorted(s for o in ORD for p,s in times[m,e,o].items() if p[0]==k)
    rows.extend([k,m,e,i,s] for i,s in enumerate(t,1))
write("fig09", "k solver encoding proofs seconds", rows)

# Figure 10. Same CPLEX ordering, intersection over the three linear encodings.
rows = []
for o,se in zip(ORD, qip):
    joint = set.intersection(*(set(times["CPLEX",e,o]) for e in ENC))
    assert qip[se] <= joint
    for k in K:
        sample = {p for p in joint if p[0]==k}
        extra = sample - qip[se]
        matched = sum(quadratic[se,p]["status"]=="MIP_time_limit_feasible" and
                      float(quadratic[se,p]["BEST"])==optimal[p] for p in extra)
        rows.append([o,k,len(sample),len(sample)-len(extra),matched,len(extra)-matched,len(extra)])
write("fig10", "ordering k all_linear accepted_qip timeout_optimal_incumbent other additional", rows)

# Figure 11. Size comparisons use the matched subset only.
size = {}
for r in read("size.csv.gz"):
    key = int(r["k"]),r["instance"],r["order"],r["enc"]
    assert key not in size
    size[key] = int(r["variables"]),int(r["clauses"])
ids = {key[1] for key in size}
assert len(ids)==260 and ids <= names and set(size)==set(product(K,ids,ORD,ENC))
rows = []
for k,e in product(K,ENC):
    med = [median(col) for col in zip(*(size[k,x,"LEX",e] for x in ids))]
    cfg = "EvalMaxRes",e,"LEX"
    n = sum((k,x) in times[cfg] for x in ids)
    f = sum((k,x) in values[cfg] for x in ids)
    rows.append([k,e,*med,n,f-n,len(ids)-f,f])
write("fig11", "k encoding median_variables median_clauses optimal feasible_only no_record with_value", rows)

# Figure 12. Hold formula, solver and encoding fixed at both k values.
rows = []
for m,e,x in product(sorted(SOLVERS),sorted(ENC),sorted(names)):
    t = [times[m,e,o].get((k,x)) for k,o in product((2,10),ORD)]
    if all(t):
        rows.append([m,e,x,*t])
write("fig12", "solver encoding formula LEX_2 DIAG_2 LEX_10 DIAG_10", rows)
assert len(rows)==413 and [sum(r[j]<r[j+1] for r in rows) for j in (3,5)]==[137,282]


# Further comparisons in the text, using the same accepted values as the tables.
assert (len(optimal), len(feasible - optimal.keys()), len(problems - feasible)) == (852,487,106)
assert len(common) == 104 and sum(proofs.values()) == 16931
assert len(known) == 718 and [sum(s[p]==optimal[p] for p in known) for s in (a,g,u)] == [25,389,694]
claims = [r for r in quadratic.values() if r["within_limit_claim"]=="1"]
assert len(claims)==490 and sum(map(len,qip.values()))==411
for (se,p),r in quadratic.items():
    if r["within_limit_claim"]=="1" and p not in qip[se]:
        assert any(p in v and v[p]>float(r["BEST"]) for v in values.values())
    if r["status"]=="MIP_infeasible":
        assert any(p in v for v in values.values())
assert sum(r["status"]=="MIP_infeasible" for r in quadratic.values())==310

below = {p for p in optimal if p[0]==10 and optimal[p]<25*nvars[p[1]]}
at_bound = {p for p in optimal if p[0]==10} - below
covered = {e: set().union(*(times[m,e,o] for m,o in product(SOLVERS[1:], ORD))) for e in ENC}
assert len(below)==88 and len(at_bound)==16
assert covered["UNA"] & at_bound == covered["BIN"] & at_bound
assert [len(covered[e] & below) for e in ("UNA","BIN")]==[73,8]
for k,x,o in product(K,ids,ORD):
    for j in (0,1):
        assert size[k,x,o,"BIN"][j] < min(size[k,x,o,e][j] for e in ("OH","UNA"))
for o in ORD:
    c,d = ("EvalMaxRes","UNA",o), ("EvalMaxRes","BIN",o)
    sample = {(10,x) for x in ids} & values[c].keys() & values[d].keys()
    sample -= times[c].keys() & times[d].keys()
    wins = sum(values[c][p]>values[d][p] for p in sample)
    assert (wins,len(sample)) == ((153,159) if o=="LEX" else (154,157))
for cplex,expected in [(True,(82,106)),(False,(22,307))]:
    subset = [r for r in rows if (r[0]=="CPLEX")==cplex]
    assert (sum(2*r[5]<r[6] for r in subset),len(subset))==expected

assert len(costs) == 2243

# Compare the ten ordered CSV outputs with the version checked against the paper.
digest = sha256()
for file in written:
    digest.update(file.read_bytes())
assert digest.hexdigest() == "674b4edfd3d47f39720da075e4b2c6411d5f6663b2166bf7a18b4585b9fb830e", "Output differs from the checked release"

# Display only the solver summary after all checks pass.
print(f"{'Solver':<14} {'600 s':>6} {'1800 s':>7} {'7200 s':>7} {'PAR-2 (s)':>10} {'Solved':>7} {'Exclusive':>10}")
for m, t1, t2, t3, par2, total, only in solver_table:
    print(f"{m:<14} {t1:>6} {t2:>7} {t3:>7} {par2:>10} {total:>7} {only:>10}")
