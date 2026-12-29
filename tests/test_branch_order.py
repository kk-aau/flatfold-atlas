"""四分支练习的精确几何、前川筛选和整纸层序。"""
from itertools import permutations
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import branch_order as bo
from branch_order import H, T, U, Z, q


class FourBranches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = {name: bo.solve(*case) for name, case in bo.CASES.items()}

    def test_exact_projection_and_contact_counts(self):
        for name, area, counts in [
            ("2d.42", q(2, -1), (12, 46, 15)),
            ("3b.247", q(-2, 2), (10, 44, 5)),
        ]:
            with self.subTest(name=name):
                r = self.results[name]
                self.assertEqual(r["area"], area)
                self.assertEqual((len(r["faces"]), r["triples"], r["pairs"]), counts)

    def test_local_repairs_have_no_stack(self):
        for name, original, local_count, one_edit in [
            ("2d.42", {1: -1, 5: 3, 6: 3, 7: 3, 8: -2}, 1920, [7, 8, 9, 11, 16]),
            ("3b.247", {1: -2, 3: -2, 6: 4, 7: 2, 8: 2}, 512, [7, 10]),
        ]:
            with self.subTest(name=name):
                r = self.results[name]
                self.assertEqual(r["original"], original)
                self.assertEqual(len(r["local"]), local_count)
                cost, options = bo.minimum(r["local"])
                self.assertEqual(cost, 1)
                self.assertEqual([edits[0] for edits, _ in options], one_edit)
                self.assertTrue(set(options).isdisjoint(r["legal"]))

    def test_global_optima_and_replay(self):
        for name, counts, first in [
            ("2d.42", (144, 480, 2, 6, 14), ((2, 6), ((15, "V"), (18, "V"), (19, "M")))),
            ("3b.247", (16, 40, 4, 2, 6), ((3, 8, 11, 12), ())),
        ]:
            with self.subTest(name=name):
                r = self.results[name]
                legal = r["legal"]
                cost, winners = bo.minimum(legal)
                self.assertEqual((len(legal), legal.total(), cost, len(winners),
                                  sum(legal[k] for k in winners)), counts)
                self.assertEqual(winners[0], first)
                # 按面序重读每道折边。原面绕向与投影绕向相同的面在下时为 V。
                points, edges, _ = bo.CASES[name]
                image, _, hinges = bo.project(points, edges, r["faces"])
                stack = r["examples"][first]
                self.assertEqual(sorted(stack), list(range(len(r["faces"]))))
                for e, ends in hinges.items():
                    a, b, c = r["faces"][min(ends, key=stack.index)][:3]
                    kind = "V" if bo.side(image[a], image[b], image[c]) > Z else "M"
                    old = edges[e][2]
                    if old == "F":
                        self.assertEqual(kind, dict(first[1])[e])
                    else:
                        self.assertEqual(kind != old, e in first[0])

    def test_moved_vertex_breaks_closure(self):
        points, edges, _ = bo.CASES["3b.247"]
        moved = points.copy()
        moved[6] = (T*H, H + q(1)/q(4000))
        with self.assertRaisesRegex(ValueError, "不闭合"):
            bo.project(moved, edges, bo.material(moved, edges))

    def test_boundary_is_not_a_common_interior_point(self):
        points, edges, _ = bo.CASES["2d.42"]
        with self.assertRaisesRegex(ValueError, "共同内点"):
            bo.solve(points, edges, (Z, Z))

    def test_nonconvex_union_rejects_hull_area(self):
        square = [(Z, Z), (U, Z), (U, U), (Z, U)]
        shifted = [(x+H, y+H) for x, y in square]
        with self.assertRaisesRegex(ValueError, "凸包"):
            bo.coverage([square, shifted], (q(3), q(3)))

    def test_tangency_and_crease_interleaving(self):
        square = [(Z, Z), (U, Z), (U, U), (Z, U)]
        self.assertFalse(bo.pierces((Z, Z), (U, Z), square))
        self.assertFalse(bo.pierces((Z, Z), (H, Z-H), square))
        self.assertTrue(bo.pierces((Z, Z), (U, U), square))
        # 两折口各取两个面，逐个全排列直接排除 ABAB / BABA。
        expected = {p for p in permutations(range(4)) if abs(p[0]-p[1]) != 2}
        self.assertEqual(set(bo.orders(4, [], [(0, 1, 2, 3)])), expected)
        expected = {p for p in permutations(range(3)) if p[2] != 1}
        self.assertEqual(set(bo.orders(3, [(0, 1, 2)], [])), expected)


if __name__ == "__main__":
    unittest.main()
