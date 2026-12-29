"""核对边界映射的两项独立条件以及凸性前提。"""
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from boundary_distance import screen, triangle


class TestBoundaryDistance(unittest.TestCase):
    square = [(0, 0), (1, 0), (1, 1), (0, 1)]

    def test_triangle_all_pairs(self):
        for offsets, short, expanded in [
            ([4, 4, 4], 24, []),
            ([7, 4, 7], 23, [(1, 7, 39, 43)]),
        ]:
            with self.subTest(offsets=offsets):
                result = triangle(offsets)
                self.assertEqual(result.unchanged, 12)
                self.assertEqual(result.shortened, short)
                self.assertEqual(result.expanded, expanded)
                self.assertEqual(result.changed_edges, [])
                self.assertEqual(result.passed, not expanded)

    def test_last_segment_shortens_without_expansion(self):
        target = self.square[:3] + [(Fraction(1, 5), Fraction(2, 5))]
        result = screen(self.square, target)
        self.assertEqual(result.expanded, [])
        self.assertEqual(result.changed_edges, [(0, 3, 1, Fraction(1, 5))])
        self.assertFalse(result.passed)

    def test_square_with_long_diagonal(self):
        result = screen(self.square, [(0, 0), (1, 0), (2, 0), (1, 0)])
        self.assertEqual(result.changed_edges, [])
        self.assertEqual(result.expanded, [(0, 2, 2, 4)])
        self.assertFalse(result.passed)

    def test_folded_square_coincident_targets_and_either_winding(self):
        target = [(0, 0), (1, 0), (1, 1), (1, 0)]
        for step in (1, -1):
            result = screen(self.square[::step], target[::step])
            self.assertTrue(result.passed)
            self.assertEqual((result.unchanged, result.shortened), (5, 1))

    def test_tiny_stretch_is_detected(self):
        x = 1 + Fraction(1, 10**30)
        result = screen(self.square, [(0, 0), (x, 0), (1, 1), (0, 1)])
        self.assertIn((0, 1, 1, x*x), result.expanded)
        self.assertIn((0, 1, 1, x*x), result.changed_edges)

    def test_reject_unsupported_boundaries(self):
        for points in [
            self.square + [(0, 0)],
            [(0, 0), (1, 0), (2, 0)],
            [(0, 0), (2, 0), (1, 1), (2, 2), (0, 2)],
            [(0, 0), (2, 2), (0, 2), (2, 0)],
            [(0, 0), (2, 0), (1, 0), (2, 2), (0, 2)],
        ]:
            with self.subTest(points=points), self.assertRaises(ValueError):
                screen(points, points)

    def test_reject_inexact_or_incomplete_input(self):
        with self.assertRaises(ValueError):
            screen(self.square, self.square[:3])
        with self.assertRaises(ValueError):
            screen(self.square, self.square, angle=45)
        with self.assertRaises(ValueError):
            screen(self.square, self.square[:3] + [(0, 1.0)])
        for offsets in ([0, 4, 4], [4, 10, 4], [4, 4], [4, 4, 4.0]):
            with self.subTest(offsets=offsets), self.assertRaises(ValueError):
                triangle(offsets)


if __name__ == "__main__":
    unittest.main()
