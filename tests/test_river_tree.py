"""用叶对距离之和及四区交叉判据独立核对河流分割。"""
from collections import defaultdict
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from river_tree import EXAMPLE, analyze, reconstruct


class RiverTreeTests(unittest.TestCase):
    def check_tree(self, leaves, rivers, result):
        self.assertEqual(result["status"], "valid")
        graph = defaultdict(dict)
        for u, v, width in result["edges"]:
            self.assertGreater(Fraction(width), 0)
            graph[u][v] = graph[v][u] = Fraction(width)
        self.assertEqual(len(graph), len(result["edges"]) + 1)
        self.assertEqual({u for u in graph if len(graph[u]) == 1}, set(leaves))
        self.assertNotIn(2, [len(row) for row in graph.values()])
        # 独立计算叶对距离。只对隔开这两叶的河计宽度，每行恰计一次。
        for start in leaves:
            distances = {start: 0}
            stack = [start]
            while stack:
                u = stack.pop()
                for v, q in graph[u].items():
                    if v not in distances:
                        distances[v] = distances[u] + q
                        stack.append(v)
            self.assertEqual(distances.keys(), graph.keys())
            for end in leaves:
                if end <= start:
                    continue
                want = Fraction(leaves[start]) + Fraction(leaves[end])
                want += sum(Fraction(r["width"]) for r in rivers
                            if (start in r["side"]) != (end in r["side"]))
                self.assertEqual(distances[end], want)

    def test_first_conflict_is_deterministic(self):
        rivers = [{"side": list(s), "width": 1} for s in ("BC", "DE", "BD")]
        result = reconstruct(dict.fromkeys("ABCDE", 1), rivers)
        self.assertEqual(result["rivers"], [1, 3])

    def test_example(self):
        result = json.loads(json.dumps(analyze(EXAMPLE)))
        self.check_tree(**EXAMPLE, result=result)
        self.assertEqual(len(result["edges"]), 5)

    def test_two_leaves_and_unbranched_segments(self):
        for names in [["A", "B"], ["A", "B", "C"], ["A", "B", "C", "D", "N1", "N2"]]:
            leaves = {k: i + 1 for i, k in enumerate(names)}
            sides = [["A"], names[1:], ["B"], ["A"]]
            if len(names) == 6:
                sides += [names[:2], names[2:], names[:3], names[4:]]
            rivers = [{"side": side, "width": f"{i+1}/3"} for i, side in enumerate(sides)]
            for ref in leaves:
                self.check_tree(leaves, rivers, reconstruct(leaves, rivers, reference=ref))

    def test_all_five_leaf_internal_splits(self):
        # 五叶时所有内部边都有唯一的两叶岸。两条不同的两叶岸只有互斥才相容。
        leaves = dict.fromkeys("ABCDE", 1)
        pairs = list(combinations(leaves, 2))
        for mask in range(1 << len(pairs)):
            sides = [list(p) for i, p in enumerate(pairs) if mask >> i & 1]
            rivers = [{"side": s, "width": 1} for s in sides]
            conflict = any(set(a) & set(b) for a, b in combinations(sides, 2))
            for ref in leaves:
                out = reconstruct(leaves, rivers, reference=ref)
                if not conflict:
                    self.check_tree(leaves, rivers, out)
                    continue
                self.assertEqual(out["status"], "conflict")
                self.assertNotIn("edges", out)
                a, b = (set(sides[i - 1]) for i in out["rivers"])
                w = out["witness"]
                self.assertIn(w["both"], a & b)
                self.assertIn(w["first_only"], a - b)
                self.assertIn(w["second_only"], b - a)
                self.assertIn(w["neither"], set(leaves) - a - b)

    def test_bad_input(self):
        for bad in [None, [], {}, {"leaves": {"A": 1}}, {**EXAMPLE, "extra": 2},
                    *({**EXAMPLE, "leaves": x} for x in [
                        [], {"A": 1}, {1: 1, "B": 2}, {" A": 2, "B": 1}, {"": 2, "B": 1}]),
                    *({**EXAMPLE, "reference": x} for x in [[], None, "Z"]),
                    *({**EXAMPLE, "rivers": x} for x in [
                        {}, [1], [{}], [{"side": ["A"]}], [{"side": ["A"], "width": 1, "x": 0}]])]:
            with self.assertRaises(ValueError):
                analyze(bad)
        for side in [None, "A", [], ["A", "A"], list("ABCD"), ["Z"], [[]]]:
            with self.assertRaises(ValueError):
                reconstruct(EXAMPLE["leaves"], [{"side": side, "width": 1}])
        for bad in [True, False, None, 0, -1, "1/0", "0/1", "1e2", 1.0, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                reconstruct({"A": bad, "B": 1}, [])
            with self.assertRaises(ValueError):
                reconstruct(EXAMPLE["leaves"], EXAMPLE["rivers"] + [
                    {"side": ["A", "C"], "width": 1}, {"side": ["B"], "width": bad}])


if __name__ == "__main__":
    unittest.main()
