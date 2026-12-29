"""单位方格双色图的轮廓与闭路预算。允许在共用格点转向，不验证实际 CP。"""
import argparse
from collections import defaultdict
from fractions import Fraction
from pathlib import Path


def checker(n):
    """左上角为浅色，3 × 3 时深色占四格。"""
    if type(n) is not int or n <= 0:
        raise ValueError("棋盘阶数须为正整数")
    return ["".join(".#"[(x + y) % 2] for x in range(n)) for y in range(n)]


def _route(edges, inner, perimeter):
    if not edges:
        return dict(O=0, L=0, components=0, even=None, C=None, SE=None, EU=None)
    graph = defaultdict(list)
    for a, b in edges:
        graph[a].append(b)
        graph[b].append(a)
    if any(len(neighbors) % 2 for neighbors in graph.values()):
        raise ValueError("轮廓存在奇度点，不能按各段只走一次估算")

    # 逐行扫描格点。首次遇到一个分量时，整圈标记，接到已访问的分量。
    # 在前一点的直角折线与同列上方的直线中择短。所得树只用于构造上界。
    seen, above = set(), {}
    previous = None
    components = cost = 0
    for p in sorted(graph, key=lambda v: (v[1], v[0])):
        x, y = p
        if p not in seen:
            components += 1
            if previous is not None:
                u, v = previous
                step = abs(x - u) + y - v
                cost += min(step, y - above[x]) if x in above else step
            stack = [p]
            seen.add(p)
            while stack:
                for q in graph[stack.pop()]:
                    if q not in seen:
                        seen.add(q)
                        stack.append(q)
        previous = p
        above[x] = y

    length = len(edges)
    se = (length, length + 2 * cost)
    return dict(O=length - inner, L=length, components=components, even=True,
                C=cost, SE=se, EU=tuple(s / perimeter for s in se))


def analyze(rows, side):
    """输入等宽的 # 与 . 字符串数组和方纸边长（整数、Fraction 或数字文本）。

    返回 I、PE 及 colors 中两色各自的 O、L、分量数、偶度、连接树长 C、
    SE 和 EU 的闭区间。空色无闭路，even、C、SE、EU 均为 None。
    """
    if not isinstance(rows, (list, tuple)) or not rows:
        raise ValueError("请提供非空的字符串数组，每行一个字符串")
    for i, row in enumerate(rows, 1):
        if not isinstance(row, str) or not row or len(row) != len(rows[0]):
            raise ValueError(f"第 {i} 行为空或宽度不一致")
        if set(row) - set("#."):
            raise ValueError(f"第 {i} 行含非法字符，只能用 # 和 .，不能留空格")
    try:
        if type(side) not in (int, Fraction, str):
            raise ValueError
        perimeter = 4 * Fraction(side)
        if perimeter <= 0:
            raise ValueError
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("方纸边长须为正数，请用整数、分数或小数文本") from exc

    edges = {"#": set(), ".": set()}
    for y, row in enumerate(rows):
        for x, color in enumerate(row):
            a, b = (x, y), (x + 1, y)
            c, d = (x, y + 1), (x + 1, y + 1)
            # 两格共用的同色边抵消。异色边在两套轮廓中各保留一次。
            edges[color].symmetric_difference_update(((a, b), (c, d), (a, c), (b, d)))
    inner = len(edges["#"] & edges["."])
    return dict(I=inner, PE=perimeter,
                colors={k: _route(v, inner, perimeter) for k, v in edges.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("file", nargs="?", type=Path, help="UTF-8 文本，每格用 # 或 . 表示")
    source.add_argument("--checker", type=int, metavar="N", help="生成 N × N 棋盘")
    parser.add_argument("--side", required=True, help="方纸边长，单位为一格")
    args = parser.parse_args()
    try:
        rows = checker(args.checker) if args.file is None else args.file.read_text(
            encoding="utf-8-sig").splitlines()
        report = analyze(rows, args.side)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"内界 I={report['I']}  原纸周长 PE={report['PE']}  仅估轮廓，不验证 CP 可折性")
    for color, r in report["colors"].items():
        if not r["components"]:
            print(f"{color}  空色 O=0 L=0  SE 和 EU 未定义")
            continue
        print(f"{color}  O={r['O']}  L={r['L']}  分量={r['components']}  各点偶度", end="  ")
        lo, hi = r["SE"]
        a, b = r["EU"]
        if lo == hi:
            print(f"每段一次闭路  SE={lo}  EU={a}")
        else:
            print(f"连接树 C={r['C']}  {lo} <= SE <= {hi}  {a} <= EU <= {b}  上界未证最短")


if __name__ == "__main__":
    main()
