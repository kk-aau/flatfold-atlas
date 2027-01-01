from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.grid_outline import analyze


class GridOutline(unittest.TestCase):
    def run_case(self, ring, dots=()):
        return analyze({"parts": [{"rings": [ring]}]}, dots)

    def test_pair_and_closure(self):
        self.assertEqual(self.run_case([[0, 0], [2, 0], [2, 1]])["status"], "passed")
        out = self.run_case([[0, 0], [3, 0], [3, 1]])
        self.assertEqual([(e["ring"], e["edge"]) for e in out["errors"]], [(1, 3)])
        self.assertEqual(self.run_case([[1, 1], [1, 1], [1, 2]])["status"], "invalid")

    def test_diagonal_starts(self):
        self.assertEqual(self.run_case([[.25, .25], [1.25, .25], [1.25, .75]])["status"], "passed")
        for wrong in [[.25, .25], [.25, 1], [-1, 1], [13, 1]]:
            self.assertEqual(self.run_case([[0, 0], [1, 0], wrong])["status"], "invalid")

    def test_dot_is_checked_only_when_requested(self):
        r = [[1, 1], [1.5, .5], [2.5, 1.5], [2, 2]]
        self.assertEqual(self.run_case(r, [1])["directions"], {"45°": 4})
        self.assertEqual(self.run_case([[0, 0], [1, 0], [1, 1]], [1])["status"], "invalid")
        with self.assertRaises(ValueError):
            self.run_case(r, [2])

    def test_invalid_input(self):
        for d in ({}, {"parts": []}, {"parts": [{}]}, {"parts": [{"rings": [None]}]}):
            with self.assertRaises(ValueError):
                analyze(d)
        with self.assertRaises(ValueError):
            self.run_case([[True, 1], [1, 2], [0, 1]])


if __name__ == "__main__":
    unittest.main()
