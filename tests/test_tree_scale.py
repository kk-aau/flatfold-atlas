"""单轴基形的固定叶对距离与尺度上界。"""
from fractions import Fraction
from itertools import combinations, product
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from tree_scale import EXAMPLE, analyze, screen


class TestTreeScale(unittest.TestCase):
    def test_four_leaf_example(self):
        result = analyze(json.loads(json.dumps(EXAMPLE)))
        self.assertEqual(result["status"], "feasible")
        self.assertEqual(result["scale_bound"], 1)
        self.assertEqual(result["tight_paths"], [
            ["A", "X", "B"], ["A", "X", "Y", "C"],
            ["B", "X", "Y", "D"], ["C", "Y", "D"]])
        self.assertEqual([r["squared_margin"] for r in result["checks"]], [0, 0, 4, 4, 0, 0])
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_river_width_cannot_be_ignored(self):
        points = {"A": [0, 0], "B": [0, 2], "C": [3, 0], "D": [3, 2]}
        result = screen(EXAMPLE["edges"], points, scale=1)
        self.assertEqual(result["status"], "infeasible")
        self.assertEqual(result["scale_bound"], "3/4")
        self.assertEqual(result["limiting_pairs"], [["A", "C"], ["B", "D"]])
        self.assertEqual(result["violations"], [["A", "C"], ["A", "D"], ["B", "C"], ["B", "D"]])
        self.assertEqual(result["checks"][1]["squared_margin"], -7)
        self.assertEqual(screen(EXAMPLE["edges"], points, scale="3/4")["violations"], [])

    def test_star_at_and_below_bound(self):
        edges = [[u, "O", 1] for u in "ABCD"]
        points = {"A": [0, 0], "B": [1, 0], "C": [1, 1], "D": [0, 1]}
        result = screen(edges, points)
        self.assertEqual(result["status"], "bound")
        self.assertEqual(result["checked_scale"], "1/2")
        self.assertEqual(result["scale_bound_squared"], "1/4")
        self.assertEqual(len(result["tight_paths"]), 4)
        smaller = screen(edges, points, scale="1/3")
        self.assertEqual(smaller["limiting_pairs"], result["limiting_pairs"])
        self.assertEqual(smaller["tight_paths"], [])
        self.assertEqual(smaller["checks"][0]["squared_margin"], "5/9")

    def test_irrational_bound_and_close_comparisons(self):
        edges = [["B", "O", "1/3"], ["O", "A", "2/3"]]
        points = {"A": ["-1/2", -1], "B": ["1/2", 0]}
        self.assertEqual(screen(edges, points)["scale_bound"], "sqrt(2)")
        # 两个近似值转为二进制双精度会相同。
        for n, status in [(1414213562373095048, "feasible"), (1414213562373095049, "infeasible")]:
            result = screen(edges, points, scale=f"{n}/1000000000000000000")
            self.assertEqual(result["status"], status)
            self.assertEqual(result["tight_paths"], [])

    def test_coincident_and_deep(self):
        edges = [[str(i), str(i+1), 1] for i in range(1200)]
        points = {"0": [0, 0], "1200": [0, 0]}
        result = screen(edges, points)
        self.assertEqual(result["status"], "infeasible")
        self.assertEqual(result["scale_bound"], 0)
        self.assertEqual(result["tight_paths"], [])
        self.assertEqual(result["limiting_pairs"], [["0", "1200"]])
        points["1200"] = [1, 0]
        self.assertEqual(screen(edges, points)["scale_bound"], "1/1200")

    def test_independent_two_bank_distances(self):
        points = list(EXAMPLE["points"].values())
        for a, b, c, d, width in product((1, 2, 3), repeat=5):
            radii = [a, b, c, d]
            edges = [[u, v, r] for u, v, r in zip("ABCD", "XXYY", radii)]
            result = screen(edges + [["Y", "X", width]], EXAMPLE["points"])
            expected = []
            for i, j in combinations(range(4), 2):
                length = radii[i] + radii[j] + (width if i < 2 <= j else 0)
                d2 = sum((x-y)**2 for x, y in zip(points[i], points[j]))
                expected.append(Fraction(d2, length**2))
            self.assertEqual(Fraction(result["scale_bound_squared"]), min(expected))
            self.assertEqual(len(result["tight_paths"]), expected.count(min(expected)))

    def test_invalid_input(self):
        base = {"edges": [["A", "B", 1]], "points": {"A": [1, 0], "B": [2, 0]}}
        cycle = [["X", "Y", 1], ["Y", "Z", 1], ["Z", "X", 1]]
        for edges in (None, [], [["A", "B"]], [["A", "A", 1]], [[" A", "B", 1]],
                      [["A", [], 1]], base["edges"] + [["B", "A", 2]],
                      cycle, base["edges"] + cycle, base["edges"] + [["X", "Y", 1]]):
            with self.assertRaises(ValueError):
                analyze(dict(base, edges=edges))
        for bad in (True, None, 1.0, float("inf"), float("nan"), [], "0/0", "1/0", "0.1"):
            with self.assertRaises(ValueError):
                screen(base["edges"], {"A": [bad, 1], "B": [0, 1]})
        for bad in (True, None, 0, -1, "-1/2", 1.0, "1/0", {}, "0.1"):
            with self.assertRaises(ValueError):
                analyze(dict(base, scale=bad))
            with self.assertRaises(ValueError):
                screen([["A", "B", bad]], base["points"])
        for points in (None, [], {}, {"A": [0, 0]}, dict(base["points"], C=[1, 1]),
                       dict(base["points"], A=[0, 1, 2]), dict(base["points"], A="12")):
            with self.assertRaises(ValueError):
                screen(base["edges"], points)
        for data in ([], None, {}, {"points": {}}, {"edges": []}, dict(base, extra=1)):
            with self.assertRaises(ValueError):
                analyze(data)


if __name__ == "__main__":
    unittest.main()
