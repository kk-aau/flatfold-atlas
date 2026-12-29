"""材料投影、可见边和色界长度的独立对照。"""
from fractions import Fraction
from math import sqrt
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from edge_usage import classify, coord, corners, exact, trace, Z

FOLD = [(0, 1, "F")]
THROUGH = [(0, 1, "T")]
SHOW = [(0, 1, "B:a")]


class EdgeUsage(unittest.TestCase):
    def test_fractional_gap_in_7373(self):
        t = coord((-1, 1))
        stats, pieces = trace(1, FOLD, THROUGH, [(t, 1, "a")])
        self.assertEqual([p[2] for p in pieces], ["bare", "hidden"])
        self.assertEqual(stats, {"direct": Z, "hidden": coord([2, -1]),
                                 "bare": t, "material": coord([2, -1])})

    def test_7522_keeps_visible_length_and_changes_material(self):
        a = coord([2, -1])
        def compare(end):
            return trace(1, SHOW, THROUGH, [(0, 1, "a"), (0, end, "b"), (0, end, "c")])[0]
        fan, single = compare(a), compare(1)
        self.assertEqual(fan["direct"], single["direct"])
        self.assertEqual(single["material"] - fan["material"], coord([-2, 2]))

    def test_split_both_tops_and_projected_edges(self):
        left = [("1/3", 1, "F"), (0, "1/3", "B:a")]
        right = [(0, "1/2", "B:b"), ("1/2", 1, "T")]
        stats, parts = trace(1, left, right, [(0, "1/2", "b"), (0, "2/3", "a")])
        self.assertEqual([p[3] for p in parts], ["BB", "FB", "FT", "FT"])
        self.assertEqual(stats, {"direct": coord("1/2"), "hidden": coord("1/6"),
                                 "bare": coord("1/3"), "material": coord("7/6")})
        self.assertEqual(stats, trace(1, right, left, [(0, "2/3", "a"), (0, "1/2", "b")])[0])

    def test_preserve_subpixel_intervals(self):
        q = Fraction(1, 10**30)
        value = trace(1, FOLD, THROUGH, [(0, 1-q, "a")])[0]
        self.assertEqual(value["bare"], coord(q))
        self.assertNotEqual(exact(coord(1-q)), exact(coord(1)))
        self.assertEqual(exact(coord([-1, 1])), "-1+√2")
        with self.assertRaises(ValueError):
            trace(1, [(0, 1-q, "F")], THROUGH, [])

    def test_require_unique_covered_material_and_valid_tops(self):
        for top, other, edges in [
            (SHOW, THROUGH, [(0, 1, "b")]),
            (SHOW, SHOW, [(0, 1, "a"), (0, 1, "b")]),
            (THROUGH, THROUGH, []),
            (SHOW, THROUGH, [(0, 1, "a")] * 2),
            (FOLD * 2, THROUGH, []),
            ([(0, 1, "B")], THROUGH, []),
            (SHOW, THROUGH, [(0, 1.0, "a")]),
            (SHOW, THROUGH, [(0, 0, "a")]),
            (FOLD, THROUGH, [(0, 2, "a")]),
        ]:
            with self.subTest(top=top, edges=edges), self.assertRaises(ValueError):
                trace(1, top, other, edges)
        for count, ends in [(0, "BF"), (1, "BB"), (1, "FZ"), (-1, "FT"), (True, "TF")]:
            with self.assertRaises(ValueError):
                classify(count, ends)

    def test_boundary_side_and_array_schema(self):
        left = [(0, "1/2", "B:a"), ("1/2", 1, "T")]
        right = [(0, "1/2", "T"), ("1/2", 1, "B:a")]
        with self.assertRaisesRegex(ValueError, "换侧"):
            trace(1, left, right, [(0, 1, "a")])
        for edges in ({}, ["01a"], ["01F", "01T"], "01a", [(0, 1)]):
            with self.assertRaisesRegex(ValueError, "数组"):
                trace(1, FOLD, THROUGH, edges)
        with self.assertRaisesRegex(ValueError, "数组"):
            trace(1, ["01F"], ["01T"], [(0, 1, "a")])

    def test_four_corner_projection_not_just_final_perimeter(self):
        for case, direct, bare, material in [
            ("grid", 36, 4*(sqrt(5)+sqrt(10)), 36),
            ("high", 20, 4*(sqrt(2)+sqrt(17)), Fraction(580, 23)),
            ("control", 56, 0, 56),
        ]:
            with self.subTest(case=case):
                b = corners(case)
                self.assertEqual(b["direct"], (direct, direct))
                self.assertEqual(b["material"], (material, material))
                self.assertEqual(b["hidden"], (0, 0))
                lo, hi = b["bare"]
                self.assertLessEqual(float(lo), bare)
                self.assertGreaterEqual(float(hi), bare)
                self.assertLess(hi-lo, Fraction(1, 10**10))


if __name__ == "__main__":
    unittest.main()
