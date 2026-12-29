from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from cp_vertices import EXAMPLE, analyze


class GraphTest(unittest.TestCase):
    def test_exact_graph_and_fault_position(self):
        ok = analyze(EXAMPLE)
        self.assertEqual((ok["status"], ok["checked"], ok["boundary_vertices"]),
                         ("locally_valid",1,4))
        data = deepcopy(EXAMPLE)
        data["edges"][4][2] = "V"
        fail = analyze(data)
        self.assertEqual(fail["status"], "local_conflict")
        self.assertEqual(fail["conflicts"], [{"vertex":4,"reason":"mark_count"}])
        self.assertEqual(fail["first_conflict"]["ray_to_edge"], [4,5,6,7])

    def test_shared_edge_fault(self):
        # 一条贯穿矩形纸的折痕中插入两个二度点。
        data = {"vertices": [[0,0],[1,0],[1,3],[0,3],["1/3",1],["2/3",2]],
                "edges": EXAMPLE["edges"][:4] + [[0,4,"V"], [4,5,"V"], [5,2,"V"]]}
        self.assertEqual(analyze(data)["checked"], 2)
        self.assertEqual(analyze(data)["status"], "locally_valid")
        data["edges"][5][2] = "M"
        fail = analyze(data)
        self.assertEqual([x["vertex"] for x in fail["conflicts"]], [4,5])
        self.assertIn(5, fail["first_conflict"]["ray_to_edge"])
        data["edges"][5][2] = "F"
        self.assertEqual([x["reason"] for x in analyze(data)["conflicts"]], ["single_ray"]*2)

    def test_empty_is_distinct_from_success(self):
        data = {"vertices": EXAMPLE["vertices"][:4], "edges": EXAMPLE["edges"][:4] + [[0,2,"M"]]}
        self.assertEqual(analyze(data)["status"], "no_interior")
        self.assertEqual(analyze(dict(EXAMPLE, edges=EXAMPLE["edges"][:7]))["conflicts"][0]["reason"],
                         "odd_degree")

    def test_bad_data(self):
        for edge in ([1,0,"M"], [0,3,"B"], [1,2,"U"], ["0",1,"M"],
                     [1,2], [-1,0,"V"], [0,0,"M"], [1,False,"M"]):
            with self.assertRaises(ValueError):
                analyze(dict(EXAMPLE, edges=EXAMPLE["edges"]+[edge]))
        for data in (None, dict(EXAMPLE, another=1), dict(EXAMPLE, edges=EXAMPLE["edges"][1:]),
                     dict(EXAMPLE, vertices=EXAMPLE["vertices"]+[[1,1]])):
            with self.assertRaises(ValueError):
                analyze(data)


if __name__ == "__main__":
    unittest.main()
