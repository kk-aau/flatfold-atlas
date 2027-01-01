"""按原纸折线与成品八分区分别复核，避免只用脚本里的面积公式检查自身。"""
from math import dist, sqrt
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.diamond_core import analyze, EXAMPLE
from scripts.vertex_rays import analyze as local


def area(ring):
    return abs(sum(x * v - y * u for (x, y), (u, v)
                   in zip(ring, ring[1:] + ring[:1]))) / 2


class TestDiamond(unittest.TestCase):
    def test_location(self):
        out = analyze(EXAMPLE)
        self.assertEqual(out["mean"], 4)
        self.assertEqual(out["status"], "layout")
        self.assertAlmostEqual(out["inset"], 12 - 6 * sqrt(2))
        verts = out["core_vertices"]
        for a, b in zip(verts, verts[1:] + verts[:1]):
            self.assertAlmostEqual(dist(a, b), 12)
        self.assertAlmostEqual(area(verts), 144)
        self.assertAlmostEqual(out["corner_landing"][0], 18 - 12 * sqrt(2))
        self.assertAlmostEqual(out["front_share"], 16 * sqrt(2) - 22)

    def test_lines_and_hinges(self):
        out = analyze(EXAMPLE)
        n, b = out["paper_approx"], out["inset"]
        lines = out["creases"]
        self.assertEqual(len(lines), 12)
        self.assertEqual(sum(row[0] == "M" for row in lines), 4)
        for _, x, y, u, v in lines:
            for p in ((x, y), (u, v)):
                self.assertTrue(all(0 <= t <= n for t in p))
                self.assertTrue(any(t == 0 or t == n for t in p))
        # 和四条方心边相对的轴交点、四个外框角点，各为六射线。
        for x, y in out["core_vertices"] + [(a, c) for a in (b, n-b) for c in (b, n-b)]:
            rays, marks = [], ""
            for mark, a, c, u, v in lines:
                if abs((x-a)*(v-c) - (y-c)*(u-a)) > 1e-8:
                    continue
                if (x-a)*(x-u) + (y-c)*(y-v) >= 0:
                    continue
                for i, j in ((a, c), (u, v)):
                    d = max(abs(i-x), abs(j-y))
                    rays.append([round((i-x)/d), round((j-y)/d)])
                    marks += mark
            self.assertEqual(len(rays), 6)
            self.assertEqual(local(dict(rays=rays, marks=marks))["status"], "feasible")

    def test_regions(self):
        for n in range(17, 26):
            out = analyze(dict(paper=n, core=12))
            t = n / (12 * sqrt(2)) - 1
            X, L, O = (0, 0), (0, .5), (.5, .5)
            P, Q = (0, t), (t/2, t/2)
            R, S = ((1-t)/2, (1-t)/2), (.5-t, .5)
            polys = [[L,P,S], [P,Q,R,S], [X,P,Q], [S,R,O]]
            hist = {len(g["stack"]): g["share"] for g in out["landed_regions"]}
            for depth, p in enumerate(polys, 2):
                self.assertAlmostEqual(hist[depth], 8 * area(p))
            self.assertAlmostEqual(sum(hist.values()), 1)
            self.assertAlmostEqual(sum(i * v for i, v in hist.items()), n**2 / 144)
            self.assertAlmostEqual(hist[3] + hist[5], out["front_share"])

    def test_limits(self):
        self.assertEqual(analyze(dict(paper=26, core=12))["status"], "outside")
        self.assertEqual(analyze(dict(half_diagonal=12, core=12))["status"], "too_small")
        d = analyze(dict(half_diagonal=18, core=12))
        self.assertEqual(d["status"], "limit")
        self.assertEqual(d["corner_landing"], [0, 6])
        self.assertEqual(len(d["landed_regions"]), 2)
        self.assertEqual(analyze(dict(half_diagonal="35/2", core=12))["status"], "layout")
        for arg in [dict(paper=24, core=-1), dict(EXAMPLE, half_diagonal=17),
                    dict(paper=24, core=True), dict(half_diagonal=0, core=12)]:
            with self.assertRaises(ValueError):
                analyze(arg)


if __name__ == "__main__":
    unittest.main()
