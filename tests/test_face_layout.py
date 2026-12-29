"""面配置的端点、朝向及多路径对照。"""
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from face_layout import fit_edge, project, same_pose, second_fold


class TestFaceLayout(unittest.TestCase):
    first = (1, 1, 12)
    second = (1, 1, 17)
    edge = ((11, 11), (9, 13))
    target = ((6, 6), (4, 8))

    def test_strip_and_inverse(self):
        path = [self.first, self.second]
        for point, goal in zip(self.edge, self.target):
            self.assertEqual(second_fold(self.first, point, goal), self.second)
            self.assertEqual(project(point, path), goal)
            self.assertEqual(project(goal, path[::-1]), point)
        # 连接面和躯干延伸的两端在同一条窄带上对齐。
        self.assertEqual(project((8, 9), path), project((8, 9), path[:1]))
        self.assertEqual(project((11, 11), path), project((6, 6), path[:1]))

    def test_fit_two_points(self):
        self.assertEqual(fit_edge(self.first, self.edge, self.target), self.second)
        src = [(13, 11), (11, 13)]
        self.assertEqual(fit_edge(self.first, src, [(7, 5), (5, 7)]), (1, 1, 18))
        for dst in [[(7, 5), (4, 6)], [(5, 7), (7, 5)]]:
            with self.assertRaises(ValueError):
                fit_edge(self.first, src, dst)
        with self.assertRaises(ValueError):
            fit_edge(self.first, [src[0]] * 2, self.target)

    def test_off_by_one(self):
        path = [self.first, (1, 1, 18)]
        self.assertEqual([project(p, path) for p in self.edge], [(5, 5), (3, 7)])
        self.assertFalse(same_pose(path, [self.first, self.second]))

    def test_same_edge_wrong_side(self):
        one = [self.second]
        two = [self.first, self.second]
        self.assertEqual(tuple(project(p, one) for p in self.edge), self.target)
        self.assertEqual(project((12, 11), one), (6, 5))
        self.assertEqual(project((12, 11), two), (7, 6))
        self.assertFalse(same_pose(one, two))

    def test_signed_fraction_cli(self):
        entry = Path(__file__).resolve().parents[1] / "scripts" / "face_layout.py"
        def run(first):
            return subprocess.run(
                [sys.executable, "-B", "-X", "utf8", str(entry),
                 "--first", first, "-1/2", "-6", "--edge", "11", "11", "9", "13",
                 "--target", "6", "6", "4", "8"],
                capture_output=True, text=True, encoding="utf-8")
        good = run("-1/2")
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertIn("(-1/2, -1/2, -17/2)", good.stdout)
        bad = run("1/0")
        self.assertEqual(bad.returncode, 2)
        self.assertNotIn("Traceback", bad.stderr)

    def test_closed_paths_and_turn(self):
        x, y, diag = (1, 0, 0), (0, 1, 0), (1, -1, 0)
        self.assertTrue(same_pose([x, y], [y, x]))
        self.assertTrue(same_pose([x, y, x, y]))
        # 两条路都固定原点，翻面次数相同，旋转方向相反。
        self.assertFalse(same_pose([x, diag], [diag, x]))
        self.assertFalse(same_pose([x, diag, x, diag]))

    def test_oblique_fractional_fold(self):
        first = (-2, -1, 0)
        second = second_fold(first, (2, 1), (0, 0))
        self.assertEqual(second, (-2, -1, Fraction(-5, 2)))
        self.assertEqual(project((2, 1), [first, second]), (0, 0))
        self.assertEqual(project((1, 0), [first]), (Fraction(-3, 5), Fraction(-4, 5)))

    def test_invalid(self):
        for line in [(0, 0, 1), (1, 1, 0.1)]:
            with self.assertRaises(ValueError):
                project((1, 1), [line])
        for target in [(6, 7), (11, 11), (-1, -1)]:
            with self.assertRaises(ValueError):
                second_fold(self.first, (11, 11), target)


if __name__ == "__main__":
    unittest.main()
