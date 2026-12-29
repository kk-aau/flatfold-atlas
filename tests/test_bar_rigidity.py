"""独立枚举 Laman 条件，对照卵石算法给出的秩、边集及冗余见证。"""
from itertools import combinations
import json
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from bar_rigidity import EXAMPLE, analyze, rigidity


def sparse(n, edges):
    for k in range(2, n + 1):
        for subset in combinations(range(n), k):
            if sum(u in subset and v in subset for u, v in edges) > 2 * k - 3:
                return False
    return True


class TestBarRigidity(unittest.TestCase):
    def compare(self, n, edges):
        result = rigidity(n, edges)
        keep, skip = [], []
        for edge in edges:
            if sparse(n, keep + [edge]):
                keep.append(edge)
            else:
                skip.append(edge)
        self.assertEqual(result["independent_edges"], keep)
        self.assertEqual(result["redundant_edges"], skip)
        self.assertEqual(result["rank"], len(keep))
        self.assertEqual(result["target_rank"], 2 * n - 3)
        self.assertEqual(result["generic_dof"], 2 * n - 3 - len(keep))
        self.assertEqual(result["generically_rigid"], len(keep) == 2 * n - 3)
        witness = result["first_witness"]
        if skip:
            self.assertEqual(witness["edge"], skip[0])
            vertices = set(witness["vertices"])
            self.assertTrue(vertices.issuperset(skip[0]))
            self.assertTrue(vertices.issubset(range(n)))
            prefix = edges[:edges.index(skip[0])]
            internal = sum(u in vertices and v in vertices for u, v in prefix)
            self.assertEqual(internal, 2 * len(vertices) - 3)
        else:
            self.assertIsNone(witness)
        return result

    def test_all_simple_graphs_through_five_vertices(self):
        for n in range(2, 6):
            possible = [list(e) for e in combinations(range(n), 2)]
            # 另枚举每张图的全部独立子图，直接取最大边数，不依赖贪心次序。
            independent_masks = []
            for mask in range(1 << len(possible)):
                edges = [e for i, e in enumerate(possible) if mask & (1 << i)]
                if sparse(n, edges):
                    independent_masks.append(mask)
                rank = max(s.bit_count() for s in independent_masks if s & mask == s)
                self.assertEqual(self.compare(n, edges)["rank"], rank, (n, mask))

    def test_reordered_and_reversed_edges(self):
        rng = random.Random(983)
        for n in range(6, 10):
            edges = [list(e) for e in combinations(range(n), 2)]
            for _ in range(10):
                rng.shuffle(edges)
                trial = [e[::-1] if rng.randrange(2) else e for e in edges]
                self.compare(n, trial)

    def test_local_excess_and_repair(self):
        result = analyze(EXAMPLE)
        self.assertEqual(result["status"], "generically_flexible")
        self.assertEqual(result["generic_dof"], 1)
        self.assertEqual(result["redundant_edges"], [[2, 3]])
        self.assertEqual(json.loads(json.dumps(result)), result)
        repaired = [[1, 4] if e == [2, 3] else e for e in EXAMPLE["edges"]]
        result = self.compare(5, repaired)
        self.assertEqual(result["status"], "generically_rigid")
        self.assertEqual(result["rank"], 7)

    def test_order_changes_basis_and_isolates_count(self):
        k4 = EXAMPLE["edges"][:6]
        for edges in (k4, k4[::-1]):
            self.assertEqual(rigidity(4, edges)["redundant_edges"], edges[-1:])
            self.assertEqual(rigidity(5, edges)["generic_dof"], 2)
        self.assertEqual(rigidity(2, [])["generic_dof"], 1)
        self.assertTrue(rigidity(2, [[1, 0]])["generically_rigid"])

    def test_invalid_input(self):
        for case in (None, [], {}, {"n": 3}, {"edges": []}, {**EXAMPLE, "dimension": 3},
                     {"n": True, "edges": []}, {"n": 1, "edges": []},
                     {"n": 2.0, "edges": []}, {"n": float("inf"), "edges": []}):
            with self.subTest(case=case), self.assertRaises(ValueError):
                analyze(case)
        for edges in (None, {}, [0], [[]], [[0, 1, 2]], [[True, 1]], [[0, "1"]],
                      [[0, 1.0]], [[0, float("nan")]], [[0, float("inf")]], [[0, 0]],
                      [[0, 3]], [[-1, 1]], [[0, 1], [1, 0]], [[1, 2], [1, 2]]):
            with self.subTest(edges=edges), self.assertRaises(ValueError):
                analyze({"n": 3, "edges": edges})


if __name__ == "__main__":
    unittest.main()
