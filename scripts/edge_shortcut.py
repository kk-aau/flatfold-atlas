"""Exact static check for the four rotated corner folds in edge-shortcut.md.

Only this family of convex panels, with the stated bottom-to-top order.
All geometry and contacts are rational. Decimals are for display/CP export.
"""
import argparse
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction as F
from itertools import combinations
from math import isqrt
from pathlib import Path

if __package__:
    from .ratio_args import rational
else:
    from ratio_args import rational


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def cross(u, v):
    return u[0] * v[1] - u[1] * v[0]


def side(a, b, p):
    return cross(sub(b, a), sub(p, a))


def dot(u, v):
    return u[0]*v[0] + u[1]*v[1]


def square(u):
    return dot(u, u)


def reflect(x, a, b):
    u = sub(b, a)
    k = 2 * side(a, b, x) / square(u)
    return x[0] + k * u[1], x[1] - k * u[0]


def edges(poly):
    return zip(poly, poly[1:] + poly[:1])


def area(poly):
    return sum(cross(a, b) for a, b in edges(poly)) / 2


def ccw(poly):
    ring = poly if area(poly) > 0 else poly[::-1]
    require(all(side(a, b, p) > 0 for a, b in edges(ring) for p in ring if p not in (a, b)),
            "面退化、翻错方向或超出本构造的凸面条件")
    return ring


def design(t, x, y, d, control=False):
    """Return the material faces and images in stack order, plus the chosen folds."""
    t, x, y, d = map(F, (t, x, y, d))
    require(0 < x < d <= t and y > 0 and x*t + y*d < t*d, "P 必须在三角形 OAD 内，D 不越过 E")
    o, a, e, p, end = (F(0), F(0)), (F(0), t), (t, F(0)), (x, y), (d, F(0))
    tip = reflect(o, p, end)
    z = reflect(tip, p, a)
    require(z[1] > 0, "垂直平分线未在指定半边截出 B")
    b = (F(0), square(z) / (2*z[1]))
    require(0 < b[1] < t, "B 不在 OA 开段上")
    joint = reflect(b, p, a)
    require(all(min(v) > 0 and sum(v) < t for v in (tip, joint)), "翻片触及或超出预留区域")
    # In this local chart O' and B' have moved but the corner is not yet flipped over AE.
    corner = {o: tip, b: joint, a: a, e: e, p: p, end: end}
    pieces = [(a, p, end) if d == t else (a, p, end, e), (p, a, b), (p, b, o), (p, o, end)]
    fold = "M" if control else "V"
    local = [(a, e, "V"), (p, a, "M"), (p, b, "V"), (p, o, fold), (p, end, fold)]
    center = (a, e, (2*t, t), (t, 2*t))
    panels = [(center, center)]
    creases = {}
    for k in range(4):
        def rotate(v):
            u, w = v
            for _ in range(k):
                u, w = 2*t - w, u
            return u, w

        for i in ((0, 1, 2, 3) if control else (3, 0, 1, 2)):
            src = ccw(pieces[i])
            panels.append((tuple(map(rotate, src)),
                           tuple(rotate(reflect(corner[v], a, e)) for v in src)))
        for u, v, kind in local:
            creases[tuple(sorted((rotate(u), rotate(v))))] = kind
    return panels, creases


def split(segments):
    """Split at crossings, contacts and ends of coincident segments."""
    cuts = {s: set(s) for s in segments}
    for (a, b), (c, d) in combinations(cuts, 2):
        v, w, diff = sub(b, a), sub(d, c), sub(c, a)
        det = cross(v, w)
        if det:
            h, k = cross(diff, w) / det, cross(diff, v) / det
            if 0 <= h <= 1 and 0 <= k <= 1:
                p = a[0] + h*v[0], a[1] + h*v[1]
                cuts[a, b].add(p)
                cuts[c, d].add(p)
        elif not cross(diff, v):
            cuts[a, b].update(p for p in (c, d) if a < p < b)
            cuts[c, d].update(p for p in (a, b) if c < p < d)
    spans = defaultdict(set)
    for seg, pts in cuts.items():
        seq = sorted(pts)
        for u, v in zip(seq, seq[1:]):
            spans[u, v].update(segments[seg])
    return spans


def length_bounds(segments, unit=F(1)):
    """Bound the length of a collection of rational segments, including open paths."""
    require(unit > 0, "长度单位须为正")
    units = 10**14  # resolve relative to the supplied paper perimeter
    lo = hi = F(0)
    for a, b in segments:
        value = F(square(sub(a, b))) / unit**2
        exact = F(isqrt(value.numerator), isqrt(value.denominator))
        if exact**2 == value:
            lo += exact
            hi += exact
        else:
            k = isqrt(value.numerator * units**2 // value.denominator)
            lo += F(k, units)
            hi += F(k+1, units)
    return lo * unit, hi * unit


def closed_length(segments, unit=F(1)):
    """A connected even graph attains the sum of its distinct edge lengths."""
    graph = defaultdict(set)
    for a, b in segments:
        graph[a].add(b)
        graph[b].add(a)
    require(graph and all(len(nodes) % 2 == 0 for nodes in graph.values()), "边界有开口")
    seen, todo = set(), [next(iter(graph))]
    while todo:
        p = todo.pop()
        if p not in seen:
            seen.add(p)
            todo.extend(graph[p])
    require(len(seen) == len(graph), "分离轮廓须另算连接，不能直接相加")
    return length_bounds(segments, unit)


def verify(panels, creases):
    """Audit this fixed layout. No raster samples or approximate line matching."""
    owners, image, color, polygons = defaultdict(list), {}, {}, []
    base = panels[0][0]
    size = max(x for x, _ in base)
    for f, (src, dst) in enumerate(panels):
        require(len(src) == len(dst) and area(src) > 0, "材料面方向不符")
        for u, v in zip(src, dst):
            require(image.setdefault(u, v) == v, "公共点未闭合")
        for a, b in combinations(src, 2):
            require(square(sub(a, b)) == square(sub(image[a], image[b])), "材料面不保距")
        for a, b in edges(src):
            owners[tuple(sorted((a, b)))].append(f)
        color[f] = 1 if area(dst) > 0 else -1
        polygons.append(ccw(dst))
    require(sum(area(src) for src, _ in panels) == size**2, "原纸面积不符")
    require({s for s, fs in owners.items() if len(fs) == 2} == set(creases), "折边不完整")
    projected = defaultdict(set)
    for (a, b), fs in owners.items():
        if len(fs) == 2:
            i, j = fs
            need = "V" if color[i] == 1 else "M"
            require(color[i] != color[j] and creases[a, b] == need, "山谷与层序不一致")
        else:
            require(len(fs) == 1 and any(a[k] == b[k] in (0, size) for k in (0, 1)),
                    "存在内部自由边或非流形边")
        projected[tuple(sorted((image[a], image[b])))].add(tuple(fs))
    # Across each open atomic segment membership is constant. Convex face
    # half-planes give both one-sided stacks, including aligned fold mouths.
    areas, boundary = defaultdict(F), {1: set(), -1: set()}
    interfaces = {}
    for (a, b), tags in split(projected).items():
        mid = (a[0]+b[0])/2, (a[1]+b[1])/2
        left, right = [], []
        for f, poly in enumerate(polygons):
            signs = [(side(u, v, mid), dot(sub(v, u), sub(b, a))) for u, v in edges(poly)]
            if any(h < 0 for h, _ in signs):
                continue
            if all(h or k >= 0 for h, k in signs):
                left.append(f)
            if all(h or k <= 0 for h, k in signs):
                right.append(f)
        folds = [pair for pair in tags if len(pair) == 2]
        for i, j in folds:
            require((i in left) == (j in left) and (i in right) == (j in right)
                    and (i in left) != (i in right), "折口两面未落在同侧")
            require(all(not i < f < j for f in set(left) & set(right)), "平面穿过折口")
        for (i, j), (u, v) in combinations(folds, 2):
            if (i in left) == (u in left):
                require(not (i < u < j < v or u < i < v < j), "同侧折口交错")
        for stack, sign in ((left, 1), (right, -1)):
            if stack:
                require(stack[0] == 0, "有面越出底板")
                areas[tuple(stack)] += sign * cross(a, b) / 2
        l, r = color[left[-1]] if left else 0, color[right[-1]] if right else 0
        if l * r < 0:
            # Distinguish a visible material edge from a buried projection.
            free = {fs[0] for fs in tags if len(fs) == 1}
            folded = {f for pair in folds for f in pair}
            kinds = {f: "F" for f in folded}
            kinds.update({f: "B" for f in free})
            ends = "".join(kinds.get(stack[-1], "T") for stack in (left, right))
            interfaces[a, b] = (len(free), ends)
        if l != r:
            for c in (l, r):
                if c:
                    boundary[c].add((a, b))
    require(min(areas.values()) > 0 and sum(areas.values()) == area(base), "正面积覆盖不符")
    require(sum(len(s)*v for s, v in areas.items()) == size**2, "叠层总面积不守恒")
    require(boundary[1] <= boundary[-1], "白色接触纸外，不能沿用内界公式")
    lengths = {c: closed_length(segs, 4*size) for c, segs in boundary.items()}
    b = min(v[1] for v in image if v[0] == 0 and v[1] > 0)
    return dict(b=b, eu={c: (lo/(4*size), hi/(4*size)) for c, (lo, hi) in lengths.items()},
                perimeter=4*size, length=lengths[1], peak=max(map(len, areas)),
                dark=sum(v for s, v in areas.items() if color[s[-1]] == -1),
                boundary=boundary[1], image=image, owners=owners, interfaces=interfaces)


CASES = {"grid": (7, 2, 1, 5, False), "high": (5, 1, 1, 5, False), "control": (7, 2, 1, 5, True)}


def cp_text(result, creases):
    def scaled(x):
        return format(float(1600*x/result["perimeter"] - 200), ".16g")
    # The exact solution may be unrepresentable after decimal export.
    points = {v: tuple(F(float(scaled(x))) for x in v) for v in result["image"]}
    require(len(set(points.values())) == len(points), "CP 精度不足，导出会合并不同顶点")
    for a, b in result["owners"]:
        for v in points:
            original = side(a, b, v)
            if original:
                require(original * side(points[a], points[b], points[v]) > 0,
                        "CP 精度不足，导出会改变折痕拓扑")
    codes = {"B": 1, "M": 2, "V": 3}
    return "".join(f"{codes[creases.get((a, b), 'B')]} " + " ".join(map(scaled, a+b)) + "\n"
                   for a, b in sorted(result["owners"]))


def decimal(value):
    return format(Decimal(value.numerator) / Decimal(value.denominator), ".11g")


def main():
    parser = argparse.ArgumentParser(description="复算四角纸边捷径的静态显色和两种 EU")
    pick = parser.add_mutually_exclusive_group()
    pick.add_argument("--case", choices=CASES)
    pick.add_argument("--probe", nargs=4, type=rational, metavar=("T", "X", "Y", "D"),
                      help="试算别的有理数坐标，如 6 2 1 5")
    parser.add_argument("--cp", type=Path, help="另存已复核的指定样例或试算折痕，不覆盖旧文件")
    args = parser.parse_args()
    if args.cp and not (args.case or args.probe):
        parser.error("导出时请指定 --case 或 --probe")
    selected = {"probe": args.probe} if args.probe else {args.case: CASES[args.case]} if args.case else CASES
    for name, params in selected.items():
        panels, creases = design(*params)
        r = verify(panels, creases)
        lo, hi = r["eu"][1]
        verdict = "大于 1" if lo > 1 else "小于 1" if hi < 1 else "等于 1" if lo == hi else "与 1 的大小未决"
        print(f"{name}  B=(0,{r['b']})  PE={r['perimeter']}  双色内界≈{decimal(sum(r['length'])/2)}  "
              f"白图 EU≈{float((lo+hi)/2):.8f}（{verdict}）  墨图 EU≈{float(sum(r['eu'][-1])/2):.8f}  "
              f"最高 {r['peak']} 层  墨色面积 {r['dark']}")
        if args.cp:
            text = cp_text(r, creases)
            with args.cp.open("x", encoding="ascii", newline="\n") as fp:
                fp.write(text)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as err:
        raise SystemExit(str(err))
