"""局部折口与原纸截线分开核验。运行 python -B tests/test_fold_enclosure.py。"""
from copy import deepcopy
from itertools import combinations
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.fold_enclosure import EXAMPLE, analyze


def group(stack, pairs, through=(), ends=()):
    return dict(stack=list(stack), folds=[list(p) for p in pairs],
                through=list(through), ends=list(ends))


def arrangements(positions):
    """首张纸可贯穿、终止，或与任一后续纸面成对。"""
    if not positions:
        yield [], [], []
        return
    first, *rest = positions
    for pairs, through, ends in arrangements(rest):
        yield pairs, [first]+through, ends
        yield pairs, through, [first]+ends
    for i, other in enumerate(rest):
        for pairs, through, ends in arrangements(rest[:i]+rest[i+1:]):
            yield [(first, other)]+pairs, through, ends


class FoldEnclosureTest(unittest.TestCase):
    def test_old_window(self):
        r = analyze(EXAMPLE)
        self.assertEqual(r["status"], "locally_valid")
        records = r["trace"]["events"]
        self.assertEqual("".join(x["mark"] for x in records), "MMMV")
        self.assertEqual([x["inside"] for x in records], [3, 0, 5, 0])
        self.assertEqual([r["max_inside"], r["max_nesting"]], [5, 3])
        self.assertEqual(r["trace"]["max_close_run"], 3)
        # 竖折 CE 虽未出现在截线的平行折痕中，却在第一组嵌套最深处。
        nested = r["contacts"][0]["folds"]
        self.assertEqual([x["span"] for x in nested], [[1, 7], [2, 6], [3, 5]])
        self.assertEqual([x["nesting"] for x in nested], [1, 2, 3])
        self.assertEqual([x["inside"] for x in nested], [5, 3, 1])

    def test_two_revisions(self):
        # 单谷版另有一条来自方心边的折口，原纸截线只取上缘。
        a = analyze(dict(contacts=[group("ABCD", ["VAB", "VCD"])], trace=[[1, 0, 0]]))
        self.assertEqual((a["max_inside"], a["max_nesting"]), (0, 1))
        # 同一投影分区的两条不同边不能混成一组，即使层序相同。
        b = analyze(dict(contacts=[group("ABCDE", ["VBC"], "ADE"),
                                   group("ABCDE", ["MAB"], "CDE")],
                         trace=[[1, 0, 0], ["3/2", 1, 0]]))
        self.assertEqual((b["max_inside"], b["max_nesting"]), (0, 1))
        self.assertEqual(b["trace"]["max_same_run"], 1)
        self.assertEqual(b["contacts"][1]["depth"], 5)

    def test_sides_and_order(self):
        data = deepcopy(EXAMPLE)
        for g in data["contacts"]:
            g["stack"].reverse()
            for fold in g["folds"]:
                fold[1], fold[2] = fold[2], fold[1]
        r = analyze(data)
        self.assertEqual([r["max_inside"], r["max_nesting"]], [5, 3])
        self.assertEqual(r["contacts"][0]["folds"][0]["span"], [4, 10])

    def test_spacing_and_interruption(self):
        data = dict(contacts=[group("ABCDEF", ["MAB", "MCD", "MEF"])],
                    trace=[["-1/2", 0, 0], ["1/2", 0, 1], [2, 0, 2]])
        r = analyze(data)
        self.assertEqual((r["trace"]["max_same_run"], r["trace"]["max_close_run"]), (3, 2))
        self.assertEqual(r["max_inside"], 0)
        self.assertEqual(analyze(dict(data, near="3/2"))["trace"]["max_close_run"], 3)
        data["trace"].insert(1, None)
        t = analyze(data)["trace"]
        self.assertEqual((t["max_same_run"], t["max_close_run"]), (2, 1))

    def test_conflict_or_missing_data(self):
        data = deepcopy(EXAMPLE)
        g = data["contacts"][0]
        g["through"] += g.pop("ends")
        g["ends"] = []
        self.assertEqual(analyze(data)["conflicts"][0], dict(contact=0, conflict="through", face="D", fold=2))
        g = group("ABCD", ["MAC", "VBD"])
        r = analyze(dict(contacts=[g]))
        self.assertEqual(r["conflicts"][0]["conflict"], "interleaved")
        self.assertNotIn("max_inside", r)
        for error in (group("AB", ["MAA"]), group("AB", ["MAB"], "B"),
                      group("ABC", ["VAB"]), group("AB", ["VAB"], ends="C"),
                      group([1, False], [["V", 1, 0]]), group("AB", ["BAB"]),
                      group("ABB", ["MAB"]), {}, None):
            with self.subTest(error=error), self.assertRaises(ValueError):
                analyze(dict(contacts=[error]))
        for trace in ([[1, -1, 0]], [[1, 1, 2]], [[1, True, 0]], [[1, 0, 0], [2, 0, 0]],
                      [[2, 1, 0], [1, 0, 0]], [[1, 0, 0], [1, 1, 0]], [[1.2, 0, 0]], [], [None]):
            with self.subTest(trace=trace), self.assertRaises(ValueError):
                analyze(dict(EXAMPLE, trace=trace))
        with self.assertRaises(ValueError):
            analyze(dict(EXAMPLE, near=0))

    def test_against_pairwise_interval_criterion(self):
        for n in range(2, 8):
            stack = list(range(n))
            for pairs, through, ends in arrangements(stack):
                if not pairs:
                    continue
                sample = group(stack, [("V", b, a) for a, b in pairs], through, ends)
                r = analyze(dict(contacts=[sample]))
                bad = (any(a < p < b for a, b in pairs for p in through)
                       or any(a < c < b < d or c < a < d < b
                              for (a,b), (c,d) in combinations(pairs, 2)))
                self.assertEqual(r["status"] == "conflict", bad)
                if not bad:
                    self.assertNotIn("trace", r)
                    for (a,b), row in zip(pairs, r["contacts"][0]["folds"], strict=True):
                        self.assertEqual(row["inside"], b-a-1)
                        self.assertEqual(row["nesting"], 1+sum(c < a and b < d for c,d in pairs))


if __name__ == "__main__":
    unittest.main()
