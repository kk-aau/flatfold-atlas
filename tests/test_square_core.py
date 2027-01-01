"""「王」的方心、共边与两处局部转向。只验证几何和单点，不代表整纸可折。"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.face_layout import project, same_pose
from scripts.vertex_rays import analyze


class SquareCoreTest(unittest.TestCase):
    def test_glyph_and_symmetry(self):
        # 全部长度换算成半格。区间左闭右开，避免重数边界。
        rects = [(3, 2, 21, 4), (5, 11, 19, 13), (1, 20, 23, 22), (11, 2, 13, 22)]
        ink = {(x, y) for x0,y0,x1,y1 in rects for x in range(x0,x1) for y in range(y0,y1)}
        edges = sum((x+u, y+v) not in ink for x,y in ink
                    for u,v in ((1,0), (0,1), (-1,0), (0,-1)))
        self.assertEqual((len(ink)/4, edges/2), (34, 70))
        self.assertEqual(ink, {(23-x, y) for x,y in ink})
        self.assertNotEqual(ink, {(x, 23-y) for x,y in ink})
        for left in (23, 24, 25):
            placed = {(x+left, y+24) for x,y in ink}
            self.assertEqual(placed, {(2*left+23-x, y) for x,y in placed})
            self.assertEqual(placed == {(71-x, y) for x,y in placed}, left == 24)

    def test_pitch_and_center_are_independent(self):
        # 单位为 1/4 格。细网格上的可点位置与纸幅无关。
        allowed = {(u, v) for u in range(49) for v in range(49) if (u - v) % 2 == 0}
        self.assertEqual(len(allowed), 1201)
        self.assertIn((13, 19), allowed)
        self.assertNotIn((13, 18), allowed)
        for n in (34, 35, 36):
            start = 2 * (n - 12)
            self.assertEqual(start + 48 + start, n * 4)
            self.assertEqual(start % 4, 2 if n % 2 else 0)
        for limit, largest in [(15, 46), (20, 53)]:
            self.assertLessEqual(largest**2, limit * 12**2)
            self.assertGreater((largest + 1)**2, limit * 12**2)

    def test_two_paths_same_material(self):
        # 以方心 A 为原点，局部单位 1/8 格。先把目标三角片反推到原纸。
        x, y = (1, 0, 0), (0, 1, 0)
        short = [x, (1, 1, 0)]
        long = [y, x, (1, -1, 0), y]
        tri = [(1,4), (2,4), (2,6)]
        self.assertTrue(same_pose(short, long))
        self.assertFalse(same_pose(short, long[:-1]))
        self.assertEqual([project(p, [y]) for p in tri], [(1,-4), (2,-4), (2,-6)])
        for path in (short, long):
            source = [project(p, path[::-1]) for p in tri]
            self.assertEqual(source, [(-4,1), (-4,2), (-6,2)])
            self.assertEqual([project(p, path) for p in source], tri)

    def test_mirror_does_not_reverse_marks(self):
        a = [[1,0], [0,1], [-1,1], [-1,0], [-1,-1], [0,-1]]
        b = [[-u,v] for u,v in a]
        good, bad = "VVMVMV", "MMVMVM"
        cases = [analyze(dict(rays=r, marks=m)) for r,m in [(a,good), (b,good), (b,bad)]]
        self.assertTrue(all(t["status"] == "feasible" for t in cases))
        # 首条均指向对方。翻转 B 全部山谷后，两端单独可折，共边却不再一致。
        left, right, flipped = [t["marks"][0] for t in cases]
        self.assertEqual(left, right)
        self.assertNotEqual(left, flipped)

    def test_short_valley_rays(self):
        # 单谷版，以半格给绝对坐标。两组各将共边 PQ 置于第一项。
        p, q = (35,2), (33,2)
        ends = [(p, [q, (37,2), (33,0), (24,13)], "MVVV"),
                (q, [p, (33,0), (23,12), (32,1)], "MMMV")]
        for (x,y), targets, marks in ends:
            for sign in (1,-1):
                r = [[sign*(a-x), b-y] for a,b in targets]
                self.assertEqual(analyze(dict(rays=r, marks=marks))["status"], "feasible")


if __name__ == "__main__":
    unittest.main()
