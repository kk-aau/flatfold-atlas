"""四扭的静态层序，与外框和连续折叠分开验。"""
import sys
import unittest
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from twist_junction import faces, layout
from twist_order import _constraints, _creases, _pierces, _solve, verify


class TestTwistOrder(unittest.TestCase):
    def test_shifted_and_mirror(self):
        for mirror, a, s in ((False, F(23, 20), F(23, 40)), (False, F(6, 5), F(3, 5)),
                             (True, 1, 0), (True, F(59, 40), 0)):
            with self.subTest(mirror=mirror, a=a):
                result = verify(a, s, mirror=mirror)
                self.assertTrue(result.square)
                self.assertEqual(result.coverage, (12-4*a)**2)
                stacks = result.stacks
                self.assertIsNotNone(stacks)
                self.assertEqual(sum(stacks.values()), result.coverage)
                self.assertEqual(sum(len(seq)*area for seq, area in stacks.items()), 144)
                for i in (6, 8, 16, 18):
                    end = 0 if mirror or i in (6, 18) else -1
                    self.assertEqual(sum(v for k, v in stacks.items() if k[end] == i), 2*a*a)
                above = {pair for seq in stacks for pair in combinations(seq, 2)}
                self.assertFalse(any((b, a) in above for a, b in above))
                if a == F(23, 20):
                    self.assertEqual(len(stacks), 37)
                    self.assertEqual(stacks[6, 5, 0, 1, 2], F(529, 800))
                    self.assertEqual(stacks[2, 7, 12, 13, 8], F(529, 800))

    def test_overflow_does_not_reject_static_order(self):
        outside = verify(F(61, 50), F(61, 100))
        self.assertFalse(outside.square)
        self.assertEqual(outside.bounds, ((-F(1, 20), F(717, 100)),)*2)
        self.assertIsNotNone(outside.stacks)
        self.assertFalse(verify(F(9, 8)).square)
        self.assertTrue(verify(F(9, 8), F(9, 16)).square)

    def test_inconsistent_projection(self):
        lines, grid, image = layout(1)
        image[0][0] = (F(1, 10), 0)
        with self.assertRaisesRegex(ValueError, "保距"):
            _creases(lines, faces(grid), faces(image))

    def test_unknown_mark_or_duplicate(self):
        lines, grid, image = layout(1)
        bad = [(u, v, "?" if m == "M" else m) for u, v, m in lines]
        for sample in [bad, lines + [lines[5]]]:
            with self.assertRaisesRegex(ValueError, "重复或山谷未知"):
                _creases(sample, faces(grid), faces(image))

    def test_through_fold(self):
        poly = ((0, 0), (2, 0), (2, 2), (0, 2))
        self.assertTrue(_pierces((-1, 1), (3, 1), poly, 1))
        self.assertFalse(_pierces((-1, 0), (3, 0), poly, 1))
        self.assertFalse(_pierces((-1, 1), (1, -1), poly, 1))
        # 强制 0 > 1 > 2。若面 1 穿过 0、2 的折口，就不能夹在两片之间。
        group = {(0, 1, 2): 1}
        above = [(0, 2), (0, 1), (1, 2)]
        self.assertIsNone(_solve(group, {}, above, [(0, 2, 1)], []))
        self.assertEqual(_solve(group, {}, above, [], []), group)
        self.assertIsNone(_solve(group, {1: 0}, above, [], []))

    def test_coincident_folds(self):
        top = ((0, 0), (2, 0), (2, 1), (0, 1))
        bottom = ((0, 0), (0, -1), (2, -1), (2, 0))
        folds = [((0, 0), (2, 0), 0, 1), ((3, 0), (1, 0), 2, 3)]
        _, _, same = _constraints(folds, [top, top, top, top])
        self.assertEqual(same, [(0, 1, 2, 3)])
        self.assertEqual(_constraints(folds, [top, top, bottom, bottom])[2], [])
        group = {(0, 1, 2, 3): 1}
        for seq in ((0, 2, 1, 3), (2, 0, 3, 1), (0, 2, 3, 1), (0, 1, 2, 3)):
            result = _solve(group, {}, list(combinations(seq, 2)), [], same)
            self.assertEqual(result is None, seq in ((0, 2, 1, 3), (2, 0, 3, 1)))

    def test_order_must_be_consistent_across_regions(self):
        # 两个局部解分别迫使 0 > 1 和 1 > 0。
        groups = {(0, 1, 2): 1, (0, 1, 3): 1}
        forced = [(0, 2), (2, 1), (1, 3), (3, 0)]
        self.assertIsNone(_solve(groups, {}, forced, [], []))
        with self.assertRaisesRegex(ValueError, "共覆"):
            _solve(groups, {}, [(2, 3)], [], [])


if __name__ == "__main__":
    unittest.main()
