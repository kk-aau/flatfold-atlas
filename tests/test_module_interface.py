"""仅复算自建接缝的有理坐标和整数角度，不求层序。"""
import unittest
from fractions import Fraction


# 上侧沿全边从左到右。下侧沿右半边从右到左，图上 3 单位对应原纸 6 单位。
# 两图各以自己的读边方向为 0°，逆时针量向部件内部的射线。
UPPER = {8: [(60, "V")], 10: [(30, "M"), (90, "M"), (150, "V")]}
LOWER = {2: [(60, "V")], 1: [(90, "M")]}


def check_example(upper, lower):
    mapped = {12 - 6 * Fraction(d, 3): [(a + 180, fold) for a, fold in rays]
              for d, rays in lower.items()}
    if upper.keys() != mapped.keys():
        raise ValueError("落点")
    result = {}
    for x, top in upper.items():
        bottom = mapped[x]
        if (not top or not bottom or any(not 0 < a < 180 for a, _ in top)
                or any(not 180 < a < 360 for a, _ in bottom)):
            raise ValueError("射线侧别")
        angles, folds = zip(*sorted(top + bottom))
        if len(set(angles)) != len(angles) or set(folds) - {"M", "V"}:
            raise ValueError("重线或未知山谷")
        if len(angles) == 2:
            if angles[1] - angles[0] != 180 or folds[0] != folds[1]:
                raise ValueError("直通")
            result[x] = "直通"
        elif len(angles) == 4:
            if abs(folds.count("M") - folds.count("V")) != 2:
                raise ValueError("山谷数")
            sectors = tuple((b - a) % 360 for a, b in zip(angles, angles[1:] + angles[:1]))
            if sum(sectors[::2]) != 180 or sum(sectors[1::2]) != 180:
                raise ValueError("交替角和")
            result[x] = sectors
        else:
            raise ValueError("超出示例范围")
    return result


class TestModuleInterface(unittest.TestCase):
    def test_reverse_half_edge_and_three_plus_one(self):
        self.assertEqual(check_example(UPPER, LOWER), {8: "直通", 10: (60, 60, 120, 120)})

    def test_same_count_wrong_position(self):
        with self.assertRaisesRegex(ValueError, "落点"):
            check_example(UPPER, {2: LOWER[2], Fraction(3, 2): LOWER[1]})

    def test_straight_requires_opposite_rays_with_same_fold(self):
        for ray in [(60, "M"), (61, "V")]:
            with self.subTest(ray=ray), self.assertRaisesRegex(ValueError, "直通"):
                check_example(UPPER, {2: [ray], 1: LOWER[1]})

    def test_three_plus_one_wrong_sectors(self):
        with self.assertRaisesRegex(ValueError, "交替角和"):
            check_example(UPPER, {2: LOWER[2], 1: [(100, "M")]})

    def test_valid_sectors_wrong_fold_count(self):
        with self.assertRaisesRegex(ValueError, "山谷数"):
            check_example(UPPER, {2: LOWER[2], 1: [(90, "V")]})


if __name__ == "__main__":
    unittest.main()
