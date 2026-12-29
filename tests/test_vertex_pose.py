import math
import sys
import unittest
from fractions import Fraction
from pathlib import Path
from itertools import combinations

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from vertex_pose import EXAMPLE, analyze, pose


class PoseTest(unittest.TestCase):
    def test_half_fold_is_not_linear(self):
        angles = EXAMPLE["angles"]
        good = analyze(EXAMPLE)
        self.assertEqual((good["status"], good["mode"], good["max_axis_gap"]),
                         ("closed", "exact_22_5", 0))
        self.assertEqual(pose(angles, [-180, 180, 180, 180])["status"], "closed")
        bad = pose(angles, [-90, 90, 90, 90])
        self.assertEqual(bad["status"], "open")
        self.assertAlmostEqual(bad["max_axis_gap"], 1)
        # 与山谷计数刻意冲突，坐标闭合仍可成立，不能把此项当层序。
        self.assertEqual(pose(angles, [180]*4)["status"], "closed")

    def test_angles_are_preserved(self):
        for k in range(4):
            a, f = EXAMPLE["angles"], EXAMPLE["folds"]
            a, f = a[k:]+a[:k], f[k:]+f[:k]
            for sign in (1, -1):
                result = pose(a, [v*sign for v in f])
                self.assertEqual(result["status"], "closed")
                rays, normals = result["rays"], result["normals"]
                dot = lambda p,q: sum(x*y for x,y in zip(p,q))
                for i, (x, n) in enumerate(zip(rays, normals)):
                    self.assertAlmostEqual(dot(x, n), 0)
                    self.assertAlmostEqual(dot(x, x), 1)
                    self.assertAlmostEqual(dot(n, n), 1)
                    self.assertAlmostEqual(dot(rays[(i+1)%4], x), math.cos(math.radians(a[i])))
                    self.assertAlmostEqual(dot(normals[i-1], n), math.cos(math.radians(f[i])))

    def test_exact_rotations_against_planar_reflections(self):
        for a, b, c in combinations(range(1, 16), 3):
            turns = [a, b-a, c-b, 16-c]
            result = pose([Fraction(v*45, 2) for v in turns], [180]*4)
            self.assertEqual(result["status"] == "closed", turns[0]+turns[2] == 8)
            self.assertEqual(result["mode"], "exact_22_5")
        self.assertEqual(pose(["45/2"]*16, [0]*16)["status"], "closed")

    def test_arbitrary_flat_folds_are_exact(self):
        # 误差远小于浮点阈值也不能算作精确闭合。
        tiny = Fraction(1, 10**16)
        tilted = [70+tiny, 40-tiny, 110, 140]
        fail = pose(tilted, [180]*4)
        self.assertEqual((fail["mode"], fail["status"]), ("exact_flat", "open"))
        self.assertAlmostEqual(fail["max_axis_gap"] / math.radians(float(2*tiny)), 1)
        good = pose([70, 40, 60, 50, 80, 60], [-180, -180, 180, 0, -180, 0])
        self.assertEqual((good["status"], good["max_axis_gap"]), ("closed", 0))
        odd = pose([160, 200], [180, 0])
        self.assertEqual((odd["status"], odd["max_axis_gap"]), ("open", 2))

    def test_numeric_is_not_a_proof(self):
        result = pose([180, 180], [33, 33])
        self.assertEqual(result["status"], "within_tolerance")
        self.assertEqual(pose([180, 180], [33, 34])["status"], "outside_tolerance")
        self.assertEqual(pose([180, 180], [0, math.degrees(1e-9)])["status"], "unknown")

    def test_bad_inputs(self):
        for obj in [None, EXAMPLE | {"x": 1}, {"angles": [], "folds": []},
                    {"angles": [180, 180], "folds": [0]}, {"angles": [179, 180], "folds": [0, 0]}]:
            with self.assertRaises(ValueError):
                analyze(obj)
        for value in (None, True, 181, "1/0", math.inf, -math.inf, math.nan, "turn"):
            with self.assertRaises(ValueError):
                pose([180, 180], [0, value])


if __name__ == "__main__":
    unittest.main()
