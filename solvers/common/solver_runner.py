#!/usr/bin/env python3
"""Shared job runner for solver-oriented strict rerun directories."""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INTERNAL_SOLVERS = {"CPLEX", "CaDiCaL", "CaDiCaL-Greedy"}


def run_with_tree_timeout(cmd: list[str], out, timeout: int, cwd=None) -> None:
    """Run cmd in its own process group; on timeout kill the whole group.

    External solvers such as the CASH proxy script spawn grandchildren; killing
    only the direct child would leave orphan solver processes on the node.
    """
    proc = subprocess.Popen(
        cmd,
        stdout=out,
        stderr=subprocess.STDOUT,
        text=True,
        cwd=cwd,
        start_new_session=True,
    )
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            proc.kill()
        proc.wait()
        raise
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, cmd)


def solver_command(solver: str, solver_bin: str, input_path: Path, args: argparse.Namespace) -> list[str]:
    if solver == "CPLEX":
        return [sys.executable, str(ROOT / "cplex/cplex_diversesat.py"), str(input_path), str(args.k), args.encoding, args.se_mode]
    if solver == "CaDiCaL":
        return [sys.executable, str(ROOT / "cadical/cadical_enumerate.py"), str(input_path), str(args.k)]
    if solver == "CaDiCaL-Greedy":
        return [sys.executable, str(ROOT / "cadical_greedy/cadical_greedy.py"), str(input_path), str(args.k)]
    solver_path = Path(solver_bin).expanduser()
    if solver_path.parent != Path(".") or solver_bin.startswith(("/", ".", "~")):
        solver_bin = str(solver_path.resolve())
    return [solver_bin, str(input_path.resolve())]


def resolve_input(input_dir: Path, name: str, suffix: str) -> Path:
    path = input_dir / name
    if path.is_file():
        return path
    if suffix == ".wcnf":
        path = input_dir / f"{Path(name).stem}.wcnf"
        if path.is_file():
            return path
    if suffix == ".cnf":
        matches = sorted(path for path in input_dir.rglob(name) if path.is_file())
        if matches:
            return matches[0]
    raise FileNotFoundError(input_dir / name)


def selected_inputs(input_dir: Path, instance_list: str | None, suffix: str) -> list[Path]:
    if instance_list:
        names = [line.strip() for line in Path(instance_list).read_text().splitlines() if line.strip() and not line.startswith("#")]
        task_id = os.environ.get("SLURM_ARRAY_TASK_ID")
        if task_id:
            idx = int(task_id) - 1
            if idx < 0 or idx >= len(names):
                raise IndexError(f"SLURM_ARRAY_TASK_ID={task_id} outside 1..{len(names)}")
            names = [names[idx]]
        inputs = []
        for name in names:
            inputs.append(resolve_input(input_dir, name, suffix))
        return inputs
    return sorted(p for p in input_dir.rglob("*") if p.is_file() and (not suffix or p.name.endswith(suffix)))


def run_input(idx: int, total: int, path: Path, args: argparse.Namespace, out_dir: Path) -> None:
    out_path = out_dir / f"{path.name}.out"
    cmd = solver_command(args.solver, args.solver_bin, path, args)
    print(f"[{idx}/{total}]", " ".join(cmd), flush=True)
    start = time.time()
    with out_path.open("w") as out:
        try:
            if args.solver in INTERNAL_SOLVERS:
                run_with_tree_timeout(cmd, out, args.timeout)
            else:
                work_root = out_dir / "_work"
                work_root.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(prefix=f"{args.solver}-{path.stem}-", dir=work_root) as work_dir:
                    run_with_tree_timeout(cmd, out, args.timeout, cwd=work_dir)
                try:
                    work_root.rmdir()
                except OSError:
                    pass
        except subprocess.TimeoutExpired:
            # A solver may leave its final line unterminated. Start our marker
            # on a fresh line so downstream parsers never see "...@@@ timeout".
            out.write(f"\n@@@ timeout\n>>> Benchmark {path.name} TimeCost {time.time() - start}\n")
        except subprocess.CalledProcessError:
            # CPLEX Error 1001 and similar child failures used to return
            # SLURM COMPLETED with no @@@ line, so the instance looked blank.
            out.write(f"\n@@@ solver_error\n>>> Benchmark {path.name} TimeCost {time.time() - start}\n")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solver", required=True)
    parser.add_argument("--solver-bin", required=True)
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--instance-list")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--suffix", default="")
    parser.add_argument("--k", default="")
    parser.add_argument("--encoding", default="")
    parser.add_argument("--se-mode", default="")
    parser.add_argument("--timeout", type=int, default=7200)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args(argv)

    input_dir = Path(args.input_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    inputs = selected_inputs(input_dir, args.instance_list, args.suffix)
    if not inputs:
        raise RuntimeError(f"no inputs found in {input_dir} with suffix {args.suffix!r}")

    workers = max(1, min(args.workers, len(inputs)))
    if workers == 1:
        for idx, path in enumerate(inputs, 1):
            run_input(idx, len(inputs), path, args, out_dir)
    else:
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [
                executor.submit(run_input, idx, len(inputs), path, args, out_dir)
                for idx, path in enumerate(inputs, 1)
            ]
            for future in futures:
                future.result()


if __name__ == "__main__":
    main()
