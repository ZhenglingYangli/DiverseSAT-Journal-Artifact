#!/usr/bin/env python3
"""Run CNF->WCNF transformations over an instance list."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from common.config import TRANSFORM_CUTOFF_SECONDS  # noqa: E402


def read_instances(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text().splitlines() if line.strip() and not line.startswith("#")]


def resolve_benchmark(bench_dir: Path, name: str) -> Path:
    direct = bench_dir / name
    if direct.is_file():
        return direct
    matches = sorted(path for path in bench_dir.rglob(name) if path.is_file())
    if matches:
        return matches[0]
    raise FileNotFoundError(f"missing benchmark under {bench_dir}: {name}")


def run_transform(name: str, bench_dir: Path, out_dir: Path, transformer: Path, args: argparse.Namespace) -> None:
    in_path = resolve_benchmark(bench_dir, name)
    out_path = out_dir / f"{Path(name).stem}.wcnf"
    if out_path.is_file() and out_path.stat().st_size > 0:
        print(f"[skip] transform output exists: {out_path}", flush=True)
        return
    # Write to a .part file and rename atomically on success, so a job killed
    # mid-write (e.g. OOM) never leaves a truncated .wcnf that a resumed run
    # would mistake for a finished transform.
    tmp_path = out_path.with_name(out_path.name + ".part")
    cmd = [
        sys.executable,
        str(transformer),
        str(in_path),
        str(tmp_path),
        str(args.k),
        args.encoding,
        args.se_mode,
    ]
    print("[transform]", " ".join(cmd), flush=True)
    try:
        subprocess.run(cmd, check=True, timeout=TRANSFORM_CUTOFF_SECONDS)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    tmp_path.replace(out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench-dir", required=True)
    parser.add_argument("--instance-list", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--k", required=True)
    parser.add_argument("--encoding", required=True)
    parser.add_argument("--se-mode", required=True)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    transformer = root / "transform/cnf_to_wcnf.py"
    bench_dir = Path(args.bench_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    instances = read_instances(Path(args.instance_list))
    task_id = os.environ.get("SLURM_ARRAY_TASK_ID")
    if task_id:
        idx = int(task_id) - 1
        if idx < 0 or idx >= len(instances):
            raise IndexError(f"SLURM_ARRAY_TASK_ID={task_id} outside 1..{len(instances)}")
        instances = [instances[idx]]

    workers = max(1, min(args.workers, len(instances)))
    if workers == 1:
        for name in instances:
            run_transform(name, bench_dir, out_dir, transformer, args)
    else:
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [
                executor.submit(run_transform, name, bench_dir, out_dir, transformer, args)
                for name in instances
            ]
            for future in futures:
                future.result()


if __name__ == "__main__":
    main()

