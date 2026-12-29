"""独立枚举折后区间的层序，核对一维纸带判定和每步消去记录。"""
from fractions import Fraction
from itertools import permutations, product
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from strip_crimp import EXAMPLE, analyze, strip_crimp


def marks_by_layer_order(lengths):
    # 固定最左段正面朝上，依次反射。只检查折后的几何，不做端折或夹褶。
    x = [0]
    for i, length in enumerate(lengths):
        x.append(x[-1] + (-1 if i % 2 else 1) * length)
    spans = [sorted(pair) for pair in zip(x, x[1:])]
    hinges = x[1:-1]
    valid = set()
    for rank in permutations(range(len(lengths))):
        for i, hinge in enumerate(hinges):
            lo, hi = sorted(rank[i:i + 2])
            # 严格横跨折口的面不能夹在折口两翼之间。
            if any(a < hinge < b and lo < r < hi for (a, b), r in zip(spans, rank)):
                break
            # 同位置、同侧的两折口不能交错。
            if any(hinges[j] == hinge and ((lo < rank[j] < hi) != (lo < rank[j + 1] < hi))
                   for j in range(i + 2, len(hinges), 2)):
                break
        else:
            valid.add("".join("M" if (rank[i] < rank[i + 1]) == (i % 2 == 0) else "V"
                              for i in range(len(hinges))))
    return valid


class StripCrimpTest(unittest.TestCase):
    def check_replay(self, lengths, marks, result):
        spans = list(map(Fraction, lengths))
        ids = list(range(1, len(lengths)))
        for step in result["steps"]:
            start = ids.index(step["creases"][0])
            count = len(step["creases"])
            self.assertEqual(ids[start:start + count], step["creases"])
            self.assertEqual("".join(marks[k - 1] for k in step["creases"]), step["marks"])
            local = spans[start:start + count + 1]
            self.assertEqual(local, list(map(Fraction, step["before"])))
            if step["op"] == "crimp":
                a, b, c = local
                self.assertIn(step["marks"], ("MV", "VM"))
                self.assertLessEqual(b, min(a, c))
                after = a - b + c
            else:
                self.assertEqual(count, 1)
                side = "left" if start == 0 and local[0] <= local[1] else "right"
                self.assertEqual(step["op"], side)
                if side == "right":
                    self.assertEqual(start, len(ids) - 1)
                    self.assertLessEqual(local[1], local[0])
                after = max(local)
            self.assertEqual(after, Fraction(step["after"]))
            del ids[start:start + count]
            spans[start:start + count + 1] = [after]
        rest = result["remaining"]
        self.assertEqual(ids, rest["creases"])
        self.assertEqual("".join(marks[i - 1] for i in ids), rest["marks"])
        self.assertEqual(spans, list(map(Fraction, rest["lengths"])))
        self.assertEqual(result["status"], "infeasible" if ids else "feasible")
        stalled = result["blocked"]
        if ids:
            self.assertGreater(spans[0], spans[1])
            self.assertGreater(spans[-1], spans[-2])
            pairs = [ids[i:i + 2] for i in range(len(ids) - 1)]
            self.assertEqual([b["creases"] for b in stalled], [ids[:1], *pairs, ids[-1:]])
            self.assertTrue(all(b["reasons"] for b in stalled))
            for i, (left, right) in enumerate(pairs):
                if marks[left - 1] != marks[right - 1]:
                    self.assertGreater(spans[i + 1], min(spans[i], spans[i + 2]))
        else:
            self.assertFalse(stalled)

    def test_example_and_counterexample(self):
        good = analyze(EXAMPLE)
        self.assertEqual([s["op"] for s in good["steps"]], ["crimp", "right"])
        self.assertEqual(good["remaining"]["lengths"], [5])
        bad = analyze({**EXAMPLE, "marks": "MMV"})
        self.assertEqual(bad["status"], "infeasible")
        self.assertEqual(bad["blocked"][1]["reasons"], ["两折点同号"])
        self.assertEqual(bad["blocked"][2]["reasons"], ["中段长于左邻"])

    def test_nonconsecutive_ids_and_exact_lengths(self):
        lengths = [3, "3/2", "1/2", "3/2", "6/2"]
        result = json.loads(json.dumps(strip_crimp(lengths, "MMVV")))
        self.assertEqual([s["creases"] for s in result["steps"]], [[2, 3], [1, 4]])
        self.assertEqual(result["remaining"]["lengths"], ["7/2"])
        self.check_replay(lengths, "MMVV", result)
        self.assertEqual(strip_crimp([2, "20000000000000000/10000000000000001", 2],
                                     "MM")["status"], "infeasible")

    def test_small_geometry_oracle(self):
        for n in range(1, 7):
            for lengths in product(range(1, 4 if n <= 5 else 3), repeat=n):
                expected = marks_by_layer_order(lengths)
                for seq in product("MV", repeat=n - 1):
                    marks = "".join(seq)
                    result = strip_crimp(list(lengths), marks)
                    self.assertEqual(result["status"] == "feasible", marks in expected,
                                     (lengths, marks))
                    self.check_replay(lengths, marks, result)

    def test_invalid(self):
        cases = [None, [], {}, {"lengths": [1]}, {"marks": ""}, {**EXAMPLE, "extra": 1},
                 {"lengths": [], "marks": ""}, {"lengths": "12", "marks": "M"}]
        cases.extend({"lengths": [x], "marks": ""} for x in
                     (0, -1, True, 2.0, float("inf"), float("nan"), "1/0", "0/1",
                      "-2", "1.5", "1e4", " ", [1], {}, None))
        cases.extend({"lengths": [1, 2], "marks": x} for x in ("", "M ", "v", "F", ["M"], None))
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                analyze(case)


if __name__ == "__main__":
    unittest.main()
