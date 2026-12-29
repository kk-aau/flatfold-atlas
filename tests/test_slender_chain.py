"""用三角形对角判据、凹口及重心反例复核单片细长性。"""
from fractions import Fraction
from itertools import permutations, product
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from slender_chain import EXAMPLE, analyze, check_slender


class TestSlenderChain(unittest.TestCase):
    def test_grid_against_opposite_angle(self):
        count = 0
        for a, b, c in permutations(product(range(3), repeat=2), 3):
            x, y = a[0]-c[0], a[1]-c[1]
            u, v = b[0]-c[0], b[1]-c[1]
            if x*v == y*u:
                continue
            count += 1
            expected = "valid" if x*u + y*v <= 0 else "conflict"
            self.assertEqual(check_slender([a, b, c], [a, b])["status"], expected, (a, b, c))
        self.assertEqual(count, 456)

    def test_centroid_and_incenter(self):
        a, b, c = [0, 0], [5, 0], [0, 12]
        g, center = ["5/3", 4], [2, 2]
        result = analyze({"polygon": [a, b, g], "base": [a, b]})
        self.assertEqual(result["bad_segments"], 2)
        self.assertEqual(result["first_bad_edge"],
                         dict(edge=2, step=-1, p=a, q=g, dot_a=0, dot_b="94/9"))
        self.assertEqual(json.loads(json.dumps(result)), result)
        self.assertEqual(analyze(EXAMPLE)["status"], "valid")
        for p, q, dot in [(a, b, -2), (b, c, -26), (c, a, -16)]:
            self.assertEqual(sum((p[i]-2)*(q[i]-2) for i in (0, 1)), dot)
            self.assertEqual(check_slender([p, q, center], [p, q])["status"], "valid")

    def test_endpoint_samples_miss_reversal(self):
        a, b = (0, 0), (4, 0)
        # 两端到顶点的距离平方都为 13，均小于基杆长平方 16。
        result = check_slender([a, (2, 3), b], [a, b])
        self.assertEqual(result["first_bad_edge"]["dot_b"], 5)
        self.assertEqual(result["first_bad_edge"]["edge"], 0)

    def test_diagonal_right_angles_and_small_change(self):
        poly = [(0, 0), (2, 2), (4, 0), (2, -2)]
        base = [poly[0], poly[2]]
        self.assertEqual(check_slender(poly, base)["status"], "valid")
        eps = Fraction(1, 10**40)
        poly[1] = (2, 2 + eps)
        result = check_slender(poly, base)
        self.assertEqual(result["status"], "conflict")
        self.assertEqual(Fraction(result["first_bad_edge"]["dot_b"]), 4*eps + eps**2)

    def test_concave_subdivided_and_reversed(self):
        poly = [(0, 0), (2, 2), (4, 1), (6, 2), (8, 0), (1, 0)]
        for i, j in product((1, -1), repeat=2):
            result = check_slender(poly[::i], [(0, 0), (8, 0)][::j])
            self.assertEqual(result["status"], "valid")
            self.assertEqual(result["segments"], 6)
            self.assertIsNone(result["first_bad_edge"])

    def test_rod_exits_only_away_from_midpoint(self):
        poly = [[0, 0], [6, 0], [6, 4], [5, 4], [5, 1], [4, 1], [4, 4], [0, 4]]
        result = check_slender(poly, [[0, 3], [6, 3]])
        self.assertEqual(result["status"], "conflict")
        self.assertEqual(result["outside_point"], ["9/2", 3])
        self.assertEqual(result["segments"], 10)
        self.assertEqual(result["first_bad_edge"]["edge"], 7)
        self.assertIsNone(check_slender(poly, [[0, 1], [6, 1]])["outside_point"])
        result = check_slender(poly, [[4, 0], [2, 0]])
        self.assertIsNone(result["outside_point"])
        self.assertEqual(result["segments"], 10)

    def test_not_simple_or_degenerate(self):
        a, b = (0, 0), (4, 0)
        for poly in ([a, b], [a, b, (2, 0)], [a, b, (2, 0), (1, 2)],
                     [a, b, (1, 2), a], [a, b, (4, 4), (1, 0), (0, 3)],
                     [a, b, (0, 4), (3, 3)], [a, b, b, (0, 1)]):
            with self.subTest(poly=poly), self.assertRaises(ValueError):
                check_slender(poly, [a, b])

    def test_malformed_input(self):
        bad = [None, [], {}, {"base": EXAMPLE["base"]}, dict(EXAMPLE, extra=True)]
        for base in (None, 1, [[0, 0]], [[0, 0], [0, 0]], [[0, 0], [2, 1]],
                     [[0, 0], [4, 8]], ["00", [5, 0]], [[0, 0, 0], [5, 0]]):
            bad.append(dict(EXAMPLE, base=base))
        for x in (False, 0.0, float("inf"), float("nan"), {}, None, "1/0", "1e4", "0.0"):
            bad.append(dict(EXAMPLE, base=[[x, 0], [5, 0]]))
        for data in bad:
            with self.subTest(data=data), self.assertRaises(ValueError):
                analyze(data)


if __name__ == "__main__":
    unittest.main()
