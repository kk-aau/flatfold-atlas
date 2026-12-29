"""从折后圆周的全部层序独立核对小度数单内点。"""
from itertools import combinations, permutations, product
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from vertex_fold import EXAMPLE, analyze, fold_vertex


def layer_assignments(angles):
    """按扇面编号枚举从顶到底的排列，独立排除穿过折口和同侧交错。"""
    n = len(angles)
    x = [0]
    for i, angle in enumerate(angles):
        x.append(x[-1] + (-1 if i % 2 else 1) * angle)
    spans = [sorted((x[i], x[i+1])) for i in range(n)]
    through = [[j for j, (a, b) in enumerate(spans) if a < x[i] < b] for i in range(n)]
    same_side = [[j for j in range(i % 2, i, 2) if x[i] == x[j]] for i in range(n)]
    result = set()
    # 任意全序反转后合法性不变，保留全部排列以分别统计山谷串。
    for rank in permutations(range(n)):
        for i in range(n):
            top, bottom = sorted((rank[i-1], rank[i]))
            if any(top < rank[j] < bottom for j in through[i]):
                break
            if any((top < rank[j-1] < bottom) != (top < rank[j] < bottom)
                   for j in same_side[i]):
                break
        else:
            result.add("".join("M" if (rank[i] < rank[i-1]) == (i % 2 == 0) else "V"
                               for i in range(n)))
    return result


def grid_angles(n):
    """奇偶两组各把 180° 分成 n/2 段，每段为 30° 的正整数倍。"""
    splits = []
    for cuts in combinations(range(30, 180, 30), n // 2 - 1):
        splits.append([b - a for a, b in zip((0,) + cuts, cuts + (180,))])
    for even, odd in product(splits, repeat=2):
        yield [angle for pair in zip(even, odd) for angle in pair]


class VertexFold(unittest.TestCase):
    def test_new_minimum(self):
        expected = layer_assignments(EXAMPLE["angles"])
        self.assertIn(EXAMPLE["marks"], expected)
        self.assertNotIn("MMVMVM", expected)
        result = analyze(EXAMPLE)
        self.assertEqual(result["status"], "feasible")
        self.assertEqual([row["pair"] for row in result["steps"]], [[1, 2], [0, 3]])
        self.assertEqual([row["merged"] for row in result["steps"]], [30, 145])
        self.assertEqual(result["remaining"], [4, 5])
        self.assertEqual(result["final_angle"], 145)
        bad = analyze(dict(EXAMPLE, marks="MMVMVM"))
        self.assertEqual(bad["reason"], "no_crimp")
        self.assertEqual(bad["steps"], result["steps"][:1])
        self.assertEqual(bad["remaining"], [0, 3, 4, 5])
        self.assertEqual(bad["angles"], [30, 70, 145, 105])

    def test_equal_run_and_wrap(self):
        angles = [30, 30, 150, 150]
        self.assertEqual(fold_vertex(angles, "MMVM")["steps"][0]["pair"], [1, 2])
        self.assertEqual(fold_vertex(angles, "MMMV")["reason"], "no_crimp")
        result = fold_vertex([30, 150, 150, 30], "MMMV")
        self.assertEqual(result["steps"][0]["pair"], [3, 0])

    def test_exact_angles(self):
        result = analyze({"angles": ["1/2", 1, "359/2", 179]})
        self.assertEqual(result["final_angle"], "359/2")
        self.assertEqual(result["marks"], "MVMM")
        self.assertEqual(result["steps"][0]["at"], 3)
        self.assertEqual(json.loads(json.dumps(result)), result)
        off = ["1/2", 1, "179500000000001/1000000000000", "178999999999999/1000000000000"]
        self.assertEqual(fold_vertex(off)["reason"], "angle_sum")

    def test_early_failures(self):
        self.assertEqual(fold_vertex([120] * 3)["reason"], "odd_degree")
        self.assertEqual(fold_vertex([90, 270])["reason"], "angle_sum")
        self.assertEqual(fold_vertex([180, 180], "MV")["reason"], "mark_count")
        self.assertEqual(fold_vertex([180, 180], "VV")["marks"], "VV")

    def test_reject_incomplete_ambiguous_or_nonplanar(self):
        for bad in (None, {}, [], {"a": 0}, {"angles": [180, 180], "mode": "free"},
                    *({"angles": a} for a in ([], None, [360], [0, 360], [-1, 361],
                                             [180, 179], [True, 359], [180.0, 180],
                                             [float("nan"), 180], [float("inf"), 180],
                                             ["1/0", 180], ["1.5", 180], ["1e2", 260])),
                    *({"angles": [180, 180], "marks": m}
                      for m in (None, ["M", "M"], "M", "VVV", "M?", "MF", "vv", ""))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                analyze(bad)

    def test_against_layer_permutations(self):
        counts = {}
        for n in (2, 4, 6):
            for angles in grid_angles(n):
                expected = layer_assignments(angles)
                if len(set(angles)) == 1:
                    counts[n] = len(expected)
                actual = set()
                for seq in product("MV", repeat=n):
                    marks = "".join(seq)
                    if fold_vertex(angles, marks)["status"] == "feasible":
                        actual.add(marks)
                self.assertEqual(actual, expected, angles)
                self.assertIn(analyze({"angles": angles})["marks"], expected, angles)
        self.assertEqual(counts, {2: 2, 4: 8, 6: 30})


if __name__ == "__main__":
    unittest.main()
