"""折形谱的几何折叠计算入口。可从命令行或 scripts.folding.run 调用。"""
import argparse
from copy import deepcopy
from decimal import Decimal
from importlib import import_module
import json
from math import isfinite
from pathlib import Path
import sys


# 只从固定清单选模块。编号为 MIT 6.849（2010 秋）中相关的讲次。
METHODS = {
    "strip_crimp": ([2], "按原折点编号消去不等宽纸带的端折与夹褶"),
    # 讲次仅关联纸带与全局平折主题，折口分段统计来自本库的双色纸试算。
    "fold_enclosure": ([2, 5], "按给定层序查折口夹层与嵌套，分开统计原纸同向折"),
    # 固定分区的双色下界为本库推导，讲次只指向整体平折问题。
    "diamond_core": ([5], "由方心边长和纸幅定位十二条折线，计算来纸与分区厚度"),
    "color_bound": ([5], "按投影分区计算双色错色下界，定位只换层序无法修复的色界"),
    "vertex_fold": ([3], "检查单内点全折山谷串，或构造一组可行山谷"),
    "vertex_rays": ([3], "从无序折痕向量精确检查任意方向的平纸内点"),
    "cp_vertices": ([3, 5], "按原顶点与边号筛查已拆分折痕图的所有内点"),
    "hinge_subset": ([5], "允许留平时，寻找可折的非空射线组"),
    "vertex_pose": ([3, 8, 11], "核对指定空间折角的一帧是否闭合"),
    "river_tree": ([6], "从叶长和河流分割恢复带权树"),
    "tree_scale": ([4, 6], "计算固定叶位的尺度上界并找出限制叶对"),
    "cut_trace": ([7], "在允许剪切时，沿已折凸面反查直刀线的原纸痕迹"),
    "bar_rigidity": ([9], "计算二维杆系的泛型刚度秩与冗余边"),
    "bar_pose": ([9, 10], "比较指定坐标处的无穷小运动和杆图泛型刚度"),
    "slender_chain": ([12], "检查铰接多边形相对基杆的弱细长性"),
    "triangle_strip": ([14], "依给定面序把三角面展开为点铰链条"),
    "edge_glue": ([16], "寻找简单多边形的等长整边反向粘合"),
    "box_net": ([17], "检查同一格纸样能否覆盖多个指定长方体"),
    "cone_chain": ([18], "沿圆锥方向构造给定转角的空间杆链"),
}
PLANS = {
    "plan_vertex": ([3, 5, 8], "选线、配山谷、还原原编号，再检查平折终态姿态"),
    "plan_tree": ([4, 6], "从河流分割恢复树，再检查纸上叶位和尺度"),
}


def _module(name):
    if name not in METHODS:
        raise ValueError("未知算法，请用 --list 查看可用名称")
    return import_module(f".{name}", __package__) if __package__ else import_module(name)


def example(name):
    """返回可直接修改的独立输入。"""
    if name == "plan_vertex":
        return example("hinge_subset")
    if name == "plan_tree":
        return dict(example("river_tree"), points={"A": [0, 0], "B": [0, 2],
                                                   "C": [3, 0], "D": [3, 2]}, scale=1)
    return deepcopy(_module(name).EXAMPLE)


def plan_vertex(data):
    """选取一组可用铰线，保留合并前的每个射线编号。"""
    selected = run("hinge_subset", data)
    result = dict(status=selected["status"], summary=selected["summary"], selection=selected,
                  scope="平纸单内点，允许任意射线留平且山谷未定。未检验整纸层序、自交或运动。")
    if selected["status"] != "feasible":
        return result

    active = selected["active_rays"]
    merged = selected["merged_angles"]
    assignment = run("vertex_fold", {"angles": merged})
    if assignment["status"] != "feasible":
        return dict(result, status="unknown", summary="所选射线未恢复出山谷串，需复查。",
                    assignment=assignment)
    marks = ["F"] * len(data["angles"])
    for i, mark in zip(active, assignment["marks"]):
        marks[i] = mark
    # 把消褶轨迹也还原到原编号，避免把合并后的下标发给下一个部件。
    replay = run("vertex_fold", {"angles": merged, "marks": assignment["marks"]})
    if replay["status"] != "feasible":
        return dict(result, status="unknown", summary="恢复出的山谷串未通过指定山谷复算。",
                    assignment=assignment, replay=replay)
    steps = [dict(s, pair=[active[i] for i in s["pair"]], at=active[s["at"]])
             for s in replay["steps"]]
    folds = [{"F": 0, "M": -180, "V": 180}[m] for m in marks]
    pose = run("vertex_pose", {"angles": data["angles"], "folds": folds})
    result.update(marks="".join(marks), folds=folds, steps=steps, pose=pose,
                  remaining=[active[i] for i in replay["remaining"]])
    if pose["status"] in ("open", "outside_tolerance"):
        return dict(result, status="unknown", summary="角环消褶与空间姿态复核不一致，需复查。")
    result["summary"] = f"按原编号可取 {result['marks']}，F 留平。{pose['summary']}"
    return result


def plan_tree(data):
    """河流不相容时停在分割冲突，间距不够时给出具体叶对。"""
    required = {"leaves", "rivers", "points"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"reference", "scale"}:
        raise ValueError("须提供 leaves、rivers、points，可选 reference 和 scale")
    tree = run("river_tree", {k: data[k] for k in ("leaves", "rivers", "reference") if k in data})
    result = dict(status=tree["status"], summary=tree["summary"], tree=tree,
                  scope="只检查带权树的相容性与同一凸纸上固定叶位的距离约束。未生成 CP 或优化叶位。")
    layout = {k: data[k] for k in ("points", "scale") if k in data}
    if tree["status"] != "valid":
        # 即使河流相冲，也不能把坏坐标或错误单位当作有效输入。
        _module("tree_scale").validate_layout(set(data["leaves"]), **layout)
        return result
    checked = run("tree_scale", dict(layout, edges=tree["edges"]))
    return dict(result, status=checked["status"], summary=checked["summary"], layout=checked)


def run(name, data):
    """输入与返回值均为字典。几何反例属于正常结果，输入错误抛出 ValueError。"""
    if name == "plan_vertex":
        return plan_vertex(data)
    if name == "plan_tree":
        return plan_tree(data)
    return _module(name).analyze(data)


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"JSON 字段重复 {key!r}")
        out[key] = value
    return out


def _finite(token):
    value = float(token)
    if not isfinite(value):
        raise ValueError("JSON 中不接受非有限数或浮点溢出")
    if Decimal(token) != Decimal(str(value)):
        raise ValueError("小数会被舍入或下溢，请缩短小数或在支持的字段使用分数字符串")
    return value


def _read(path):
    raw = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    return json.loads(raw.decode(encoding), object_pairs_hook=_pairs,
                      parse_float=_finite, parse_constant=_finite)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("name", nargs="?", help="算法名或组合流程名")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true", help="列出算法及组合流程")
    group.add_argument("--template", action="store_true", help="仅输出示例输入 JSON")
    group.add_argument("--example", action="store_true", help="计算内置示例")
    group.add_argument("--input", metavar="FILE", help="读取 UTF-8 或带 BOM 的 UTF-16 JSON，- 表示标准输入")
    args = parser.parse_args(argv)
    if args.list == (args.name is not None):
        parser.error("单独使用 --list，或给出名称并选择 --template、--example、--input 之一")
    try:
        if args.list:
            result = [{"name": key, "kind": "plan" if key in PLANS else "method",
                       "lectures": lectures, "summary": summary}
                      for key, (lectures, summary) in (METHODS | PLANS).items()]
        elif args.template:
            result = example(args.name)
        else:
            data = example(args.name) if args.example else _read(args.input)
            result = run(args.name, data)
        # 先完整序列化再输出。超长整数、无穷值等不能留下看似可用的残缺 JSON。
        payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        sys.stdout.buffer.write(payload.encode("utf-8"))
    except (ValueError, ArithmeticError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
