"""12 格四方扭。生成整数坐标 CP，精确统计零厚度投影，不求层序。"""
import argparse
from collections import defaultdict
from fractions import Fraction
from itertools import combinations, pairwise
from math import lcm

if __package__:
    from .ratio_args import parse_coordinates, rational
else:
    from ratio_args import parse_coordinates, rational


def join(first, second, axis):
    """沿 axis 连接两个按横截位置排好的接口，禁止错位或中途改山谷。"""
    for (p, m), (q, n) in zip(first, second, strict=True):
        if p[1-axis] != q[1-axis] or p[axis] >= q[axis] or m != n:
            raise ValueError("方扭接口不相容")
        yield p, q, m


def tile(a, s=0, *, mirror=False):
    """返回原纸线段 (起点, 终点, 标记) 和折后 6×6 顶点表。"""
    lines, _, image = layout(a, s, mirror=mirror)
    return lines, image


def layout(a, s=0, *, mirror=False):
    """同时保留原纸与投影顶点表，便于按同一面号复核。"""
    if not all(isinstance(v, (int, Fraction)) and not isinstance(v, bool) for v in (a, s)):
        raise ValueError("请使用整数或 Fraction")
    a, s = Fraction(a), Fraction(s)
    if not 0 < a < Fraction(3, 2) or not 0 <= s <= a or (mirror and s):
        raise ValueError("本例要求 0<a<3/2，0≤s≤a，镜像时 s=0")
    corners = [(0, 0), (12, 0), (12, 12), (0, 12)]
    lines = [(p, q, "B") for p, q in pairwise(corners + corners[:1])]
    grid = [[None] * 6 for _ in range(6)]
    arms = {}
    for r, c in ((0, 0), (0, 1), (1, 0), (1, 1)):
        x, y = 3 + c*6, 3 + r*6
        if not mirror:
            x, y = x + (1-r)*a - s, y + c*a - s
        mark, other = ("V", "M") if not mirror and r != c else ("M", "V")
        ring = [(x, y-a), (x+a, y), (x, y+a), (x-a, y)]
        if mirror and r != c:
            ring = ring[-1:] + ring[:-1]
        # 每个角各引一横一竖。穿过中心的轴向射线与内环同号。
        for (i, j), (p, q) in zip(((1, 1), (1, 2), (2, 2), (2, 1)), pairwise(ring + ring[:1])):
            grid[2*r+i][2*c+j] = p
            lines.append((p, q, mark))
            arms[p] = (mark, other) if p[1] == y else (other, mark)

    for i, y in ((0, 0), (5, 12)):
        for j, x in ((0, 0), (5, 12)):
            grid[i][j] = (x, y)
    for axis in (0, 1):
        def port(k, side):
            p = grid[k][side] if axis == 0 else grid[side][k]
            return p, arms[p][axis]

        for k in (1, 3):
            pairs = [[port(j, side) for j in (k, k+1)] for side in (1, 2, 3, 4)]
            lines.extend(join(pairs[1], pairs[2], axis))
            for side, edge, pair in ((0, 0, pairs[0]), (5, 12, pairs[3])):
                for j, (p, m) in enumerate(pair, k):
                    if axis == 0:
                        q = grid[j][side] = (edge, p[1])
                    else:
                        q = grid[side][j] = (p[0], edge)
                    lines.append((p, q, m))
    # 每个顶点只属于一个行列编号均为偶数的面。每越过一道褶，平移 2a。
    image = [[(x-2*a*(j//2), y-2*a*(i//2)) for j, (x, y) in enumerate(row)]
             for i, row in enumerate(grid)]
    return lines, grid, image


def faces(grid):
    """5×5 个四边形，左上起按行编号 0 到 24。"""
    return [(u[j], u[j+1], v[j+1], v[j]) for u, v in pairwise(grid) for j in range(5)]


def coverage_areas(image):
    """按共覆面号集合汇总面积。切开所有交点后，条带内截长线性变化。"""
    cuts = {x for row in image for x, y in row}
    edges = []
    for i, face in enumerate(faces(image)):
        for (x, y), (u, v) in pairwise(face + face[:1]):
            if x == u:
                continue
            m = Fraction(v-y, u-x)
            edges.append((min(x, u), max(x, u), m, y-m*x, i))
    for (l, r, m, b, _), (u, v, n, c, _) in combinations(edges, 2):
        if m != n and max(l, u) < (x := (c-b)/(m-n)) < min(r, v):
            cuts.add(x)
    areas = defaultdict(Fraction)
    for left, right in pairwise(sorted(cuts)):
        mid = Fraction(left+right, 2)
        events = sorted((m*mid+b, d) for l, r, m, b, d in edges if l < mid < r)
        active = set()
        for (y, face), (end, _) in pairwise(events):
            active ^= {face}
            if active and end > y:
                areas[tuple(sorted(active))] += (end-y)*(right-left)
    return dict(sorted(areas.items()))


def thickness(image):
    """返回各层数对应的投影面积。"""
    areas = defaultdict(Fraction)
    for group, area in coverage_areas(image).items():
        areas[len(group)] += area
    return dict(sorted(areas.items()))


def cp(lines):
    """整张纸同比放大到整数坐标，避免小数截断。"""
    scale = lcm(*(v.denominator for p, q, _ in lines for v in (*p, *q)))
    for p, q, m in lines:
        yield " ".join([{"B": "1", "M": "2", "V": "3"}[m], *(str(v*scale) for v in (*p, *q))])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a", type=rational)
    parser.add_argument("s", nargs="?", type=rational, default=0)
    parser.add_argument("--mirror", action="store_true")
    parser.add_argument("--cp", action="store_true", help="只输出 CP")
    args = parse_coordinates(parser)
    try:
        lines, image = tile(args.a, args.s, mirror=args.mirror)
    except ValueError as error:
        parser.error(str(error))
    if args.cp:
        print(*cp(lines), sep="\n")
    else:
        for name, coords in zip("xy", zip(*(p for row in image for p in row))):
            print(name, min(coords), max(coords))
        hist = thickness(image)
        print("目标边长", 12-4*args.a, "覆盖面积", sum(hist.values()))
        for depth, area in hist.items():
            print(depth, "层", area, "格²")
