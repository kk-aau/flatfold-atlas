"""单元格展开的覆盖见证、角接触反例与全部六连方差分。"""

import json
import sys
import unittest
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from box_net import EXAMPLE, analyze


def canonical(shape):
    """按正方形八种对称和整体平移去重。"""
    def shift(points):
        left = min(x for x, y in points)
        bottom = min(y for x, y in points)
        return tuple(sorted((x-left, y-bottom) for x, y in points))

    return min(shift([(a*y, b*x) if swap else (a*x, b*y) for x, y in shape])
               for a, b, swap in product((-1, 1), (-1, 1), (False, True)))


def hexominoes():
    shapes = {((0, 0),)}
    for _ in range(5):
        shapes = {canonical((*shape, p)) for shape in shapes for x, y in shape
                  for p in [(x+1, y), (x-1, y), (x, y+1), (x, y-1)] if p not in shape}
    return shapes


def cube_by_normals(shape):
    """独立判据。立方体相邻格一定跨棱，按正负轴编号转动局部坐标架。"""
    pending = [(shape[0], (1, 2, 3))]
    frames = {}
    while pending:
        p, frame = pending.pop()
        if p not in shape:
            continue
        if p in frames:
            if frames[p] != frame:
                return False
            continue
        frames[p] = frame
        x, y = p
        u, v, n = frame
        pending.extend([((x+1, y), (-n, v, u)), ((x-1, y), (n, v, -u)),
                        ((x, y+1), (u, -n, v)), ((x, y-1), (u, n, -v))])
    return len({n for u, v, n in frames.values()}) == 6


class TestBoxNet(unittest.TestCase):
    def check_coverage(self, cells, result):
        # 独立地从返回顶点重建所有单位格，倍增坐标避免半整数。
        points = {(x, y): (a, b, c) for x, y, a, b, c in result["vertices"]}
        self.assertEqual(len(points), len(result["vertices"]))
        box = result["box"]
        expected = {p for p in product(*(range(2*s+1) for s in box))
                    if sum(k % 2 for k in p) == 2
                    and any(k in (0, 2*s) for k, s in zip(p, box))}
        for x, y in cells:
            corners = [points[x+i, y+j] for i, j in [(0, 0), (1, 0), (1, 1), (0, 1)]]
            self.assertEqual(len(set(corners)), 4)
            for p, q in zip(corners, corners[1:] + corners[:1]):
                self.assertEqual(sum(abs(a-b) for a, b in zip(p, q)), 1)
            twice_center = tuple(a+b for a, b in zip(corners[0], corners[2]))
            self.assertIn(twice_center, expected)
            expected.remove(twice_center)
        self.assertFalse(expected)

    def test_all_free_hexominoes(self):
        shapes = hexominoes()
        self.assertEqual(len(shapes), 35)
        count = 0
        for shape in shapes:
            cells = list(map(list, shape))
            answer = analyze({"cells": cells, "boxes": [[1, 1, 1]]})
            valid = answer["status"] == "feasible"
            self.assertEqual(valid, cube_by_normals(shape), shape)
            if valid:
                count += 1
                self.check_coverage(cells, answer["results"][0])
            else:
                self.assertEqual(answer["results"][0]["tried"], 24)
        self.assertEqual(count, 11)

    def test_two_boxes_and_transformed_paper(self):
        for cells in [EXAMPLE["cells"], [[y-10, x+5] for x, y in reversed(EXAMPLE["cells"])]]:
            answer = json.loads(json.dumps(analyze(dict(EXAMPLE, cells=cells))))
            self.assertEqual(answer["status"], "feasible")
            self.assertEqual(len(answer["results"]), 2)
            self.assertTrue(any(item["tried"] > 1 for item in answer["results"]))
            for item in answer["results"]:
                self.check_coverage(cells, item)

    def test_same_area_overlap_and_wrong_area(self):
        cells = [[x, 0] for x in range(6)]
        item = analyze({"cells": cells, "boxes": [[1, 1, 1]]})["results"][0]
        self.assertEqual(item["failures"], {"overlap": 24})
        answer = analyze(dict(EXAMPLE, boxes=[[1, 1, 5], [1, 1, 1]]))
        self.assertEqual(answer["status"], "infeasible")
        self.assertEqual(answer["results"][0]["status"], "feasible")
        self.assertEqual(answer["results"][1]["reason"], "area")
        self.assertEqual(answer["results"][1]["tried"], 0)

    def test_corner_contact_cannot_split(self):
        cells = [[0, 0], [-1, 0], [-2, 0], [-2, -1], [-1, 1],
                 [-1, 2], [0, -1], [0, -2], [-1, -2], [-1, 3]]
        item = analyze({"cells": cells, "boxes": [[1, 1, 2]]})["results"][0]
        self.assertEqual(item["status"], "infeasible")
        self.assertEqual(item["failures"], {"overlap": 32, "vertex": 8})
        conflict = item["conflicts"]["vertex"]
        self.assertEqual(tuple(conflict["vertex"]), (-1, -1))
        self.assertNotEqual(*conflict["images"])

    def test_two_paths_around_a_hole(self):
        cells = [[x, y] for x in range(3) for y in range(3) if (x, y) != (1, 1)]
        cells.extend([x, 0] for x in range(3, 17))
        result = analyze({"cells": cells, "boxes": [[1, 2, 3]]})["results"][0]
        self.assertEqual(result["tried"], 88)
        self.assertEqual(sum(result["failures"].values()), 88)
        self.assertNotEqual(*result["conflicts"]["cycle"]["poses"])

    def test_invalid_input(self):
        for data in [None, {}, {"cells": [[1, 1]]}, dict(EXAMPLE, cuts=[]),
                     *(dict(EXAMPLE, cells=c) for c in (
                         None, [], [0], [[0]], [[1, 2], [1, 2]], [[0, 0], [1, 1]],
                         [[1.0, 0]], [[True, 0]], [[float("nan"), 0]])),
                     *(dict(EXAMPLE, boxes=b) for b in (
                         [], [1], [[0, 2, 3]], [[1, -2, 3]], [[True, 1, 1]],
                         [[1, 2]], [["1", 1, 1]], [[1, 2, float("inf")]]))]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                analyze(data)


if __name__ == "__main__":
    unittest.main()
