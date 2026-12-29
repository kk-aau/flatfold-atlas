"""以独立裁剪、整纸横画和反例检查从成品反求的约束。"""
import subprocess
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from finished_form import Q, Z, U, T, R, H, frame, maple, rhombus_pair, single_fold, slide_contact
from branch_order import sub, cross


def polygon_area(points):
    return sum((cross(p, q) for p, q in zip(points, points[1:] + points[:1])), Z) * H


def clip(poly, mask):
    """按凸多边形逐条裁剪，输入顶点按逆时针环排。"""
    for a, b in zip(mask, mask[1:] + mask[:1]):
        cut = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            x, y = (cross(sub(b, a), sub(v, a)) for v in (p, q))
            if x >= Z:
                cut.append(p)
            if x*y < Z:
                cut.append(tuple(u + (v-u)*x/(x-y) for u, v in zip(p, q)))
        poly = cut
    return poly


def rhombus(root, direction, length):
    u, v = direction
    half = length*H
    mid = (root[0]+half*u, root[1]+half*v)
    return [(mid[0]+h*half, mid[1]+k*half) for h, k in
            [(u, v), (Z-T*v, T*u), (Z-u, Z-v), (T*v, Z-T*u)]]


class FinishedForm(unittest.TestCase):
    def test_contact_uses_finite_edge_and_actual_direction(self):
        self.assertEqual(slide_contact((4, 3), (1, 1), (5, 1), (0, 2)),
                         (U, Q(F(3, 4))))
        self.assertEqual(slide_contact((4, 3), (5, 1), (1, 1), (0, -2)),
                         (Z-U, Q(F(1, 4))))
        self.assertEqual(slide_contact((0, 0), (0, 1), (1, 1), (0, 1)), (Z-U, Z))
        for goal in [(1, 0), (1, 1), (1+F(1, 10**25), 2)]:
            with self.assertRaises(ValueError):
                slide_contact(goal, (0, 0), (1, 0), (1, 0) if goal[0] == 1 else (0, 1))
        for a, b, step in [((0, 0), (0, 0), (1, 0)), ((0, 0), (0, 1), (0, 0))]:
            with self.assertRaises(ValueError):
                slide_contact((1, 2), a, b, step)

    def test_maple_shoulders_and_visible_areas(self):
        data = maple(4)
        root, p, q = data["roots"]
        delta = Q(F(-2), F(3, 2))
        self.assertEqual(p, (Z, delta+delta))
        self.assertEqual(q, (delta, p[1]+delta))
        a, b, c = [rhombus(start, direction, length)
                   for start, direction, length in zip(
                       data["roots"], ((Z, U), (R, R), (U, Z)), data["lengths"])]
        for big, small in [(a, b), (b, c)]:
            shoulder = big[3]
            self.assertEqual(cross(sub(small[0], shoulder), sub(small[1], shoulder)), Z)
            self.assertEqual(polygon_area(clip(small, big)), polygon_area(small)*T*T)
        # 横片与主片的相交包含在斜片内，不能扣两次。
        ac = clip(c, a)
        self.assertGreater(polygon_area(ac), Z)
        self.assertEqual(polygon_area(ac), polygon_area(clip(ac, b)))
        self.assertEqual(data["hidden"], (T*T, T*T))
        self.assertEqual(maple(150)["roots"][2][0], delta * Q(F(75, 2)))
        self.assertAlmostEqual(float(maple(150)["roots"][1][1]), 9.09902577, places=7)

    def test_common_origin_and_changed_length(self):
        a = rhombus((Z, Z), (Z, U), U+U)
        child = rhombus((Z, Z), (R, R), U)
        self.assertEqual(polygon_area(clip(child, a)), Z)
        for length in (F(2, 3), F(1), F(3, 2)):
            h, hidden = rhombus_pair(2, length)
            child = rhombus((Z, h), (R, R), Q(length))
            self.assertEqual(polygon_area(clip(child, a)), polygon_area(child)*hidden)
        self.assertEqual(rhombus_pair(2, 1), (T, T))
        for lengths in ((2, F(1, 2)), (2, 2), (1, 0), (Q(F(2), F(1)), 1)):
            with self.assertRaises(ValueError):
                rhombus_pair(*lengths)

    def test_one_fold_requires_pose(self):
        # 平分 0° 与 45° 得 y=(√2−1)x。将 (1,0) 反射到 (√2/2,√2/2)。
        self.assertEqual(single_fold([(0, 0), (1, 0), (1, T)],
                                     [(0, 0), (R, R), (1, T)]),
                         (U, Z-U/T, Z))
        for src, dst in [
            ([(0, 0), (1, 0)], [(1, 0), (2, 0)]),
            ([(0, 0), (1, 0), (2, 0)], [(0, 2), (1, 2), (2, 2)]),
            ([(0, 0), (1, 0), (0, 1)], [(0, 0), (1, 0), (0, 1)]),
            ([(0, 0), (1, 0), (0, 1)], [(0, 4), (1, 4), (0, 5)]),
            ([(0, 0), (1, 0), (0, 3)], [(0, 4), (1, 4), (0, 1)]),
        ]:
            with self.assertRaises(ValueError):
                single_fold(src, dst)

    def test_reject_overrun_with_scale(self):
        cmd = [sys.executable, "-B", "-X", "utf8",
               str(Path(__file__).resolve().parents[1] / "scripts" / "finished_form.py")]
        res = subprocess.run(cmd + ["--pair", "72", "18"], capture_output=True,
                             text=True, encoding="utf-8")
        self.assertEqual(res.returncode, 2)
        self.assertIn("124.2641%", res.stderr)
        self.assertIn("21.088312", res.stderr)

    def test_frame_uses_actual_margins_and_paper_shape(self):
        out = frame(8, 6, 1, 1, 3, 1)
        self.assertEqual(out["side"], 10)
        self.assertEqual(out["dark"], (1, 3, 7, 5))
        self.assertEqual(out["folds"][:2], [(0, 3, 10, 3, "V"), (0, 9, 10, 9, "V")])
        for x in (1, 9):
            self.assertEqual([(f[1], f[3], f[4]) for f in out["folds"] if f[0] == x],
                             [(0, 3, "M"), (3, 9, "V"), (9, 10, "M")])
        for args in ((8, 6, 1, 1, 2, 1), (2, 2, 1, 1, 1, 1),
                     (7, 5, 1, 1, 4, 0), (7, 5, 1, 1, 2.0, 2)):
            with self.assertRaises(ValueError):
                frame(*args)

    def test_reverse_the_four_margins(self):
        # 已知外框 7×5，墨色 [1,6]×[2,3]。由留白恢复外侧纸带。
        for size, gap, goal in [(7, 1, 6), (5, 2, 3)]:
            sheet = gap + size + (size-goal)
            self.assertEqual(sheet, 9)
            for before, after, edge in [(0, 2*gap, gap), (sheet, goal+gap, gap+size)]:
                axis = single_fold([(before, 0), (before, 1), (edge, 0)],
                                   [(after, 0), (after, 1), (edge, 0)])
                self.assertEqual(axis, (U, Z, Q(F(edge))))

    def test_actual_mask_beats_pixel_centers(self):
        # 按原纸九个矩形逐片投影。第二次将左右纸叠整体翻入，纸序倒置。
        for t, wrong in [(2, 0), (F(7, 4), F(5, 4))]:
            # 直接从反推折痕的坐标计算纸边的真实落点。
            plan = frame(7, 5, 1, 1, t, 4-t)
            size = plan["side"]
            x0, x1 = (plan["folds"][i][0] for i in (2, 5))
            y0, y1 = (plan["folds"][i][1] for i in (0, 1))
            w, h = x1-x0, y1-y0
            self.assertEqual((size, w, h), (9, 7, 5))
            rects = {}
            spans_x = [(-1, 0, x0), (0, 0, w), (1, w-(size-x1), w)]
            spans_y = [(-1, 0, y0), (0, 0, h), (1, h-(size-y1), h)]
            for x, xa, xb in spans_x:
                for y, ya, yb in spans_y:
                    rects[x, y] = (xa, xb, ya, yb)
            histogram = {1: 0, 2: 0, 4: 0}
            extra = missing = 0
            def pile(x, y):
                return sorted(((i, j) for (i, j), (a, b, c, d) in rects.items()
                               if a < x < b and c < y < d),
                              key=lambda ij: (ij[0] == 0, (ij[1] == 0) == (ij[0] == 0)))
            def target(x, y):
                return 1 < x < 6 and 2 < y < 3
            for i in range(28):
                for j in range(20):
                    x, y = F(2*i+1, 8), F(2*j+1, 8)
                    stack = pile(x, y)
                    histogram[len(stack)] += F(1, 16)
                    black = stack[0] == (0, 0)
                    extra += F(black and not target(x, y), 16)
                    missing += F(target(x, y) and not black, 16)
            self.assertEqual((extra, missing), (wrong, wrong))
            self.assertEqual(histogram, {1: 5, 2: 22, 4: 8})
            self.assertEqual(pile(F(1, 2), F(1, 2)), [(-1, 0), (-1, -1), (0, -1), (0, 0)])
            for i in range(7):
                for j in range(5):
                    x, y = F(2*i+1, 2), F(2*j+1, 2)
                    self.assertEqual(pile(x, y)[0] == (0, 0), target(x, y))

    def test_exact_inputs_only(self):
        for value in (0, -1, 0.9, True, Q(1.2)):
            with self.assertRaises(ValueError):
                maple(value)


if __name__ == "__main__":
    unittest.main()
