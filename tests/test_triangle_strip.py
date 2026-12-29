"""独立检查三角形等距性、方向、铰点与竖带。"""
import copy
from itertools import combinations, permutations
import json
from math import dist, isclose, sqrt
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import triangle_strip as strip


class TriangleStripTests(unittest.TestCase):
    def check_layout(self, case):
        out = json.loads(json.dumps(strip.analyze(case), allow_nan=False))
        self.assertEqual(out["status"], "feasible")
        self.assertEqual(len(out["placements"]), len(case["faces"]))
        last = [0, 0]
        for t, row in enumerate(out["placements"]):
            face, xy = row["vertices"], row["xy"]
            self.assertEqual(face, case["faces"][t])
            start, end = case["hinges"][t:t + 2]
            a, b = xy[face.index(start)], xy[face.index(end)]
            c = xy[3 - face.index(start) - face.index(end)]
            self.assertEqual(a, last)
            self.assertEqual(row["slab"], [a[0], b[0]])
            self.assertLess(a[0], c[0])
            self.assertLess(c[0], b[0])
            self.assertGreater(sum(x * v - y * u for (x, y), (u, v)
                                   in zip(xy, xy[1:] + xy[:1])), 0)
            for i, j in combinations(range(3), 2):
                old = dist(case["vertices"][face[i]], case["vertices"][face[j]])
                self.assertTrue(isclose(dist(xy[i], xy[j]), old, rel_tol=1e-11))
            last = b
        return out["placements"]

    def test_tetrahedron(self):
        rows = self.check_layout(strip.EXAMPLE)
        self.assertAlmostEqual(rows[0]["slab"][1], sqrt(2))
        # 顶点 1 在路径中出现两次，非相邻副本不能被焊接到旧落点。
        self.assertNotEqual(rows[0]["xy"][2], rows[3]["xy"][0])

    def test_obtuse(self):
        rows = self.check_layout({"vertices": [[0, 0, 0], [-1, 4, 0], [2, 0, 0]],
                                  "faces": [[0, 1, 2]], "hinges": [0, 1]})
        self.assertAlmostEqual(rows[0]["xy"][2][0], 2 / sqrt(5))
        self.assertAlmostEqual(rows[0]["xy"][1][0], 7 / sqrt(5))

    def test_all_local_orders(self):
        vertices = [[1, -2, 7], [3, 2, -1], [-5, 7, 0.5]]
        for face in permutations(range(3)):
            for pair in permutations(range(3), 2):
                self.check_layout({"vertices": vertices, "faces": [list(face)], "hinges": list(pair)})

    def test_rational_and_large_offset(self):
        m = 10**40
        out = strip.unfold([[m, 0, 0], [m + 1, 0, 0], [m, "1/2", 0]], [[0, 1, 2]], [1, 2])
        self.assertEqual(out["status"], "feasible")
        self.assertAlmostEqual(out["placements"][0]["slab"][1], 1.5 / sqrt(2))

    def test_conflicts(self):
        for path, index in [([2, 2, 0, 3, 1], 0), ([2, 1, 1, 3, 1], 1), ([2, 0, 3, 0, 1], 3)]:
            out = strip.analyze(dict(strip.EXAMPLE, hinges=path))
            self.assertEqual(out["status"], "conflict")
            self.assertEqual(out["face_index"], index)
            self.assertNotIn("placements", out)

    def test_uncertain(self):
        cases = [
            ([[0, 0, 0], [10**400, 0, 0], [0, 1, 0]], [[0, 1, 2]], [0, 1]),
            ([[0, 0, 0], [1, 0, 0], [2, 1e-320, 0]], [[0, 1, 2]], [0, 2]),
            ([[10**18, 0, 0], [0, 0, 0], [0, 10**18, 0], [0, 1, 0], [0, 0, 1]],
             [[0, 1, 2], [1, 3, 4]], [0, 1, 3]),
        ]
        for args in cases:
            out = strip.unfold(*args)
            self.assertEqual(out["status"], "unknown")
            self.assertNotIn("placements", out)

    def test_invalid(self):
        for value in (True, float("nan"), float("inf"), "", "1/0", [], None):
            case = copy.deepcopy(strip.EXAMPLE)
            case["vertices"][0][0] = value
            with self.assertRaises(ValueError):
                strip.analyze(case)
        for delta in ({"vertices": [[0, 0]]}, {"hinges": [1]}, {"faces": []},
                      {"faces": [[0, 1, 2]] * 4}, {"extra": False},
                      {"hinges": [2, True, 0, 3, 1]}, {"hinges": [-1, 1, 0, 3, 1]},
                      {"faces": [[0, 0, 1]], "hinges": [0, 1]},
                      {"faces": [[0, 1, 2]], "hinges": [0, 1],
                       "vertices": [[0, 0, 0], [1, 1, 1], [2, 2, 2]]}):
            with self.assertRaises(ValueError):
                strip.analyze(dict(strip.EXAMPLE, **delta))
        with self.assertRaises(ValueError):
            strip.analyze({})


if __name__ == "__main__":
    unittest.main()
