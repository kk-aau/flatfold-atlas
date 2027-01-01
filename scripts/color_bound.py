"""给定投影分区与原稿交叠面积，精确计算固定几何下的双色错色下界。"""
from fractions import Fraction

if __package__:
    from .fold_numbers import number, rational
else:
    from fold_numbers import number, rational


EXAMPLE = {"cells": [
    {"area": 1, "ink": "1/8", "top": 1},
    {"area": 1, "ink": "7/8", "top": 1},
    {"area": 1, "ink": 1, "top": 0, "allowed": [0]},
]}
SCOPE = ("只对所给正面积分区及已证的颜色限制成立。假定各区互斥且穷尽投影，区内顶色恒定。"
         "未核实输入几何、供纸或层序，未证明下界能取到，也不限制改折后的解。")


def _color(v):
    return type(v) is int and v in (0, 1)


def analyze(data):
    """group 可标出必须同顶色的分区，省略时各区独立。top 对所有分区全给或全省。"""
    if not isinstance(data, dict) or set(data) != {"cells"}:
        raise ValueError("须提供 cells 数组")
    cells = data["cells"]
    if not isinstance(cells, list) or not cells:
        raise ValueError("cells 须含至少一个正面积分区")
    groups = {}
    total = target = intrinsic = missing = extra = Fraction(0)
    mixed, tops = [], 0
    for i, cell in enumerate(cells):
        if (not isinstance(cell, dict)
                or not {"area", "ink"} <= cell.keys() <= {"area", "ink", "allowed", "group", "top"}):
            raise ValueError(f"分区 {i} 须含 area、ink，可附 allowed、group、top")
        a = rational(cell["area"], "分区面积", positive=True)
        b = rational(cell["ink"], "目标墨面积")
        if not 0 <= b <= a:
            raise ValueError(f"分区 {i} 的 ink 须在 0 与 area 之间")
        allowed = cell.get("allowed", [0, 1])
        if (not isinstance(allowed, list) or not allowed or not all(map(_color, allowed))
                or len(allowed) != len(set(allowed))):
            raise ValueError(f"分区 {i} 的 allowed 须为不重复的 0、1 子集")
        if "group" in cell and (not isinstance(cell["group"], str) or not cell["group"].strip()):
            raise ValueError(f"分区 {i} 的 group 须为非空字符串")
        key = cell.get("group", i)
        g = groups.setdefault(key, dict(ids=[], cost=[Fraction(0), Fraction(0)], allowed={0, 1}))
        g["ids"].append(i)
        g["allowed"].intersection_update(allowed)
        g["cost"][0] += b
        g["cost"][1] += a - b
        if "top" in cell:
            top = cell["top"]
            if not _color(top) or top not in allowed or top != g.setdefault("top", top):
                raise ValueError(f"分区 {i} 的实测顶色不符或违反同色限制")
            tops += 1
            missing += b if top == 0 else 0
            extra += a - b if top == 1 else 0
        total += a
        target += b
        intrinsic += min(b, a - b)
        if 0 < b < a:
            mixed.append({"id": i, "floor": number(min(b, a - b))})
    if tops not in (0, len(cells)):
        raise ValueError("实测 top 须逐区提供或全部省略")
    base = dict(scope=SCOPE, area=number(total), target=number(target),
                geometric_floor=number(intrinsic), mixed=mixed)
    conflicts = [g["ids"] for g in groups.values() if not g["allowed"]]
    if conflicts:
        return dict(base, status="conflict", conflicts=conflicts, summary="同色组没有共同允许的顶色。")
    lower = sum(min(g["cost"][v] for v in g["allowed"]) for g in groups.values())
    if tops:
        base.update(missing=number(missing), extra=number(extra), error=number(missing + extra),
                    above_floor=number(missing + extra - lower))
    return dict(base, lower_bound=number(lower), status="positive" if lower else "undecided",
                summary=(f"固定分区和已给限制下至少错色 {number(lower)} 面积单位。"
                         if lower else "下界为零，仍须验证整纸和层序。"))
