"""无序射线、非网格方向和精确代数反例。"""
from itertools import combinations, permutations
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from vertex_fold import fold_vertex
from vertex_rays import EXAMPLE, analyze


def octants():
    a, b = [-1, 1, 1], [1, 1, 1]  # √2−1 与 √2+1
    out = [[1, 0], [1, a], [1, 1], [1, b], [0, 1], [-1, b], [-1, 1], [-1, a]]
    def neg(x):
        return -x if type(x) is int else [-x[0], -x[1], x[2]]
    return out + [[neg(x), neg(y)] for x,y in out]


class RayTest(unittest.TestCase):
    def test_order_and_crimps_keep_original_ids(self):
        for perm in permutations(range(4)):
            sample = {"rays": [EXAMPLE["rays"][i] for i in perm],
                      "marks": "".join(EXAMPLE["marks"][i] for i in perm)}
            got = analyze(sample)
            self.assertEqual(got["status"], "feasible")
            self.assertEqual(got["marks"], sample["marks"])
            self.assertEqual([perm[i] for i in got["order"]], [1,3,0,2])
            self.assertEqual([perm[i] for i in got["steps"][0]["pair"]], [1,3])
            self.assertEqual([perm[i] for i in got["remaining"]], [0,2])
            made = analyze({"rays": sample["rays"]})
            self.assertEqual(analyze(dict(sample, marks=made["marks"]))["status"], "feasible")
        bad = analyze(dict(EXAMPLE, marks="MVVV"))
        self.assertEqual(bad["reason"], "no_crimp")

    def test_four_ray_degree_equivalence(self):
        rays = octants()
        for a,b,c in combinations(range(1,16), 3):
            case = [rays[i] for i in (0,a,b,c)]
            angles = [f"{x*45}/2" for x in [a,b-a,c-b,16-c]]
            direct = fold_vertex(angles)
            result = analyze({"rays": case})
            self.assertEqual(result["status"], direct["status"])
            if direct["status"] == "feasible":
                self.assertEqual(result["marks"], direct["marks"])
                self.assertEqual(result["steps"][0]["pair"], direct["steps"][0]["pair"])
                self.assertEqual(result["remaining"], direct["remaining"])

    def test_algebraic_tiny_error_is_not_rounded(self):
        case = {"rays": [[1,0], [1,[-1,1,1]], [0,1], [-1,[-1,-1,1]]]}
        self.assertEqual(analyze(case)["status"], "feasible")
        d = 10**40
        case["rays"][-1][-1] = [-d+1,-d,d]
        self.assertEqual(analyze(case)["reason"], "angle_sum")
        self.assertEqual(analyze({"rays": [[3,2], [-12,-8]]})["status"], "feasible")
        self.assertEqual(analyze({"rays": [[1,0], [1,"1/300"]]})["reason"], "angle_sum")

    def test_invalid_vectors(self):
        for rays in ([], [[1,2]], [[1,0],[0,0]], [[1,2],[2,4]],
                     [[[0,0,0],1],[2,0]], [[False,0],[1,0]], [[1,0.1],[2,3]]):
            with self.assertRaises(ValueError):
                analyze({"rays": rays})
        for marks in (None, "FVVV", "M", 3):
            with self.assertRaises(ValueError):
                analyze(dict(EXAMPLE, marks=marks))


if __name__ == "__main__":
    unittest.main()
