"""Small checks using PySAT and an independent enumeration of the CNF models."""

from contextlib import redirect_stdout
from importlib.util import find_spec
from io import StringIO
from itertools import combinations, product
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from pysat.examples.rc2 import RC2
from pysat.formula import WCNF

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "running_example.cnf"
sys.path.insert(0, str(ROOT / "codes"))

from cadical_enumerate import expand_full_models
from cnf_to_wcnf import compile_wcnf
from common.dimacs import load_cnf, report_selection


def satisfying_rows(cnf):
    return {
        row for row in product((0, 1), repeat=cnf.nv)
        if all(any(row[abs(x) - 1] == (x > 0) for x in clause) for clause in cnf.clauses)
    }


def diversity(rows):
    return sum(a != b for x, y in combinations(rows, 2) for a, b in zip(x, y))


class EncodingTests(unittest.TestCase):
    def check_encoding(self, cnf, k, encoding, order):
        rows = satisfying_rows(cnf)
        best = max(map(diversity, combinations(rows, k)), default=None)
        formula, total, delta, _ = compile_wcnf(cnf, k, encoding, order)
        with RC2(formula) as rc2:
            model = rc2.compute()
            if best is None:
                self.assertIsNone(model)
                return
            self.assertIsNotNone(model)
            self.assertEqual(total - delta - rc2.cost, best)
            true_lits = set(model)
        selected = [
            tuple(int(int(var) in true_lits) for var in line.split()[2:])
            for line in formula.comments if line.startswith("c row ")
        ]
        self.assertEqual(len(selected), k)
        self.assertEqual(len(set(selected)), k)
        self.assertTrue(set(selected) <= rows)
        self.assertEqual(diversity(selected), best)
        if order == "LEX":
            self.assertEqual(selected, sorted(selected))
        else:
            for j in range(min(k - 1, cnf.nv)):
                self.assertTrue(all(selected[j][j] <= row[j] for row in selected[j+1:]))

    def check_example(self, encoding):
        cnf = load_cnf(EXAMPLE)
        for order, k in product(("LEX", "DIAG"), (2, 3, 4, 5, 6)):
            with self.subTest(encoding=encoding, order=order, k=k):
                self.check_encoding(cnf, k, encoding, order)

    def test_una(self):
        self.check_example("UNA")

    @unittest.skipUnless(find_spec("pindakaas"), "OH requires pindakaas")
    def test_oh(self):
        self.check_example("OH")

    @unittest.skipUnless(find_spec("pindakaas"), "BIN requires pindakaas")
    def test_bin(self):
        self.check_example("BIN")

    def test_cli_formats_and_overwrite_protection(self):
        with TemporaryDirectory() as d:
            for legacy in (False, True):
                path = Path(d) / ("legacy.wcnf" if legacy else "modern.wcnf")
                cmd = [sys.executable, str(ROOT / "codes" / "cnf_to_wcnf.py"),
                       str(EXAMPLE), str(path), "2", "UNA", "LEX"]
                if legacy:
                    cmd.append("--legacy")
                subprocess.run(cmd, check=True, capture_output=True)
                content = path.read_text(encoding="ascii")
                self.assertEqual("p wcnf " in content, legacy)
                formula = WCNF(from_file=str(path))
                self.assertIn("c diversity-offset 3", formula.comments)
                with RC2(formula) as rc2:
                    self.assertIsNotNone(rc2.compute())
                    self.assertEqual(rc2.cost, 0)
                result = subprocess.run(cmd, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("already exists", result.stderr)
                self.assertEqual(path.read_text(encoding="ascii"), content)

    def test_free_variables(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "free.cnf"
            path.write_text("c two free variables\np cnf 3 1\n1 0\n", encoding="ascii")
            cnf = load_cnf(path)
        self.assertEqual(cnf.nv, 3)
        for order in ("LEX", "DIAG"):
            self.check_encoding(cnf, 4, "UNA", order)
        full = list(expand_full_models([1], cnf.nv))
        self.assertEqual(len(full), 4)
        with redirect_stdout(StringIO()) as stream:
            report_selection(cnf, full, 4)
        self.assertIn("completed: 4 models, diversity 8", stream.getvalue())

    def test_invalid_selections(self):
        cnf = load_cnf(EXAMPLE)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            report_selection(cnf, [[-1, 2, -3], [-1, 2, -3]], 2)
        with self.assertRaisesRegex(ValueError, "Invalid"):
            report_selection(cnf, [[-1, -2, -3], [1, -2, 3]], 2)
        with self.assertRaisesRegex(ValueError, "at least 2"):
            compile_wcnf(cnf, 1, "UNA", "LEX")


if __name__ == "__main__":
    unittest.main()
