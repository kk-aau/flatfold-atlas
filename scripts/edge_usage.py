"""按观察侧分解双色内界。只核对给定的材料来源，不从图案猜测层序。"""
import argparse
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path

if __package__:
    from .branch_order import Q, Z, require
    from .edge_shortcut import CASES, design, verify, length_bounds
else:
    from branch_order import Q, Z, require
    from edge_shortcut import CASES, design, verify, length_bounds

LABEL = {"direct": "直接露边", "hidden": "仅有隐藏纸边", "bare": "无原纸边投影"}


def classify(multiplicity, ends):
    """Each of the two top faces ends at a border, ends at a fold, or continues."""
    require(type(multiplicity) is int and multiplicity >= 0, "纸边重数须为非负整数")
    require(isinstance(ends, str) and len(ends) == 2 and set(ends) <= set("BFT")
            and ends != "TT", "核对两侧顶面，不能用两张都贯穿的面解释换色")
    require(ends.count("B") <= multiplicity, "可见原纸边多于投影的材料边")
    return "direct" if "B" in ends else "hidden" if multiplicity else "bare"


def coord(v):
    """Read exact arclengths a+b√2. Never guess a radical from a rounded float."""
    if isinstance(v, Q):
        require(all(type(z) in (int, Fraction) for z in (v.a, v.b)), "根式系数须精确")
        return v
    if not isinstance(v, (tuple, list)):
        v = (v, 0)
    require(len(v) == 2 and all(type(z) in (int, str, Fraction) for z in v),
            "坐标请用整数、分数字符串或 [a,b] 表示 a+b√2")
    return Q(*map(Fraction, v))


def trace(length, left, right, edges):
    """Split one straight colour interface by ALL material and top-face endpoints.

    Coordinates use arclength starting from zero. Each row is (start, end, tag).
    Top tags are F, T or B:segment_id. Every projected border has a unique id.
    """
    length = coord(length)
    require(length > Z, "色界长度须为正")
    cuts = {Z, length}

    def rows(seq, is_border=False):
        result = []
        require(isinstance(seq, (tuple, list)), "每组记录须为数组")
        for row in seq:
            require(isinstance(row, (tuple, list)) and len(row) == 3,
                    "每行须为起点、终点和标签组成的三项数组")
            s, e, tag = row
            s, e = coord(s), coord(e)
            require(Z <= s < e <= length, "沿统一方向给出色界内的正长区间")
            require(isinstance(tag, str) and tag.strip() == tag and tag, "请指定材料边编号或顶面类型")
            if not is_border:
                require(tag in ("F", "T") or tag.startswith("B:") and len(tag) > 2,
                        "顶面类型须为 F、T 或 B:原纸边编号")
            cuts.update((s, e))
            result.append((s, e, tag))
        return result

    borders = rows(edges, True)
    require(len({t for _, _, t in borders}) == len(borders), "同一段材料边不可重复登记")
    sides = (rows(left), rows(right))
    positions = sorted(cuts)
    stats = dict.fromkeys([*LABEL, "material"], Z)
    parts = []
    exposed_side = {}
    for a, b in zip(positions, positions[1:]):
        ids = {t for s, e, t in borders if s <= a and b <= e}
        tags = []
        for side in sides:
            here = [t for s, e, t in side if s <= a and b <= e]
            require(len(here) == 1, "某侧的顶面记录缺失或重叠")
            tags.append(here[0])
        seen = [t[2:] for t in tags if t.startswith("B:")]
        require(set(seen) <= ids and len(set(seen)) == len(seen),
                "露出的原纸边缺少对应投影，或同一条边在两侧重复露出")
        for side, tag in enumerate(tags):
            if tag.startswith("B:"):
                require(exposed_side.setdefault(tag, side) == side,
                        "同一材料边片段不能中途换侧，有折点时请拆开编号")
        ends = "".join(t[0] for t in tags)
        kind = classify(len(ids), ends)
        stats[kind] += b - a
        stats["material"] += (b - a) * Q(Fraction(len(ids)))
        parts.append((a, b, kind, ends, tuple(sorted(ids))))
    require(sum((stats[k] for k in LABEL), Z) == length, "三类未完整覆盖内界")
    return stats, parts


def corners(case):
    """Measure directly from the one-sided stacks in a checked four-corner layout."""
    model = verify(*design(*CASES[case]))
    groups = defaultdict(list)
    for span, (count, ends) in model["interfaces"].items():
        groups[classify(count, ends)].append(span)
        groups["material"].extend([span] * count)
    require(set(model["interfaces"]) == model["boundary"], "四角色界未闭合")
    bounds = {k: length_bounds(groups[k], model["perimeter"]) for k in (*LABEL, "material")}
    require(bounds["material"][0] <= model["perimeter"], "同一段原纸边重复计量")
    return bounds


def exact(v):
    """Report exact endpoints even when two close cuts print the same decimal."""
    if not v.b:
        return str(v.a)
    b = abs(v.b)
    coeff = "" if b == 1 else str(b) if b.denominator == 1 else f"({b})"
    sign = "-" if v.b < 0 else "+" if v.a else ""
    return f"{v.a if v.a else ''}{sign}{coeff}√2"


def main():
    parser = argparse.ArgumentParser(description="逐段核对原纸边投影与顶面来源")
    parser.add_argument("file", nargs="?", type=Path, help="单条直色界的 JSON 记录，省略则复算示例")
    args = parser.parse_args()
    if args.file:
        data = json.loads(args.file.read_text(encoding="utf-8-sig"))
        require(isinstance(data, dict) and set(data) == {"length", "left", "right", "edges"},
                "记录须包含 length、left、right 和 edges")
        cases = {"输入": data}
    else:
        t, u = [-1, 1], [2, -1]
        cases = {
            "7373": dict(length=1, left=[[0, 1, "F"]], right=[[0, 1, "T"]], edges=[[t, 1, "a"]]),
            "7522 折扇": dict(length=1, left=[[0, 1, "B:a"]], right=[[0, 1, "T"]],
                            edges=[[0, 1, "a"], [0, u, "b"], [0, u, "c"]]),
            "7522 单折": dict(length=1, left=[[0, 1, "B:a"]], right=[[0, 1, "T"]],
                            edges=[[0, 1, "a"], [0, 1, "b"], [0, 1, "c"]]),
        }
    for name, record in cases.items():
        stats, parts = trace(**record)
        for a, b, kind, ends, ids in parts:
            print(f"{name}  {exact(a)} → {exact(b)}  {ends}  {LABEL[kind]}  重数 {len(ids)}")
        print("  " + "  ".join(f"{LABEL.get(k, '材料长')} {exact(v)}" for k, v in stats.items()))
    if not args.file:
        for case in CASES:
            print(case, "  ".join(f"{LABEL.get(k, '材料长')} {float((lo+hi)/2):.9g}"
                                  for k, (lo, hi) in corners(case).items()))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, OSError, ArithmeticError) as exc:
        raise SystemExit(str(exc))
