"""用完整未删列矩阵和有理正交化独立检验指定姿态。"""
from fractions import Fraction as F
from itertools import combinations, permutations
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from bar_pose import EXAMPLE, analyze, pose


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def full_matrix(pts, edges):
    rows = []
    for i,j in edges:
        rows.append([F((p==i)-(p==j))*(F(pts[i][k])-F(pts[j][k]))
                     for p in range(len(pts)) for k in (0,1)])
    return rows


def rank(rows):
    orthogonal = []
    for v in rows:
        for w in orthogonal:
            t = dot(w,v) / dot(w,w)
            v = [x-t*y for x,y in zip(v,w)]
        if any(v):
            orthogonal.append(v)
    return len(orthogonal)


class BarPoseTest(unittest.TestCase):
    def check(self, pts, edges):
        result = pose(pts, edges)
        rows = full_matrix(pts,edges)
        r = rank(rows)
        self.assertEqual(result["rank"], r)
        self.assertGreaterEqual(result["generic_rank"], r)
        self.assertEqual(result["infinitesimal_dof"], 2*len(pts)-3-r)
        self.assertEqual(result["stress_dimension"], len(edges)-r)
        velocity, stress = result["velocity_witness"], result["stress_witness"]
        self.assertEqual(velocity is None, result["infinitesimal_dof"]==0)
        self.assertEqual(stress is None, len(edges)==r)
        if velocity is not None:
            v = [F(x) for pair in velocity for x in pair]
            self.assertEqual(len(v),2*len(pts))
            self.assertTrue(any(v))
            self.assertTrue(all(dot(row,v)==0 for row in rows))
            self.assertEqual(v[:2],[0,0])
            self.assertEqual(v[-1 if pts[0][0]!=pts[-1][0] else -2],0)
        if stress is not None:
            w = list(map(F,stress))
            self.assertEqual(len(w),len(edges))
            self.assertTrue(any(w))
            self.assertTrue(all(dot(c,w)==0 for c in zip(*rows)))
        return result

    def test_flat_or_not(self):
        sample = analyze(EXAMPLE)
        self.assertEqual((sample["generic_rank"],sample["rank"],sample["rank_drop"]), (3,2,1))
        for pts in permutations([[0,0],[0,1],[0,2]]):
            self.check(list(pts), EXAMPLE["edges"])
        near = self.check([[0,0],[1,"1/"+str(10**70)],[2,0]],EXAMPLE["edges"])
        self.assertEqual(near["status"], "infinitesimally_rigid")

    def test_graphs_on_three_configurations(self):
        for pts in ([[0,0],[0,1],[1,1],[1,0]], [[0,0],[1,0],[2,0],[3,0]],
                    [[0,0],[3,0],[0,3],[1,1]]):
            edges = [list(e) for e in combinations(range(4),2)]
            for mask in range(64):
                self.check(pts,[e for i,e in enumerate(edges) if (mask >> i) & 1])

    def test_bad_data(self):
        for case in [None, {}, EXAMPLE | {"n":3}, {"points":[[0,0],[0,0]],"edges":[]},
                     {"points":[[0,0],[1,False]],"edges":[]}, EXAMPLE | {"edges":[[0,1],[1,0]]},
                     EXAMPLE | {"edges":[[1,1]]}, EXAMPLE | {"edges":[[0,3]]}]:
            with self.assertRaises(ValueError):
                analyze(case)


if __name__ == "__main__":
    unittest.main()
