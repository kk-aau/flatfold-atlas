"""按输出坐标独立核对定角开链和指定的逆时针分支。"""
from itertools import product
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from cone_chain import EXAMPLE, analyze, canonical_chain


class ConeChain(unittest.TestCase):
    def test_three_bars(self):
        result = analyze(EXAMPLE)
        self.assertEqual(result["status"], "feasible")
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        expected = [(1, 0, 1), (0, 1, 1), (-1, 0, 1)]
        for u, v in zip(result["directions"], expected):
            self.assertLess(math.dist(u, [x / math.sqrt(2) for x in v]), 1e-14)
        self.assertAlmostEqual(result["span"] ** 2, 5)
        # 同样两个 60° 行进转角，在平面分别左、右转后首末杆同向。
        self.assertGreater(math.hypot(2.5, math.sqrt(3)/2), result["span"])
        self.assertTrue(result["checks"]["strictly_increasing_z"])
        self.assertLess(result["checks"]["max_turn_error_deg"], 1e-10)

    def test_lengths_tilt_and_dot_products(self):
        lengths = [2, 1.25, 7, 3]
        for alpha in [12, 90, 120, 179.9]:
            for turns in product([0, alpha/4, alpha/2, alpha], repeat=3):
                result = canonical_chain(lengths, list(turns), alpha)
                self.assertEqual(result["status"], "feasible")
                points = result["vertices"]
                self.assertEqual(len(points), 5)
                self.assertEqual(points[0], [0, 0, 0])
                self.assertAlmostEqual(math.dist(points[0], points[-1]), result["span"])
                vectors = []
                for a, b, length in zip(points, points[1:], lengths):
                    self.assertGreater(b[2], a[2])
                    self.assertAlmostEqual(math.dist(a, b), length, places=12)
                    vectors.append([(y-x)/length for x, y in zip(a, b)])
                    self.assertAlmostEqual(vectors[-1][2], math.cos(math.radians(alpha/2)), places=12)
                for u, v, t in zip(vectors, vectors[1:], turns):
                    dot = sum(x*y for x, y in zip(u, v))
                    self.assertAlmostEqual(dot, math.cos(math.radians(t)), places=12)
                    if 0 < t < alpha:
                        self.assertGreater(u[0]*v[1] - u[1]*v[0], 0)

    def test_straight_or_single(self):
        straight = canonical_chain([2, 3], [0], 0)
        self.assertEqual(straight["vertices"], [[0, 0, 0], [0, 0, 2], [0, 0, 5]])
        self.assertAlmostEqual(canonical_chain([3], [], 75)["span"], 3)

    def test_boundary(self):
        for alpha in [1e-10, 90, math.nextafter(180., 0)]:
            def second(t):
                return canonical_chain([1, 1], [t], alpha)["directions"][1]
            self.assertGreater(second(math.nextafter(alpha, 0))[1], 0)
            self.assertEqual(second(alpha)[1], 0)
            self.assertLess(second(alpha)[0], 0)
            self.assertGreater(second(1e-14)[1], 0)
            result = canonical_chain([1, 1], [math.nextafter(alpha, 180)], alpha)
            self.assertEqual(result["status"], "infeasible")
            self.assertEqual(result["turn_index"], 0)

    def test_lost_precision(self):
        for lengths in [[1e25, 1], [1e308] * 4, [1e-322, 1e-322]]:
            result = canonical_chain(lengths, [45] * (len(lengths)-1), 90)
            self.assertEqual(result["status"], "unknown")
            json.dumps(result, allow_nan=False)

    def test_subnormal_length(self):
        # 先求模长会舍入为 5e-315，逐分量缩放后可见实际误差超限。
        result = canonical_chain([5e-315], [], 23)
        self.assertEqual(result["status"], "unknown")
        self.assertGreater(result["max_relative_length_error"], 1e-10)
        self.assertEqual(canonical_chain([5e-315], [], 0)["status"], "feasible")

    def test_unresolved_azimuth(self):
        # 前例的末两杆方向被舍入为同向。后例方向仍正确，顶点差却给出顺时针。
        for lengths, turns, source in [
            ([1, 1, 1], [45, 1e-15], "directions"),
            ([1000000, 1000000, 1], [30, 1e-9], "vertices"),
        ]:
            result = canonical_chain(lengths, turns, 90)
            self.assertEqual(result["status"], "unknown")
            self.assertEqual(result["bar_index"], 2)
            self.assertEqual(result["source"], source)
        for t in [0, 90]:
            self.assertEqual(canonical_chain([1, 1, 1], [45, t], 90)["status"], "feasible")

    def test_azimuth_across_scales(self):
        # 直接相乘会下溢或上溢，缩放后的方向仍可判别。
        for scale in [1e-190, 1e190]:
            result = canonical_chain([scale] * 3, [30, 20], 90)
            self.assertEqual(result["status"], "feasible")
            points = result["vertices"]
            u, v = [[(y-x)/scale for x, y in zip(a, b)] for a, b in zip(points[1:], points[2:])]
            self.assertGreater(u[0]*v[1] - u[1]*v[0], 0)

    def test_validation(self):
        for bad in [None, [], {}, {"alpha_deg": 90}, dict(EXAMPLE, angles=[60, 60])]:
            with self.assertRaises(ValueError):
                analyze(bad)
        for key, cases in {
            "lengths": [[], [0, 1, 1], [-1, 1, 1], [1, True, 1], [1, 1, math.inf], [1, 1, 10**400]],
            "turns_deg": [[1], [-1, 30], [181, 30], [False, 30], [math.nan, 0], ["60", 60], None],
            "alpha_deg": [180, -1, True, math.nan, None, "90"],
        }.items():
            for value in cases:
                with self.assertRaises(ValueError):
                    analyze({**EXAMPLE, key: value})


if __name__ == "__main__":
    unittest.main()
