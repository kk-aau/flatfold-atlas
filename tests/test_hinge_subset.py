"""独立枚举启用射线，核对半周选角、原编号和跨首尾合并。"""
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from hinge_subset import EXAMPLE, analyze, choose_hinges


def gaps(directions):
    return [b - a for a, b in zip(directions, directions[1:] + [directions[0] + 360])]


def brute_force(directions):
    # 枚举非空偶数条启用射线，直接在方向角上检查川崎条件。
    for count in range(2, len(directions) + 1, 2):
        for candidate in combinations(directions, count):
            if sum(gaps(list(candidate))[::2]) == 180:
                return True
    return False


class TestHingeSubset(unittest.TestCase):
    def test_not_all_folded(self):
        result = analyze(EXAMPLE)
        self.assertEqual(result["status"], "feasible")
        self.assertEqual(result["positive_sectors"], [0, 2, 3])
        self.assertEqual(result["active_rays"], [0, 1, 2, 4])
        self.assertEqual(result["flat_rays"], [3, 5])
        self.assertEqual(result["merged_angles"], [70, 40, 110, 140])

    def test_last_and_first_sectors_merge(self):
        result = choose_hinges([30, 180, 150])
        self.assertEqual(result["active_rays"], [1, 2])
        self.assertEqual(result["merged_angles"], [180, 180])
        self.assertEqual(choose_hinges(["180", "360/2"])["flat_rays"], [])

    def test_no_nonempty_choice(self):
        for angles in ([120, 120, 120], [90, 110, 160], [181, 179]):
            self.assertEqual(choose_hinges(angles)["status"], "infeasible")

    def test_large_denominator_and_near_miss(self):
        tiny = Fraction(1, 10**90 + 7)
        a = [str(70 + tiny), 40, str(60 - tiny), 50, 80, 60]
        result = json.loads(json.dumps(choose_hinges(a)))
        self.assertEqual(result["merged_angles"], [a[0], 40, str(110 - tiny), 140])
        a[1:3] = [str(40 - tiny), 60]
        self.assertEqual(choose_hinges(a)["status"], "infeasible")
        a[1] = 40
        with self.assertRaises(ValueError):
            choose_hinges(a)

    def test_all_patterns_on_twelve_directions(self):
        # 固定第一条朝向 0°，其余可选 30° 的正整数倍，至少再有一条。
        for count in range(1, 12):
            for rest in combinations(range(30, 360, 30), count):
                directions = [0, *rest]
                angles = gaps(directions)
                result = choose_hinges(angles)
                possible = brute_force(directions)
                self.assertEqual(result["status"], "feasible" if possible else "infeasible", angles)
                if not possible:
                    continue
                active = result["active_rays"]
                self.assertEqual(sorted(active + result["flat_rays"]), list(range(len(angles))))
                expected = gaps([directions[i] for i in active])
                self.assertEqual(result["merged_angles"], expected)
                self.assertEqual(sum(expected[::2]), 180)
                self.assertEqual(sum(expected[1::2]), 180)
                selected = set(result["positive_sectors"])
                self.assertEqual(sum(angles[i] for i in selected), 180)
                self.assertEqual(active, [i for i in range(len(angles))
                                          if (i in selected) != ((i - 1) % len(angles) in selected)])

    def test_state_budget_is_not_a_geometric_failure(self):
        limited = analyze(dict(EXAMPLE,max_states=2))
        self.assertEqual((limited["status"],limited["reason"]),("unknown","state_limit"))
        self.assertEqual(analyze(dict(EXAMPLE,max_states=100))["status"],"feasible")
        self.assertEqual(choose_hinges([180,180],max_states=1)["status"],"feasible")
        for n in (0,-1,True,2.5,None):
            with self.assertRaises(ValueError):
                analyze(dict(EXAMPLE,max_states=n))

    def test_bad_input(self):
        for data in (None, [], {}, {"angles": [180, 180], "marks": None}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                analyze(data)
        for angles in (None, "90", [], [360], [120, 120], [0, 360], [-1, 361],
                       [True, 359], [180.0, 180], [float("nan"), 180], [float("inf"), 180],
                       ["1/0", 180], ["0/3", 360], ["1e2", 260], [[], 180], ["", 180]):
            with self.subTest(angles=angles), self.assertRaises(ValueError):
                analyze({"angles": angles})


if __name__ == "__main__":
    unittest.main()
