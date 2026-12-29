"""同一组山谷的可见颜色和不等宽折口的冲突。"""
from itertools import permutations, product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from strip_order import front_up, strip_orders, visible_colors


class EqualStrips(unittest.TestCase):
    def test_mmv(self):
        self.assertEqual([front_up(i) for i in range(4)], [True, False, True, False])
        results = {pile: visible_colors(pile) for pile in strip_orders("MMV")}
        self.assertEqual(results, {(0, 3, 2, 1): ("正色", "正色"),
                                   (3, 2, 0, 1): ("反色", "正色")})

    def test_single_hinge(self):
        self.assertEqual(list(strip_orders("M")), [(0, 1)])
        self.assertEqual(list(strip_orders("V")), [(1, 0)])
        self.assertEqual(visible_colors((1, 0)), ("反色", "反色"))

    def test_invalid_marks(self):
        for marks in ("", "MFV", "M V", "MV?"):
            with self.subTest(marks=marks), self.assertRaises(ValueError):
                list(strip_orders(marks))

    def test_against_all_permutations(self):
        # 独立地从上向下扫描纸堆两侧。每道折口第二次出现时须最先闭合。
        def nested(pile, side):
            opened = []
            for face in pile:
                hinge = face if face % 2 == side else face - 1
                if 0 <= hinge < len(pile) - 1:
                    if hinge in opened:
                        if opened.pop() != hinge:
                            return False
                    else:
                        opened.append(hinge)
            return not opened

        for n in range(2, 7):
            expected = {"".join(seq): [] for seq in product("MV", repeat=n - 1)}
            for pile in permutations(range(n)):
                if nested(pile, 0) and nested(pile, 1):
                    above = [min((i, i + 1), key=pile.index) for i in range(n - 1)]
                    expected["".join("MV"[face % 2] for face in above)].append(pile)
            for marks, orders in expected.items():
                with self.subTest(marks=marks):
                    self.assertCountEqual(strip_orders(marks), orders)


class UnequalStrips(unittest.TestCase):
    def test_two_mountains_in_upper_half(self):
        # 单独反射 5 格方纸上半部的区间。B 固定，AB、BC 为山。
        left, right, width = 2, 3, 5
        spans = {"A": (left, 2 * left), "B": (left, right),
                 "C": (2 * right - width, right)}
        self.assertEqual(max(lo for lo, _ in spans.values()), left)
        self.assertEqual(min(hi for _, hi in spans.values()), right)
        conflicts = {}
        for pile in ("BAC", "BCA"):
            lo, hi = spans[pile[1]]
            # 中间片必须严格跨过另两片的折口，端点相碰不算。
            hinge = left if pile[-1] == "A" else right
            if lo < hinge < hi:
                conflicts[pile] = hinge
        self.assertEqual(conflicts, {"BAC": 3, "BCA": 2})


if __name__ == "__main__":
    unittest.main()
