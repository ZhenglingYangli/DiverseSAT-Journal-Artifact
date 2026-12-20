"""CaDiCaL 3.1.0 library for enumeration and CLI for the greedy first model."""
import ctypes as ct
import os
from pathlib import Path
import subprocess
import tempfile


def cadical_library():
    """Bind the public C API. Do not fall back to a different PySAT backend."""
    path = os.environ.get("CADICAL_LIBRARY", "")
    if not Path(path).is_absolute() or not Path(path).is_file():
        raise ValueError("Set CADICAL_LIBRARY to the absolute path of libcadical.so (3.1.0)")
    lib = ct.CDLL(path)
    for name, result, args in (
        ("signature", ct.c_char_p, []),
        ("init", ct.c_void_p, []),
        ("release", None, [ct.c_void_p]),
        ("set_option", None, [ct.c_void_p, ct.c_char_p, ct.c_int]),
        ("add", None, [ct.c_void_p, ct.c_int]),
        ("solve", ct.c_int, [ct.c_void_p]),
        ("val", ct.c_int, [ct.c_void_p, ct.c_int]),
    ):
        fn = getattr(lib, "ccadical_" + name)
        fn.restype, fn.argtypes = result, args
    signature = lib.ccadical_signature().decode()
    if signature.split("-")[:2] != ["cadical", "3.1.0"]:
        raise ValueError(f"Expected CaDiCaL 3.1.0, got {signature}")
    return lib


class IncrementalSAT:
    """Use one incremental CaDiCaL instance per formula."""

    def __init__(self, clauses):
        self.lib = cadical_library()
        self.clauses = clauses
        self.calls = 0

    def __enter__(self):
        self.handle = self.lib.ccadical_init()
        if not self.handle:
            raise MemoryError("CaDiCaL initialization failed")
        return self

    def __exit__(self, *exc):
        self.lib.ccadical_release(self.handle)

    def enum_models(self):
        lib, solver = self.lib, self.handle
        lib.ccadical_set_option(solver, b"quiet", 1)
        add, val = lib.ccadical_add, lib.ccadical_val
        # Import variables through the original clauses alone.
        # Do not reserve the header's trailing free variables in the solver.
        highest = 0
        for clause in self.clauses:
            for lit in clause:
                if not 0 < abs(lit) < 2**31 - 1:
                    raise ValueError(f"Invalid input literal {lit}")
                highest = max(highest, abs(lit))
                add(solver, lit)
            add(solver, 0)
        while True:
            self.calls += 1
            status = lib.ccadical_solve(solver)
            if status == 20:
                return
            if status != 10:
                raise RuntimeError(f"CaDiCaL returned {status}")
            model = [val(solver, i) for i in range(1, highest + 1)]
            if any(abs(lit) != i for i, lit in enumerate(model, 1)):
                raise ValueError("CaDiCaL returned a partial assignment")
            if any(not any(model[abs(lit)-1] == lit for lit in c) for c in self.clauses):
                raise ValueError("CaDiCaL assignment violates the original CNF")
            # Block the raw assignment BEFORE expanding the tail in Python.
            for lit in model:
                add(solver, -lit)
            add(solver, 0)
            yield model


class ExternalSAT:
    def __init__(self, clauses, n, executable=None):
        self.clauses = [list(c) for c in clauses]
        self.n = n
        self.executable = executable or os.environ['CADICAL_EXECUTABLE']
        version = subprocess.check_output([self.executable, "--version"], text=True).strip()
        if version.split("-")[0] != "3.1.0":
            raise ValueError(f"Expected CaDiCaL 3.1.0, got {version}")
        self.model = None

    def solve(self):
        self.model = None
        with tempfile.TemporaryDirectory(prefix='diversesat-sat-') as work:
            inp = Path(work)/'input.cnf'
            inp.write_text(f'p cnf {self.n} {len(self.clauses)}\n' +
                           ''.join(' '.join(map(str,c))+' 0\n' for c in self.clauses))
            # Preserve the original search, including any valid completion by
            # false. Both calls use the same input file.
            lines = self._run(inp)
            if lines is None:
                return False
            # A SAT answer can omit all v-lines when every variable is free.
            # Ask for the complete witness rather than accepting an empty one.
            has_witness = any(line.split(maxsplit=1)[:1] == ['v'] for line in lines)
            partial = self._assignment(lines) if has_witness else {}
            model = self._check(partial, allow_partial=True) if has_witness else None
            if model is None:
                print(f'c CaDiCaL requesting full witness, missing {self.n-len(partial)}', flush=True)
                full = self._run(inp, '--modelalllits=1')
                if full is None:
                    raise ValueError('CaDiCaL changed SAT to UNSAT on the same input')
                model = self._validated_model(full)
                changed = sum((model[i-1] > 0) != val for i, val in partial.items())
                if changed:
                    raise ValueError(f'CaDiCaL full witness changed {changed} reported literals')
                print('c CaDiCaL full witness verified', flush=True)
            self.model = model
            return True

    def _run(self, inp, *options):
        result = subprocess.run([self.executable, *options, str(inp)],
                                capture_output=True, text=True)
        lines = result.stdout.splitlines()
        statuses = [line.split() for line in lines if line.split(maxsplit=1)[:1] == ['s']]
        if result.returncode == 20 and statuses == [['s', 'UNSATISFIABLE']]:
            if any(line.split(maxsplit=1)[:1] == ['v'] for line in lines):
                raise RuntimeError('CaDiCaL UNSAT result contains a witness')
            return None
        if result.returncode != 10 or statuses != [['s', 'SATISFIABLE']]:
            raise RuntimeError(f'CaDiCaL failed ({result.returncode}, {statuses[:2]}): {result.stderr[-1000:]}')
        return lines

    def _validated_model(self, lines):
        return self._check(self._assignment(lines))

    def _assignment(self, lines):
        assignment = {}
        terminated = False
        for line in lines:
            parts = line.split()
            if not parts or parts[0] != 'v':
                continue
            for token in parts[1:]:
                if terminated:
                    raise ValueError('CaDiCaL witness contains data after its final 0')
                lit = int(token)
                if not lit:
                    terminated = True
                elif abs(lit) > self.n:
                    raise ValueError(f'CaDiCaL witness variable out of range: {abs(lit)} > {self.n}')
                elif abs(lit) in assignment:
                    reason = 'Duplicate' if assignment[abs(lit)] == (lit > 0) else 'Contradictory'
                    raise ValueError(f'{reason} CaDiCaL assignment for variable {abs(lit)}')
                else:
                    assignment[abs(lit)] = lit > 0
        if not terminated:
            raise ValueError('CaDiCaL witness has no terminating 0')
        if not assignment and self.n:
            raise ValueError('Empty CaDiCaL witness')
        return assignment

    def _check(self, assignment, allow_partial=False):
        partial = len(assignment) != self.n
        if partial and not allow_partial:
            missing = [i for i in range(1, self.n + 1) if i not in assignment]
            raise ValueError(f'Incomplete CaDiCaL witness, missing {len(missing)} of '
                             f'{self.n} variables, first missing IDs {missing[:8]}')
        model = [i if assignment.get(i, False) else -i for i in range(1, self.n + 1)]
        values = set(model)
        for idx, clause in enumerate(self.clauses, 1):
            if not any(lit in values for lit in clause):
                if partial and allow_partial:
                    return None
                raise ValueError(f'CaDiCaL model violates clause {idx} of {len(self.clauses)}, '
                                 f'first literals {clause[:8]}')
        return model

    def get_model(self):
        return self.model
