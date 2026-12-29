"""只核验 12 格四方扭的指定静态层序。零厚度，不检验连续动作或实纸。"""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, pairwise, permutations

if __package__:
    from .ratio_args import parse_coordinates, rational
    from .twist_junction import coverage_areas, faces, layout
else:
    from ratio_args import parse_coordinates, rational
    from twist_junction import coverage_areas, faces, layout


@dataclass
class Result:
    square: bool
    bounds: tuple
    coverage: Fraction
    # 键是从顶到底的面号，值是共覆区域总面积。None 表示指定显露要求无解。
    stacks: dict | None


def _cross(p, q, r):
    return (q[0]-p[0])*(r[1]-p[1]) - (q[1]-p[1])*(r[0]-p[0])


def _edges(poly):
    return pairwise(poly + poly[:1])


def _dist2(p, q):
    return (p[0]-q[0])**2 + (p[1]-q[1])**2


def _creases(lines, paper, projected):
    """共享顶点取自同一表。逐面验保距及朝向，按实际山谷给出上、下片。"""
    adjacent = defaultdict(list)
    for i, (src, dst) in enumerate(zip(paper, projected, strict=True)):
        for poly, sign in ((src, 1), (dst, (-1)**i)):
            if any(sign*_cross(p, q, r) <= 0 for p, q in _edges(poly)
                   for r in poly if r != p and r != q):
                raise ValueError(f"面 {i} 凸性或方向错误")
        if any(_dist2(src[j], src[k]) != _dist2(dst[j], dst[k]) for j, k in combinations(range(4), 2)):
            raise ValueError(f"面 {i} 不保距")
        for p, q in _edges(src):
            adjacent[frozenset((p, q))].append(i)

    marks = {frozenset((p, q)): m for p, q, m in lines if m != "B"}
    if set(marks.values()) - {"M", "V"} or sum(m != "B" for _, _, m in lines) != len(marks):
        raise ValueError("原纸折线重复或山谷未知")
    if len(marks) != 40 or marks.keys() != {e for e, ids in adjacent.items() if len(ids) == 2}:
        raise ValueError("原纸内部邻接与折线不符")
    folds = []
    for edge, mark in marks.items():
        a, b = adjacent[edge]
        # 固定面 0 正面朝上，偶数面在山折上方、谷折下方。
        if (a % 2 == 0) != (mark == "M"):
            a, b = b, a
        p, q = (projected[a][paper[a].index(v)] for v in edge)
        folds.append((p, q, a, b))
    return folds


def _pierces(p, q, poly, sign):
    """用开半平面裁剪折口，端点接触和沿边重合不算穿过面内。"""
    lo, hi = 0, 1
    for a, b in _edges(poly):
        x, y = sign*_cross(a, b, p), sign*_cross(a, b, q)
        if max(x, y) <= 0:
            return False
        if x <= 0:
            lo = max(lo, Fraction(x, x-y))
        if y <= 0:
            hi = min(hi, Fraction(x, x-y))
    return lo < hi


def _constraints(folds, projected):
    through = [(a, b, i) for p, q, a, b in folds for i, face in enumerate(projected)
               if i not in (a, b) and _pierces(p, q, face, (-1)**i)]
    same_side = []
    for (p, q, a, b), (u, v, c, d) in combinations(folds, 2):
        if _cross(p, q, u) or _cross(p, q, v):
            continue
        if max(min(p, q), min(u, v)) >= min(max(p, q), max(u, v)):
            continue
        # 凸面内点相对公共直线的符号可用四个顶点的叉积和判定。
        if sum(_cross(p, q, w) for w in projected[a])*sum(_cross(p, q, w) for w in projected[c]) > 0:
            same_side.append((a, b, c, d))
    return [(a, b) for _, _, a, b in folds], through, same_side


def _solve(groups, centers, above, through, same_side):
    """每个共覆区只枚举本区全序。凸面的相交区连通，同一对面不得换序。"""
    if any(not any(set(rule).issubset(group) for group in groups)
           for rule in above + through + same_side):
        raise ValueError("缺少折口所需的共覆区域")

    def valid(seq):
        pos = seq.index
        if any(i in seq and seq[end] != i for i, end in centers.items()):
            return False
        if any(a in seq and b in seq and pos(a) > pos(b) for a, b in above):
            return False
        if any(a in seq and b in seq and i in seq and pos(a) < pos(i) < pos(b)
               for a, b, i in through):
            return False
        # 同侧共线折口只能分离或嵌套。两对端片都已按上、下排序。
        for a, b, c, d in same_side:
            if all(i in seq for i in (a, b, c, d)):
                if (pos(a) < pos(c) < pos(b)) != (pos(a) < pos(d) < pos(b)):
                    return False
        return True

    options = [[s for s in permutations(group) if valid(s)] for group in groups]
    options.sort(key=len)

    def extend(n, known):
        if n == len(options):
            return {}
        for seq in options[n]:
            if any((b, a) in known for a, b in combinations(seq, 2)):
                continue
            rest = extend(n+1, known.union(combinations(seq, 2)))
            if rest is not None:
                rest[seq] = groups[tuple(sorted(seq))]
                return rest
        return None

    return extend(0, set(above))


def _centers(mirror):
    return {6: 0, 8: 0 if mirror else -1, 16: 0 if mirror else -1, 18: 0}


def verify(a, s=0, *, mirror=False):
    """外框与指定扭心层序分别判定。面号由左上起按行从 0 编到 24。"""
    lines, grid, image = layout(a, s, mirror=mirror)
    projected = faces(image)
    folds = _creases(lines, faces(grid), projected)
    groups = coverage_areas(image)
    bounds = tuple((min(axis), max(axis)) for axis in zip(*(p for row in image for p in row)))
    coverage = sum(groups.values())
    size = 12-4*a
    square = bounds == ((0, size),)*2 and coverage == size**2
    if sum(len(group)*area for group, area in groups.items()) != 144:
        raise ValueError("材料面积不守恒")
    centers = _centers(mirror)
    stacks = _solve(groups, centers, *_constraints(folds, projected))
    if stacks is not None:
        for i, end in centers.items():
            if sum(area for seq, area in stacks.items() if seq[end] == i) != 2*a*a:
                raise ValueError(f"扭心 {i} 未完整露出")
    return Result(square, bounds, coverage, stacks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a", type=rational)
    parser.add_argument("s", nargs="?", type=rational, default=0)
    parser.add_argument("--mirror", action="store_true")
    parser.add_argument("--stacks", action="store_true", help="按共覆面集合列出层序及总面积")
    args = parse_coordinates(parser)
    try:
        result = verify(args.a, args.s, mirror=args.mirror)
    except ValueError as error:
        parser.error(str(error))
    for name, bounds in zip("xy", result.bounds):
        print(name, *bounds)
    print("目标正方形", "通过" if result.square else "未通过",
          "边长", 12-4*args.a, "覆盖面积", result.coverage)
    if result.stacks is None:
        print("满足指定扭心显露的静态层序无解")
    else:
        print("静态层序通过。5×5 面从左上按行自 0 编号。")
        for i, end in _centers(args.mirror).items():
            print("扭心", i, "顶层" if end == 0 else "底层", "可见面积", 2*args.a**2)
        if args.stacks:
            print("从顶到底的面号及共覆面积")
            for seq, area in sorted(result.stacks.items()):
                print(*seq, "面积", area)
    print("连续折叠路径与实纸未验")
