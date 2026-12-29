"""对凸纸片的分段直线边界映射做精确初筛，点号从 0 起算。"""
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations


@dataclass
class BoundaryCheck:
    unchanged: int
    shortened: int
    # 每个失败项依次为两个点号、原距离平方和目标距离平方。
    expanded: list
    changed_edges: list

    @property
    def passed(self):
        return not (self.expanded or self.changed_edges)


def _exact(value):
    if type(value) not in (int, Fraction):
        raise ValueError("请用整数或 Fraction 表示坐标和折点位置")
    return value


def _check_convex(points):
    if len(points) < 3 or len(set(points)) != len(points):
        raise ValueError("原边界至少需要三个不同点，不能重复列点或重复首点")
    # 每条有向边都应是支撑线，全体点在同一侧，允许共线细分。
    signs = set()
    for i, (x, y) in enumerate(points):
        a, b = points[i - 1]
        for u, v in points:
            cross = (x - a) * (v - b) - (y - b) * (u - a)
            if cross:
                signs.add(cross > 0)
    if len(signs) != 1:
        raise ValueError("原边界须按环序围成有面积的凸多边形")


def screen(source, target, *, angle=90):
    """两圈按材料顺序一一对应，段内线性插值。两图的单位轴夹角均为 angle 度。"""
    if angle not in (60, 90):
        raise ValueError("仅支持 60° 或 90° 单位轴")
    source = [(_exact(x), _exact(y)) for x, y in source]
    target = [(_exact(x), _exact(y)) for x, y in target]
    n = len(source)
    if len(target) != n:
        raise ValueError("原点和目标点须逐一对应")
    _check_convex(source)

    def squared(p, q):
        x, y = p[0] - q[0], p[1] - q[1]
        return x*x + y*y + (x*y if angle == 60 else 0)

    result = BoundaryCheck(0, 0, [], [])
    for i, j in combinations(range(n), 2):
        before = squared(source[i], source[j])
        after = squared(target[i], target[j])
        if after == before:
            result.unchanged += 1
            continue
        row = (i, j, before, after)
        if j - i in (1, n - 1):
            result.changed_edges.append(row)
        if after > before:
            result.expanded.append(row)
        else:
            result.shortened += 1
    return result


def triangle(offsets):
    """正三角形 12 → 8，依次指定 AB、BC、CA 上第一折点距边起点的长度。"""
    offsets = tuple(map(_exact, offsets))
    if len(offsets) != 3 or not all(0 < a < 10 for a in offsets):
        raise ValueError("三边各给一个 a，须满足 0 < a < a+2 < 12")

    def points(length, step):
        ab, bc, ca = offsets
        return ([(t, 0) for t in (0, ab, ab + step)]
                + [(length - t, t) for t in (0, bc, bc + step)]
                + [(0, length - t) for t in (0, ca, ca + step)])

    return screen(points(12, 2), points(8, -2), angle=60)


if __name__ == "__main__":
    for offsets in ([4, 4, 4], [7, 4, 7]):
        check = triangle(offsets)
        print(offsets, "保距", check.unchanged, "缩短", check.shortened,
              "变长", len(check.expanded), "边界通过" if check.passed else "退回修改")
        print("变长点对", check.expanded, "不保距小段", check.changed_edges)
