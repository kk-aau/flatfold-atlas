"""复算方扭接缝和投影。显色另需层序见证。"""
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from twist_junction import cp, join, thickness, tile


class TestTwistJunction(unittest.TestCase):
    def test_ports_and_ring(self):
        for mirror in (True, False):
            lines, image = tile(1, mirror=mirror)
            self.assertEqual(len(set(cp(lines))), 44)
            if mirror:
                self.assertIn(((4, 3), (8, 3), "M"), lines)
                self.assertIn(((3, 4), (9, 4), "V"), lines)
                self.assertIn(((8, 3), (9, 2), "M"), lines)
            else:
                self.assertIn(((5, 3), (10, 3), "M"), lines)
                self.assertIn(((4, 4), (9, 4), "V"), lines)
                self.assertIn(((9, 4), (10, 3), "V"), lines)
            self.assertEqual(thickness(image), {1: 32, 3: 24, 5: 8})

    def test_bad_seams(self):
        left = [((5, 3), "M"), ((4, 4), "V")]
        for right in ([((10, 3), "V"), ((9, 4), "M")],
                      [((10, 4), "M"), ((9, 5), "V")]):
            with self.assertRaisesRegex(ValueError, "接口"):
                list(join(left, right, 0))

    def test_wrong_domain(self):
        for a, s in ((0, 0), (F(3, 2), 0), (1.2, 0), (1, -1), (1, 2)):
            with self.assertRaises(ValueError):
                tile(a, s)
        with self.assertRaises(ValueError):
            tile(1, 1, mirror=True)

    def test_fractional_scale_and_overflow(self):
        lines, image = tile(F(9, 8), F(9, 16))
        self.assertEqual(next(cp(lines)), "1 0 0 192 0")
        self.assertEqual(sum(thickness(image).values()), F(225, 4))
        _, image = tile(F(9, 8))
        self.assertEqual(max(x for row in image for x, y in row), F(63, 8))
        self.assertEqual(thickness(image), {1: F(1557, 64), 2: F(117, 64), 3: F(1413, 64),
                                            4: F(9, 64), 5: F(315, 32)})
        _, image = tile(F(42, 40), F(37, 40))
        self.assertEqual(min(y for row in image for x, y in row), F(-1, 40))
        self.assertEqual(sum(thickness(image).values()), F("60.964375"))

    def test_63_boundary_samples(self):
        total = inside = 0
        for n in (20, 30, 36, 40, 42, 44, 45, 46, 47, 48, 49, 50, 52, 55):
            lo, hi = 3*n-120, 120-2*n
            for t in {0, F(n, 2), lo, hi, lo-1, hi+1}:
                if not 0 <= t <= n or t % 1:
                    continue
                a, s = F(n, 40), F(t, 40)
                _, image = tile(a, s)
                size = 12-4*a
                bounds = [(min(c), max(c)) for c in zip(*(p for row in image for p in row))]
                self.assertEqual(bounds, [(min(0, 3-2*a-s), max(size, 9-a-s))]*2)
                hist = thickness(image)
                self.assertEqual(sum(d*v for d, v in hist.items()), 144)
                self.assertEqual(max(hist), 5)
                ok = bounds == [(0, size)]*2 and sum(hist.values()) == size**2
                self.assertEqual(ok, lo <= t <= hi)
                if ok:
                    self.assertEqual(hist, {1: 144-144*a+32*a*a, 3: 48*a-24*a*a, 5: 8*a*a})
                inside += ok
                total += 1
        self.assertEqual((total, inside), (63, 23))


if __name__ == "__main__":
    unittest.main()
