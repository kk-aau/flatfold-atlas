"""统一命令行、脚本导入和跨模块的复算。"""
from copy import deepcopy
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import folding as api


class FoldingTest(unittest.TestCase):
    def invoke(self, *args, raw=b"", ok=True):
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT/"scripts"/"folding.py"), *args],
                              input=raw, capture_output=True, cwd=ROOT.parent)
        err = proc.stderr.decode("utf-8")
        self.assertEqual(proc.returncode, 0 if ok else 2, err)
        if ok:
            self.assertEqual(err, "")
            return json.loads(proc.stdout.decode("utf-8"))
        self.assertEqual(proc.stdout, b"")
        self.assertNotIn("Traceback", err)
        return err

    def test_script_and_package_agree(self):
        listing = self.invoke("--list")
        self.assertEqual({r["name"] for r in listing}, set(api.METHODS) | set(api.PLANS))
        for item in listing:
            key = item["name"]
            with self.subTest(key=key):
                self.assertTrue(item["lectures"])
                case = self.invoke(key, "--template")
                copy = deepcopy(case)
                self.assertEqual(case, api.example(key))
                out = api.run(key, case)
                self.assertEqual(case, copy)
                for field in ("status", "scope", "summary"):
                    self.assertIsInstance(out[field], str)
                    self.assertTrue(out[field])
                self.assertEqual(self.invoke(key, "--example"), json.loads(json.dumps(out)))
                for invalid in (dict(case, extra=7), None, [], {}, "x"):
                    with self.assertRaises(ValueError):
                        api.run(key, invalid)
                if item["kind"] == "method":
                    self.assertTrue((ROOT/"methods"/(key.replace("_", "-")+".md")).is_file())

    def test_plan_vertex_map_and_bad_selection(self):
        data = api.example("plan_vertex")
        out = api.plan_vertex(data)
        self.assertEqual(out["marks"], "MMVFMF")
        self.assertEqual(out["folds"], [-180,-180,180,0,-180,0])
        self.assertEqual(out["pose"]["status"], "closed")
        self.assertEqual(out["remaining"], [0,4])
        self.assertEqual(out["steps"][0]["pair"], [1,2])
        self.assertEqual(api.run("vertex_fold", data)["reason"], "angle_sum")
        failed = api.plan_vertex({"angles": [120,120,120]})
        self.assertEqual(failed["status"], "infeasible")
        self.assertNotIn("marks", failed)
        limited = api.plan_vertex(dict(data, max_states=1))
        self.assertEqual(limited["status"], "unknown")
        self.assertNotIn("marks", limited)
        with self.assertRaises(ValueError):
            api.plan_vertex(dict(data, marks="MVMMMV"))

    def test_active_and_inactive_wrap_across_zero(self):
        # 枚举 8 个整 45° 方向的子集。即使首条射线留平，也能按原编号重放。
        flat_first = False
        for n in range(2,9):
            for subset in combinations(range(1,8), n-1):
                angles = [45*(b-a) for a,b in zip((0,)+subset,subset+(8,))]
                result = api.plan_vertex({"angles":angles})
                if result["status"] == "infeasible":
                    continue
                self.assertEqual(result["status"], "feasible")
                self.assertEqual(result["pose"]["status"], "closed")
                active = [i for i,m in enumerate(result["marks"]) if m != "F"]
                flat_first |= active[0] != 0
                merged = [sum((angles*2)[a:b]) for a,b in zip(active,active[1:]+[active[0]+n])]
                self.assertEqual(merged, result["selection"]["merged_angles"])
                self.assertEqual(sorted([i for s in result["steps"] for i in s["pair"]] +
                                        result["remaining"]), active)
                self.assertEqual(api.run("vertex_fold", {"angles":merged,
                    "marks":result["marks"].replace("F","")})["status"], "feasible")
        self.assertTrue(flat_first)

    def test_plan_tree_recovers_limit_and_repair(self):
        data = api.example("plan_tree")
        over = api.plan_tree(data)
        self.assertEqual(over["status"], "infeasible")
        self.assertEqual(over["layout"]["scale_bound"], "6/7")
        self.assertEqual(over["layout"]["violations"], [["A","C"],["B","D"]])
        fit = api.plan_tree(dict(data, scale="6/07", reference="C"))
        self.assertEqual(fit["status"], "feasible")
        self.assertEqual(len(fit["layout"]["tight_paths"]), 2)
        del data["scale"]
        self.assertEqual(api.plan_tree(data)["status"], "bound")
        data["rivers"][0]["width"] = 1
        self.assertEqual(api.plan_tree(dict(data, scale=1))["status"], "feasible")
        data["rivers"].append({"side":["A","C"],"width":1})
        conflict = api.plan_tree(data)
        self.assertEqual(conflict["status"], "conflict")
        self.assertNotIn("layout", conflict)
        with self.assertRaises(ValueError):
            api.plan_tree(dict(data, points={}))
        with self.assertRaises(ValueError):
            api.plan_tree(dict(data, scale=False))

    def test_bom_stdin_and_file_with_spaces(self):
        raw = json.dumps(api.example("plan_vertex")).encode("utf-8-sig")
        expected = self.invoke("plan_vertex", "--input", "-", raw=raw)
        utf16 = raw.decode("utf-8-sig").encode("utf-16")
        self.assertEqual(self.invoke("plan_vertex", "--input", "-", raw=utf16), expected)
        with TemporaryDirectory() as td:
            case = Path(td)/"折点 测试.json"
            case.write_bytes(raw)
            self.assertEqual(self.invoke("plan_vertex", "--input", str(case)), expected)
            self.assertEqual(case.read_bytes(), raw)
        self.assertEqual(expected["marks"], "MMVFMF")

    def test_decimal_rounding_never_claims_exact_closure(self):
        for decimal in ("1e-700", "90.00000000000000001"):
            raw = ('{"angles":[180,180],"folds":['+decimal+',0]}').encode()
            self.invoke("vertex_pose","--input","-",raw=raw,ok=False)

    def test_no_partial_json_on_bad_input(self):
        for raw in [b'{"angles":[180,180],"angles":[120,240]}', b'{"angles":[1e800,0]}',
                    b'{"angles":[NaN,Infinity]}', b'null', b'{', b'\xff']:
            self.invoke("plan_vertex", "--input", "-", raw=raw, ok=False)
        for args in [("--example",), ("abc","--example"), ("plan_tree","--list"),
                     ("plan_vertex","--example","--template"), ("../module","--template")]:
            self.invoke(*args, ok=False)
        if getattr(sys, "get_int_max_str_digits", lambda: 0)() == 4300:
            huge = b'{"edges":[["A","B",1]],"points":{"A":[0,0],"B":[' + b"9"*2200 + b',0]}}'
            self.invoke("tree_scale","--input","-",raw=huge,ok=False)


if __name__ == "__main__":
    unittest.main()
