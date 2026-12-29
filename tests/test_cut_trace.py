"""一刀剪逆像、区间覆盖与输入边界。"""
from fractions import Fraction
from itertools import product
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from cut_trace import EXAMPLE, analyze, trace


def identity(points):
    return {"source": points, "folded": points}


class TestCutTrace(unittest.TestCase):
    def test_overlaid_faces_and_short_targets(self):
        good = analyze(EXAMPLE)
        self.assertEqual(good["status"], "valid")
        self.assertEqual(good["actual"], EXAMPLE["target"])
        self.assertEqual(good["repeated"], [])
        partial = [[[1, 1], [1, 2]], [[3, 1], [3, 2]]]
        bad = analyze(dict(EXAMPLE, target=partial))
        self.assertEqual(bad["status"], "conflict")
        self.assertEqual(bad["matched"], partial)
        self.assertEqual(bad["missing"], [])
        self.assertEqual(bad["extra"], [[[x, y], [x, y+1]] for x in (1, 3) for y in (0, 2)])

    def test_edge_and_shared_seam(self):
        seam = [[2, 3], [2, 0]]
        result = trace(EXAMPLE["faces"], seam, [seam, [[2, 1], [2, 2]]])
        self.assertEqual([h["kind"] for h in result["hits"]], ["edge", "edge"])
        self.assertEqual(result["actual"], [seam[::-1]])
        self.assertEqual(result["repeated"], result["actual"])
        self.assertEqual(result["target_repeated"], [[[2, 1], [2, 2]]])
        self.assertEqual(result["status"], "valid")

    def test_duplicate_face_keeps_provenance(self):
        face = EXAMPLE["faces"][0]
        first = EXAMPLE["target"][:1]
        result = trace([face, face], EXAMPLE["line"], first)
        self.assertEqual(len(result["hits"]), 2)
        self.assertEqual(result["actual"], first)
        self.assertEqual(result["repeated"], first)
        self.assertEqual(result["status"], "valid")

    def test_subdivided_edge_and_isolated_contacts(self):
        faces = [identity([[0, 0], [1, 0], [2, 0], [2, 2], [0, 2]])]
        self.assertEqual(trace(faces, [[2, 0], [1, 0]], [])["extra"], [[[0, 0], [2, 0]]])
        for x, expected in [(0, "touch"), (-1, "miss")]:
            result = trace(faces, [[x, 0], [x+1, -1]], [])
            self.assertEqual(result["hits"][0]["kind"], expected)
            self.assertEqual(result["actual"], [])
        diag = [[2, 0], [0, 2]]
        result = trace(faces, diag, [[[0, 2], [1, 1]], [[2, 0], [1, 1]]])
        self.assertEqual(result["matched"], [diag[::-1]])
        self.assertEqual(result["target_repeated"], [])

    def test_crossing_and_parallel_gaps(self):
        faces = [identity([[0, 0], [4, 0], [4, 2], [0, 2]])]
        tiny = "100000000000000000001/100000000000000000000"
        target = [[[0, 1], [1, 1]], [[tiny, 1], [4, 1]], [[3, 0], [3, 2]], [[0, tiny], [4, tiny]]]
        result = trace(faces, [[0, 1], [1, 1]], target)
        self.assertEqual(result["extra"], [[[1, 1], [tiny, 1]]])
        self.assertCountEqual(result["missing"], target[2:])
        json.dumps(result, allow_nan=False)

    def test_49_chords_under_oblique_reflection(self):
        # 直接变换已知端点，反查矩形中的弦，覆盖沿边、穿顶点和一般斜率。
        def reflect(x, y):
            return [str(Fraction(3*x + 4*y, 5)), str(Fraction(4*x - 3*y, 5))]

        ring = [[0, 0], [5, 0], [5, 6], [0, 6]]
        faces = [{"source": ring, "folded": [reflect(*p) for p in ring]}]
        for i, j in product(range(7), repeat=2):
            result = trace(faces, [reflect(5, j), reflect(0, i)], [])
            self.assertEqual(result["actual"], [[[0, i], [5, j]]])

    def test_equal_sides_do_not_certify_isometry(self):
        face = {"source": [[0, 0], [5, 0], [5, 5], [0, 5]],
                "folded": [[0, 0], [5, 0], [8, 4], [3, 4]]}
        result = trace([face], EXAMPLE["line"], [])
        self.assertEqual(result["status"], "conflict")
        self.assertEqual(result["vertices"], [0, 2])
        self.assertEqual(result["squared_distances"], [50, 80])
        self.assertNotIn("actual", result)

    def test_invalid_shape_and_schema(self):
        face = EXAMPLE["faces"][0]
        for bad in [None, [], {}, dict(EXAMPLE, typo=1), dict(EXAMPLE, faces=[]),
                    dict(EXAMPLE, faces=[dict(face, typo=1)]), dict(EXAMPLE, faces=[{"folded": []}]),
                    dict(EXAMPLE, faces=[dict(face, source=face["source"][:3])]),
                    dict(EXAMPLE, faces=[identity([[0, 0], [1, 0], [2, 0]])]),
                    dict(EXAMPLE, faces=[identity([[0, 0], [3, 0], [1, 1], [0, 3]])]),
                    dict(EXAMPLE, faces=[identity([[0, 0], [1, 1], [0, 1], [1, 0]])]),
                    dict(EXAMPLE, line=[[1, 2]]), dict(EXAMPLE, target=None),
                    dict(EXAMPLE, target=[[[1, 1], [1, 1]]])]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                analyze(bad)
        for value in (True, 1.0, float("inf"), float("nan"), {}, [], "1/0", "1.2", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                analyze(dict(EXAMPLE, line=[[value, 0], [0, 1]]))


if __name__ == "__main__":
    unittest.main()
