"""双色格图所需边长、闭路与未证最短的连接。"""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from boundary_route import analyze, checker


class BoundaryRoute(unittest.TestCase):
    def test_checkerboards_allow_corner_contacts(self):
        for n, side, inner, dark, light in [
            (3, 5, 12, 16, 20),
            (4, 8, 24, 32, 32),
            (8, 28, 112, 128, 128),
        ]:
            with self.subTest(n=n):
                report = analyze(checker(n), side)
                self.assertEqual((report["I"], report["PE"]), (inner, 4 * side))
                for color, length in (("#", dark), (".", light)):
                    eu = F(length, 4 * side)
                    self.assertEqual(report["colors"][color], dict(
                        O=length - inner, L=length, components=1, even=True,
                        C=0, SE=(length, length), EU=(eu, eu)))

    def test_connected_ink_with_a_hole_has_two_contours(self):
        report = analyze(["###", "#.#", "###"], 5)
        ring, core = (report["colors"][k] for k in "#.")
        self.assertEqual((ring["O"], ring["L"], ring["components"]), (12, 16, 2))
        self.assertEqual((ring["C"], ring["SE"], ring["EU"]), (1, (16, 18), (F(4, 5), F(9, 10))))
        self.assertEqual((core["O"], core["SE"], core["EU"]), (0, (4, 4), (F(1, 5),) * 2))

    def test_trial_route_above_perimeter_is_inconclusive(self):
        # 两个格子的斜向间隔为 √2，斜接往返只需 8+2√2 < 11，直角试走却要 12。
        dark = analyze(["#..", "...", "..#"], "2.75")["colors"]["#"]
        self.assertEqual((dark["components"], dark["C"], dark["SE"]), (2, 2, (8, 12)))
        self.assertEqual(dark["EU"], (F(8, 11), F(12, 11)))

    def test_multiple_gaps_and_empty_color(self):
        dark = analyze(["#.#..#"], "7/2")["colors"]["#"]
        self.assertEqual((dark["components"], dark["C"], dark["SE"]), (3, 3, (12, 18)))
        colors = analyze(["...", "..."], F(5, 2))["colors"]
        self.assertEqual(colors["#"], dict(O=0, L=0, components=0, even=None,
                                           C=None, SE=None, EU=None))
        self.assertEqual(colors["."]["EU"], (1, 1))

    def test_independent_edge_counts_for_all_three_by_three_masks(self):
        for pixels in product("#.", repeat=9):
            rows = ["".join(pixels[i:i + 3]) for i in range(0, 9, 3)]
            report = analyze(rows, 5)
            lines = [*rows, *zip(*rows)]
            inner = sum(a != b for line in lines for a, b in zip(line, line[1:]))
            self.assertEqual(report["I"], inner, rows)
            for color, r in report["colors"].items():
                outer = sum(line[i] == color for line in lines for i in (0, -1))
                self.assertEqual((r["O"], r["L"]), (outer, inner + outer), rows)
                if color in pixels:
                    self.assertTrue(r["even"])
                    self.assertEqual(r["C"] == 0, r["components"] == 1, rows)

    def test_invalid_inputs(self):
        for rows in ([], [""], ["#", ""], ["##", "#"], ["# "], ["#?"], [1], "#."):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                analyze(rows, 5)
        for side in (0, -1, "1/0", "nan", True, 0.1):
            with self.subTest(side=side), self.assertRaises(ValueError):
                analyze(["#."], side)
        with self.assertRaises(ValueError):
            checker(0)


if __name__ == "__main__":
    unittest.main()
