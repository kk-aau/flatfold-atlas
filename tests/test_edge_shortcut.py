"""Static geometry, layer-order and boundary checks for the four-corner family."""
from fractions import Fraction as F
from math import sqrt, isclose
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import edge_shortcut as eu


def sample(name):
    return eu.verify(*eu.design(*eu.CASES[name]))


class Shortcut(unittest.TestCase):
    def test_visible_contour_exceeds_entire_perimeter(self):
        for name, b, side, corner, dark, tip, joint in [
            ("grid", 2, 14, 9 + sqrt(5) + sqrt(10), 48, (4, 6), (4, 4)),
            ("high", F(30, 23), 10, 5 + sqrt(2) + sqrt(17), F(580, 23),
             (F(45, 17), F(75, 17)), (F(75, 23), F(75, 23))),
        ]:
            with self.subTest(name=name):
                r = sample(name)
                self.assertEqual((r["peak"], r["dark"], r["b"]), (5, dark, b))
                self.assertEqual((r["image"][0, 0], r["image"][0, b]), (tip, joint))
                self.assertEqual(r["perimeter"], 4*side)
                self.assertGreater(r["length"][0], r["perimeter"])
                self.assertTrue(all(lo > 1 for lo, hi in r["eu"].values()))
                for c, extra in ((1, 0), (-1, sqrt(2)/2)):
                    lo, hi = r["eu"][c]
                    self.assertAlmostEqual(float(lo), corner/side + extra, places=10)
                    self.assertLess(hi-lo, F(1, 10**10))

    def test_same_projection_different_layer_order(self):
        a, b = sample("grid"), sample("control")
        self.assertEqual(a["image"], b["image"])
        self.assertEqual((a["peak"], b["peak"]), (5, 5))
        self.assertEqual((a["dark"], b["dark"]), (48, 38))
        self.assertEqual(b["eu"][1], (1, 1))
        self.assertNotEqual(a["boundary"], b["boundary"])

    def test_construct_b_and_rescale(self):
        test = eu.verify(*eu.design(6, 2, 1, 5))
        self.assertEqual(test["b"], F(13, 7))
        self.assertAlmostEqual(float(test["eu"][1][0]), 1+(sqrt(5)+sqrt(10)-5)/12)
        original = sample("grid")
        small = eu.verify(*eu.design(1, F(2, 7), F(1, 7), F(5, 7)))
        self.assertEqual(small["dark"], original["dark"]/49)
        self.assertAlmostEqual(float(small["eu"][1][0]), float(original["eu"][1][0]))

    def test_extreme_rescaling_has_same_bounds_and_cp(self):
        grid = sample("grid")
        for factor in (F("1e-14"), F("1e310")):
            panels, creases = eu.design(*(v*factor for v in (7, 2, 1, 5)))
            result = eu.verify(panels, creases)
            self.assertEqual(grid["eu"], result["eu"])
            self.assertEqual(eu.cp_text(result, creases),
                             eu.cp_text(grid, eu.design(*eu.CASES["grid"])[1]))
            self.assertEqual(result["length"][0], grid["length"][0] * factor)

    def test_unrepresentable_cp_is_rejected(self):
        panels, creases = eu.design(7, F("2e-18"), F("1e-18"), 5)
        with self.assertRaisesRegex(ValueError, "CP 精度不足"):
            eu.cp_text(eu.verify(panels, creases), creases)

    def test_counterexamples_to_local_sufficiency(self):
        with self.assertRaises(ValueError):
            eu.design(5, 2, 1, 5)  # B' lies outside the allowed triangle.
        panels, creases = eu.design(4, 1, 1, 4)
        with self.assertRaisesRegex(ValueError, "穿过折口"):
            eu.verify(panels, creases)
        panels, creases = eu.design(*eu.CASES["grid"])
        creases[(0, 7), (2, 1)] = "V"
        with self.assertRaisesRegex(ValueError, "山谷"):
            eu.verify(panels, creases)

    def test_no_assumed_bridge_for_separate_cycles(self):
        cycle = list(eu.edges([(F(0), F(0)), (F(1), F(0)), (F(0), F(1))]))
        with self.assertRaises(ValueError):
            eu.closed_length(cycle + [((a+2, b), (x+2, y)) for (a, b), (x, y) in cycle])

    def test_export_roundtrip_preserves_geometry_and_assignments(self):
        for params in eu.CASES.values():
            panels, creases = eu.design(*params)
            result = eu.verify(panels, creases)
            cp = eu.cp_text(result, creases).splitlines()
            self.assertEqual(len(cp), len(result["owners"]))
            for line, seg in zip(cp, sorted(result["owners"])):
                kind, *coords = line.split()
                self.assertEqual({"1": "B", "2": "M", "3": "V"}[kind], creases.get(seg, "B"))
                for n, original in zip(coords, seg[0]+seg[1]):
                    recovered = (float(n)+200) * float(result["perimeter"]) / 1600
                    self.assertTrue(isclose(recovered, float(original), abs_tol=1e-12))


class ContinuousCorner(unittest.TestCase):
    def test_four_hinges_before_turning_the_stack(self):
        # Check the identities in edge-motion.md independently of the viewer.
        from math import dist, hypot

        def det(u, v):
            return u[0]*v[1] - u[1]*v[0]

        def folded(v, end, height, q):
            return [(v[i]+q*q*end[i])/(1+q*q) for i in range(2)] + [2*q*height/(1+q*q)]

        for key, k, const, m in [("grid", 5+4*sqrt(2), 4*sqrt(5), 2),
                                 ("high", 17+3*sqrt(34), 75*sqrt(2)/23, 1),
                                 ("control", 5-4*sqrt(2), -4*sqrt(5), 2)]:
            t, x, y, d, _ = eu.CASES[key]
            data = sample(key)
            a, e = (-x, t-y), (d-x, -y)
            b, c = (-x, float(data["b"])-y), (-x, -y)
            tip, joint = (data["image"][v] for v in [(0, 0), (0, data["b"])])
            # Undo the whole-stack fold over x+y=t.
            bp, cp = [(float(t-Y-x), float(t-X-y)) for X, Y in (joint, tip)]
            self.assertGreater(det(bp, cp), 0)
            h, g = det(a, b)/hypot(*a), -det(e, c)/hypot(*e)
            for u in [0, 1e-4, 1/abs(k), 1/sqrt(abs(k)), 1, 3, 1e3]:
                B, O = folded(b, bp, -h, u), folded(c, cp, g, k*u)
                self.assertAlmostEqual(dist(B, O), float(data["b"]))
                self.assertAlmostEqual(hypot(*B), hypot(*b))
                self.assertAlmostEqual(hypot(*O), hypot(*c))
                self.assertAlmostEqual(dist((*a, 0), B), dist(a, b))
                self.assertAlmostEqual(dist((*e, 0), O), dist(e, c))
                nx, ny = B[1]*O[2]-B[2]*O[1], B[2]*O[0]-B[0]*O[2]
                for axis, wanted in [(a, 2*u*const*m*k/(1+k*k*u*u)),
                                     (e, 2*u*const/(1+u*u))]:
                    value = nx*axis[0] + ny*axis[1]
                    self.assertAlmostEqual(value, wanted)
                    if u:
                        self.assertGreater(value * (1 if axis == a or k > 0 else -1), 0)
                if u and k < 0:
                    self.assertLess(O[2] * det(e, a), 0)


if __name__ == "__main__":
    unittest.main()
