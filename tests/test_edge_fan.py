"""以两种不同的方向和开口验证纸边扇形。"""
import sys
import unittest
from fractions import Fraction
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from branch_order import Z, T, U, R, q
from edge_fan import fan


class TestEdgeFan(unittest.TestCase):
    def test_all_six_for_each_orientation(self):
        for d, x, y in product((1, 2, Fraction(3, 2)), (-1, 1), (-1, 1)):
            choices = []
            for s in product((1, -1), repeat=4):
                if sum(s) == 0:
                    choices.append(fan(d, (0, 0), (x*d, y*d), s)[2])
            self.assertEqual(sorted(map(len, choices)), [1, 1, 2, 2, 3, 3])

    def test_7522(self):
        rim, p, folds = fan(1, (1, 2), (2, 1), (1, -1, 1, -1))
        self.assertEqual(folds, [1, 2, 3])
        self.assertEqual(rim[1], (Z-T, Z))
        self.assertEqual(p[1], p[3])
        self.assertEqual(p[1], (q(8), q(12, -4)))
        self.assertEqual(p[2], (U+R, q(8)-R))

    def test_2714_flat_middle(self):
        _, p, folds = fan(2, (6, 1), (4, 3), (1, -1, -1, 1))
        self.assertEqual(folds, [1, 3])
        self.assertEqual(p[1], (q(16), q(-4, 8)))
        self.assertEqual(p[3], (q(32, -8), q(12)))
        self.assertEqual(tuple(a+b for a,b in zip(p[1], p[3])),
                         tuple(a+a for a in p[2]))

    def test_invalid(self):
        for distance, end, signs in [(0,(2,1),(1,-1,-1,1)),(1,(2,2),(1,-1,1,-1)),
                                     (1,(2,1),(1,-1,1,1)),(1.0,(2,1),(1,1,-1,-1))]:
            with self.assertRaises(ValueError):
                fan(distance, (1,2), end, signs)


if __name__ == "__main__":
    unittest.main()
