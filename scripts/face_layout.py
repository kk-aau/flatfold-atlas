"""用原纸上的直线 ax + by = c 精确核对面配置。路径从固定面写到待定位面。"""
import argparse
from fractions import Fraction

if __package__:
    from .ratio_args import parse_coordinates, rational
else:
    from ratio_args import parse_coordinates, rational


def _exact(values):
    for value in values:
        if type(value) not in (int, Fraction):
            raise ValueError("坐标和折线系数须为整数或 Fraction")
        yield Fraction(value)


def _line(line):
    a, b, c = _exact(line)
    if not (a or b):
        raise ValueError("折线法向量不能为零")
    return a, b, c


def project(point, path):
    """待定位面上的点映回固定面坐标。反向遍历同一路径可求原纸点。"""
    x, y = _exact(point)
    for line in reversed(path):
        a, b, c = _line(line)
        k = 2 * (a*x + b*y - c) / (a*a + b*b)
        x, y = x - k*a, y - k*b
    return x, y


def same_pose(path, other=()):
    """比较两条路径的整体等距变换。省略第二条时检查闭路是否回到原位。"""
    return all(project(p, path) == project(p, other)
               for p in ((0, 0), (1, 0), (0, 1)))


def second_fold(first, source, target):
    """给定首折、一个原纸点及目标点，求平行折带的第二折。"""
    a, b, c = _line(first)
    x, y = _exact(source)
    u, v = _exact(target)
    dx, dy = u - x, v - y
    if a*dy != b*dx:
        raise ValueError("平行折带无法沿折线方向移动")
    d = c - (a*dx + b*dy) / 2
    if d == c:
        raise ValueError("折带宽度为零")
    if (a*x + b*y - d) * (d - c) < 0:
        raise ValueError("原纸点未到第二折，不能按两折定位")
    return a, b, d


def fit_edge(first, edge, target):
    """Both ordered endpoints must reach their targets along the same two-fold path."""
    if len(edge) != 2 or len(target) != 2 or tuple(edge[0]) == tuple(edge[1]):
        raise ValueError("需给出两组端点，原边长须大于零")
    second = second_fold(first, edge[0], target[0])
    if second != second_fold(first, edge[1], target[1]):
        raise ValueError("两端点要求的平行折带宽度或方向不一致")
    return second


def describe(path, edge):
    ends = ["(%s, %s)" % project(p, path) for p in edge]
    face = "同向" if len(path) % 2 == 0 else "翻面"
    return " → ".join(ends) + "  " + face


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", type=rational, nargs=3, metavar=("A", "B", "C"),
                        help="原纸上的首条折线 Ax+By=C")
    for name, help_text in (("--edge", "原纸边段"), ("--target", "两端点目标")):
        parser.add_argument(name, type=rational, nargs=4, metavar=("X1", "Y1", "X2", "Y2"),
                            help=help_text + "，顺序一致，可用分数")
    args = parse_coordinates(parser)
    supplied = (args.first, args.edge, args.target)
    if any(supplied):
        if not all(supplied):
            parser.error("请同时提供 --first、--edge 和 --target")
        edge, goal = [(v[:2], v[2:]) for v in (args.edge, args.target)]
        try:
            second = fit_edge(args.first, edge, goal)
        except ValueError as exc:
            parser.error(str(exc))
        print("第二折 (A, B, C) = (%s, %s, %s)" % second)
        print("两折", describe([args.first, second], edge))
        print("单折", describe([second], edge))
        return
    first = (1, 1, 12)
    edge = ((11, 11), (9, 13))
    second = second_fold(first, edge[0], (6, 6))
    expected = [first, second]
    for path in (expected, [first, (1, 1, 18)], [second]):
        print("折线", [str(line[2]) for line in path], describe(path, edge),
              "姿态一致" if same_pose(path, expected) else "姿态不符")


if __name__ == "__main__":
    main()
