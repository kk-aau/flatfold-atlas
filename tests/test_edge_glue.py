"""整边粘合差分。枚举任意完美匹配，直接检查交叉和反向粘合诱导的顶点置换。"""
from fractions import Fraction
from itertools import combinations, product
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from edge_glue import EXAMPLE, analyze


def all_matchings(indices):
    if not indices:
        yield ()
        return
    for pos in range(1, len(indices)):
        rest = indices[1:pos] + indices[pos + 1:]
        for tail in all_matchings(rest):
            yield ((indices[0], indices[pos]),) + tail


def classes(pairs, angles):
    # 从每条边的起点走到其配对边的终点，顶点类正好是这个置换的循环。
    successor = {}
    for i, j in pairs:
        successor[i] = (j + 1) % len(angles)
        successor[j] = (i + 1) % len(angles)
    groups = {}
    while successor:
        vertex = next(iter(successor))
        group = []
        while vertex in successor:
            group.append(vertex)
            vertex = successor.pop(vertex)
        groups[tuple(sorted(group))] = sum(Fraction(angles[v]) for v in group)
    return groups


def instance(lengths, angles):
    return {"lengths": list(lengths), "angles_deg": list(angles)}


class TestEdgeGlue(unittest.TestCase):
    def compare(self, lengths, angles, matchings):
        valid = {}
        noncrossing = False
        for pairs in matchings:
            if any(lengths[i] != lengths[j] for i, j in pairs):
                continue
            if any(i < k < j < m for (i, j), (k, m) in combinations(pairs, 2)):
                continue
            noncrossing = True
            groups = classes(pairs, angles)
            if max(groups.values()) <= 360:
                valid[pairs] = groups

        result = analyze(instance(lengths, angles))
        if not valid:
            self.assertEqual(result["status"], "infeasible")
            if any(lengths.count(x) % 2 for x in lengths):
                self.assertEqual(result["reason"], "odd_multiplicity")
            else:
                reason = "angle_exceeded" if noncrossing else "crossing_required"
                self.assertEqual(result["reason"], reason)
            return

        self.assertEqual(result["status"], "feasible")
        witness = tuple(sorted(map(tuple, result["pairs"])))
        self.assertIn(witness, valid)
        got = {tuple(row["vertices"]): Fraction(row["angle_deg"])
               for row in result["vertex_classes"]}
        self.assertEqual(got, valid[witness])
        self.assertEqual(sum(360 - a for a in got.values()), 720)
        minimum = min(a for g in valid.values() for vs, a in g.items() if 0 in vs)
        self.assertEqual(Fraction(result["min_root_angle_deg"]), minimum)
        self.assertEqual(next(a for vs, a in got.items() if 0 in vs), minimum)

    def test_latin_cross_numbered_unit_edges(self):
        # 从顶部短边的左端出发，顺时针。长臂的两侧各有一个平角。
        angles = [90,90,270,90,90,270,180,90,90,180,270,90,90,270]

        def noncrossing(start, stop):
            if start == stop:
                yield ()
                return
            for mate in range(start+1, stop, 2):
                for left in noncrossing(start+1, mate):
                    for right in noncrossing(mate+1, stop):
                        yield ((start,mate),)+left+right

        candidates = list(noncrossing(0,14))
        legal = [p for p in candidates if max(classes(p,angles).values()) <= 360]
        self.assertEqual((len(candidates),len(legal)),(429,17))
        self.compare([1]*14, angles, candidates)

    def test_binary_length_sequences(self):
        # 抽象角序和边长不必共同实现为简单多边形，比较的是组合判定器。
        for angles in ([90] * 4, [90, 90, 90, 270, 90, 90],
                       [135] * 8, [90, 180, 90, 90, 270, 90, 180, 90]):
            n = len(angles)
            matchings = list(all_matchings(list(range(n))))
            for lengths in product((1, 2), repeat=n):
                with self.subTest(lengths=lengths, angles=angles):
                    self.compare(lengths, angles, matchings)

    def test_all_cuts_and_orientations(self):
        for lengths, angles in [
            ([1, 2, 3, 3, 2, 1], [90, 180, 90, 90, 90, 180]),
            ([3, 2, 2, 1, 1, 3], [90, 90, 90, 270, 90, 90]),
            ([1, 2, 1, 2], [90] * 4),
        ]:
            n = len(angles)
            matchings = list(all_matchings(list(range(n))))
            for direction in (1, -1):
                for cut in range(n):
                    order = [(cut + direction * i) % n for i in range(n)]
                    edges = [lengths[i if direction > 0 else i - 1] for i in order]
                    self.compare(edges, [angles[i] for i in order], matchings)

    def test_octagon_and_overfull_class(self):
        self.assertEqual(analyze(EXAMPLE)["pairs"], [[0, 7], [1, 6], [2, 5], [3, 4]])
        self.assertEqual(classes([(0, 1), (2, 3), (4, 5), (6, 7)], [135] * 8)[0, 2, 4, 6], 540)
        result = analyze(instance([3, 2, 2, 1, 1, 3], [90, 90, 90, 270, 90, 90]))
        self.assertEqual(result["reason"], "angle_exceeded")

    def test_exact_limits(self):
        lengths = [1, 2, 3, 3, 2, 1]
        angles = [90, 180, 90, 90, 90, 180]
        result = analyze(instance(lengths, angles))
        self.assertIn({"vertices": [1, 5], "angle_deg": 360}, result["vertex_classes"])
        angles[:2] = ["89999999999999999/1000000000000000", "180000000000000001/1000000000000000"]
        self.assertEqual(analyze(instance(lengths, angles))["reason"], "angle_exceeded")
        result = analyze(instance(["1/2", "2/4"] * 2, ["181/2", "179/2"] * 2))
        self.assertEqual(result["min_root_angle_deg"], "181/2")
        json.dumps(result, allow_nan=False)
        self.assertEqual(analyze(instance([1] * 3, [60] * 3))["count"], 3)

    def test_invalid(self):
        for data in (None, [], {}, {"lengths": [1] * 3}, dict(EXAMPLE, more=1),
                     instance([1, 1], [90, 90]), instance([1] * 4, [90] * 5),
                     instance([1] * 5, [90] * 5), instance([1, 1, 2], [60] * 3),
                     instance([1] * 6, [360, 90, 90, 90, 45, 45]),
                     dict(EXAMPLE, lengths="11111111")):
            with self.assertRaises(ValueError):
                analyze(data)
        for bad in (None, [], {}, True, False, 0, -1, 1.0, float("inf"), float("nan"),
                    "", "1/0", "2.5", " 1", "1e4"):
            for field in EXAMPLE:
                with self.assertRaises(ValueError):
                    analyze({**EXAMPLE, field: [bad] + EXAMPLE[field][1:]})


if __name__ == "__main__":
    unittest.main()
