"""固定分区下界。用小规模穷举独立核对真实可选的顶色。"""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.color_bound import EXAMPLE, analyze


class TestColorBound(unittest.TestCase):
    def test_example(self):
        t = analyze(EXAMPLE)
        self.assertEqual([t[k] for k in ("geometric_floor", "lower_bound", "error", "above_floor")],
                         ["1/4", "5/4", 2, "3/4"])
        self.assertEqual((t["missing"], t["extra"]), (1, 1))
        self.assertEqual(t["mixed"], [{"id": 0, "floor": "1/8"}, {"id": 1, "floor": "1/8"}])

    def test_exact_slant(self):
        # 直线从 (0,0) 至 (1,1/2) 切出面积 1/4 的三角形。
        original = analyze({"cells": [dict(area=1, ink="1/4")]})
        self.assertEqual(original["lower_bound"], "1/4")
        split = [dict(area="1/4", ink="1/4"), dict(area="3/4", ink=0)]
        t = analyze({"cells": split})
        self.assertEqual((t["status"], t["lower_bound"]), ("undecided", 0))
        self.assertNotIn("error", t)
        # 虚拟比色线两侧仍属同一顶面，不能单独变色。
        locked = analyze({"cells": [dict(c, group="A") for c in split]})
        self.assertEqual(locked["lower_bound"], "1/4")

    def test_bruteforce(self):
        for ink in product(range(4), repeat=3):
            cells = [dict(area=3, ink=a, group="x" if i < 2 else "y") for i, a in enumerate(ink)]
            cells[2]["allowed"] = [1]
            result = analyze({"cells": cells})
            costs = [sum(3 - a if v else a for a, v in zip(ink, choices))
                     for choices in product((0, 1), repeat=3) if choices[0] == choices[1] and choices[2]]
            self.assertEqual(result["lower_bound"], min(costs))

    def test_conflicts_and_precision(self):
        cells = [dict(area=1, ink=x, allowed=[x], group="A") for x in (0, 1)]
        out = analyze({"cells": cells})
        self.assertEqual((out["status"], out["conflicts"]), ("conflict", [[0, 1]]))
        self.assertNotIn("lower_bound", out)
        out = analyze({"cells": [dict(area=1, ink="1/1000000000000000", top=0)]})
        self.assertEqual(F(out["lower_bound"]), F(1, 10**15))
        self.assertEqual(out["above_floor"], 0)

    def test_invalid(self):
        base = dict(area=1, ink=1)
        for change in [dict(area=False), dict(area=0), dict(ink=2), dict(ink=-1),
                       dict(ink=0.5), dict(allowed=[1, 1]), dict(allowed=[True]),
                       dict(allowed=[]), dict(allowed=[0], top=1), dict(top=True),
                       dict(group=0), dict(group=" "), dict(bad=0)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                analyze({"cells": [dict(base, **change)]})
        for rows in [[], [None], [base, dict(base, top=1)],
                     [dict(base, group="a", top=i) for i in (0, 1)]]:
            with self.assertRaises(ValueError):
                analyze({"cells": rows})


if __name__ == "__main__":
    unittest.main()
