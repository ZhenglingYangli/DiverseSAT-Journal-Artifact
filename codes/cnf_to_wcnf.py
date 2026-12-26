"""Compile a Diverse SAT instance to weighted partial MaxSAT."""

from __future__ import annotations

import argparse
from pathlib import Path
from math import floor, log2

from pysat.formula import CNF, IDPool, WCNF
import pysat.card as card

from common.dimacs import load_cnf
from common.distinctness import add_se_constraints


def compile_wcnf(cnf: CNF, k: int, encoding: str, se_mode: str) -> tuple[WCNF, int, int, int]:
    if k < 2:
        raise ValueError("k must be at least 2")
    encoding = encoding.upper()
    if encoding not in {"OH", "UNA", "BIN"}:
        raise ValueError(f"unsupported encoding {encoding!r}")
    if se_mode not in {"LEX", "DIAG", "SEv1", "SEv3"}:
        raise ValueError(f"unsupported SE mode {se_mode!r}")
    # UNA uses only cardinality constraints. The other encodings also need PB.
    if encoding in {"OH", "BIN"}:
        try:
            import pindakaas  # noqa: F401
        except ImportError as exc:
            raise ImportError("OH and BIN require pindakaas. Install requirements.txt.") from exc
        from pysat.pb import EncType, PBEnc

    vpool = IDPool(start_from=1)
    v = lambda i, j: vpool.id(f"V@{i}@{j}")
    u = lambda j, i: vpool.id(f"U@{j}@{i}")
    z = lambda j, i, ip: vpool.id(f"Z@{j}@{i}@{ip}")
    new_var = lambda name: vpool.id(name)

    wcnf = WCNF()
    n = cnf.nv
    obj_sum = 0
    delta = 0

    # K copies of the SAT instance.
    for i in range(1, k + 1):
        for clause in cnf.clauses:
            wcnf.append([v(i, lit) if lit > 0 else -v(i, -lit) for lit in clause])

    if encoding == "OH":
        for j in range(1, n + 1):
            wcnf.extend(
                card.CardEnc.equals(
                    lits=[u(j, i) for i in range(0, k + 1)],
                    bound=1,
                    encoding=card.EncType.cardnetwrk,
                    vpool=vpool,
                )
            )
            wcnf.extend(
                PBEnc.equals(
                    lits=[u(j, i) for i in range(1, k + 1)] + [-v(i, j) for i in range(1, k + 1)],
                    weights=[i for i in range(1, k + 1)] + [1] * k,
                    bound=k,
                    vpool=vpool,
                    encoding=EncType.best,
                )
            )
            for i in range(1, k + 1):
                weight = i * (k - i)
                if weight:
                    wcnf.append([u(j, i)], weight)
                    obj_sum += weight

    elif encoding == "UNA":
        for i in range(2, k + 1):
            for j in range(1, n + 1):
                wcnf.append([-u(j, i), u(j, i - 1)])
        for j in range(1, n + 1):
            wcnf.extend(
                card.CardEnc.equals(
                    lits=[u(j, i) for i in range(1, k + 1)] + [-v(i, j) for i in range(1, k + 1)],
                    bound=k,
                    encoding=card.EncType.cardnetwrk,
                    vpool=vpool,
                )
            )
            for i in range(1, k + 1):
                weight = i * (k - i) - (i - 1) * (k - i + 1)
                if weight > 0:
                    wcnf.append([u(j, i)], weight)
                    obj_sum += weight
                elif weight < 0:
                    wcnf.append([-u(j, i)], -weight)
                    obj_sum -= weight
                    delta -= weight

    elif encoding == "BIN":
        log_k = floor(log2(k))
        for j in range(1, n + 1):
            wcnf.extend(
                PBEnc.equals(
                    lits=[u(j, i) for i in range(0, log_k + 1)] + [-v(i, j) for i in range(1, k + 1)],
                    weights=[2**i for i in range(0, log_k + 1)] + [1] * k,
                    bound=k,
                    vpool=vpool,
                    encoding=EncType.best,
                )
            )
            for i in range(0, log_k + 1):
                wcnf.append([u(j, i)], weight=k * (2**i))
                obj_sum += k * (2**i)
                for ip in range(0, log_k + 1):
                    wcnf.append([-u(j, i), -u(j, ip), z(j, i, ip)])
                    wcnf.append([-z(j, i, ip)], weight=2 ** (i + ip))
                    obj_sum += 2 ** (i + ip)
                    delta += 2 ** (i + ip)

    se_count = add_se_constraints(se_mode, wcnf.append, new_var, v, k, n)
    # Record original IDs after allocation so clause order and numbering are preserved.
    wcnf.comments.append("c diversat-projection-v1")
    for i in range(1, k + 1):
        wcnf.comments.append("c row " + " ".join(str(v(i, j)) for j in range(1, n + 1)))
    return wcnf, obj_sum, delta, se_count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_path")
    parser.add_argument("output_path")
    parser.add_argument("k", type=int)
    parser.add_argument("encoding", choices=["OH", "UNA", "BIN"])
    parser.add_argument("se_mode", choices=["LEX", "DIAG", "SEv1", "SEv3"])
    parser.add_argument("--legacy", action="store_true", help="write a p wcnf header")
    args = parser.parse_args()
    if args.k < 2:
        parser.error("k must be at least 2")

    output = Path(args.output_path)
    if output.resolve() == Path(args.input_path).resolve():
        parser.error("Use a separate output path")
    cnf = load_cnf(args.input_path)
    wcnf, obj_sum, delta, _ = compile_wcnf(cnf, args.k, args.encoding, args.se_mode)
    offset = obj_sum - delta
    wcnf.comments.append(f"c diversity-offset {offset}")
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output.open("x", encoding="ascii", newline="\n") as stream:
            wcnf.to_fp(stream, format="legacy" if args.legacy else "mse22")
    except FileExistsError:
        parser.error(f"{output} already exists. Choose a new WCNF path.")
    print(f"{output}: optimal diversity = {offset} - optimum cost")


if __name__ == "__main__":
    main()
