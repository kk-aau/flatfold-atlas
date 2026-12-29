"""按指定顶点路径将三维三角形排入连续竖带。只保留点铰接。"""
from fractions import Fraction
from math import dist, hypot, isfinite
import re


EXAMPLE = {
    "vertices": [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]],
    "faces": [[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]],
    "hinges": [2, 1, 0, 3, 1],
}
SCOPE = "指定面序的静态顶点展开。仅点相接，不验原网格拓扑、连续运动或碰撞。"
TOL = Fraction(1, 10**10)


def _coordinate(value):
    if type(value) is int:
        return Fraction(value)
    if type(value) is float and isfinite(value):
        return Fraction(str(value))
    if isinstance(value, str) and re.fullmatch(r"-?[0-9]+(?:/[0-9]+)?", value):
        try:
            return Fraction(value)
        except (ValueError, ZeroDivisionError):
            pass
    raise ValueError("坐标须为有限数字、整数字符串或分母非零的分数字符串")


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _metrics(points):
    """按输入顺序求三条边长平方及二倍面积平方。"""
    a, b, c = points
    u, v, w = _sub(b, a), _sub(c, b), _sub(a, c)
    uu, vv = _dot(u, u), _dot(v, v)
    return uu, vv, _dot(w, w), uu * vv - _dot(u, v)**2


def _segment(a, b):
    vector = _sub(b, a)
    length = hypot(*vector)
    if length == 0 or not isfinite(length):
        raise ArithmeticError
    return length, tuple(float(x) / length for x in vector)


def _place(points, i, j, start):
    """局部横轴沿 p+q。两条单位向量纵投影互为相反数，按面序取正负。"""
    k = 3 - i - j
    a, p = _segment(points[i], points[k])
    b, q = _segment(points[k], points[j])
    dx = hypot(*(x + y for x, y in zip(p, q))) / 2
    dy = dist(p, q) / 2
    if j != (i + 1) % 3:
        dy = -dy
    x, y = start
    xy = [None] * 3
    xy[i] = start
    xy[k] = [x + a * dx, y + a * dy]
    xy[j] = [x + (a + b) * dx, y + (a - b) * dy]
    if not all(isfinite(t) for point in xy for t in point) or not x < xy[k][0] < xy[j][0]:
        raise ArithmeticError
    return xy


def _verified(xy, expected):
    # 用输出浮点数本身的精确有理值复核，防止累计平移压扁细面。
    points = [tuple(map(Fraction, point)) for point in xy]
    u, v = _sub(points[1], points[0]), _sub(points[2], points[0])
    return u[0] * v[1] > u[1] * v[0] and all(
        abs(got - want) <= TOL * want for got, want in zip(_metrics(points), expected)
    )


def unfold(vertices, faces, hinges):
    """faces 按展开顺序列出，hinges 相邻两项指定该面的入口和出口。"""
    if not isinstance(vertices, list) or not vertices or any(
        not isinstance(v, list) or len(v) != 3 for v in vertices
    ):
        raise ValueError("vertices 须为非空三维坐标数组")
    points = [tuple(map(_coordinate, v)) for v in vertices]
    if not isinstance(faces, list) or not faces:
        raise ValueError("faces 须为非空三角形数组")
    if not isinstance(hinges, list) or len(hinges) != len(faces) + 1:
        raise ValueError("hinges 的长度须比面数多一")

    def valid_ids(ids):
        return all(type(v) is int and 0 <= v < len(points) for v in ids)

    if not valid_ids(hinges):
        raise ValueError("hinges 须使用从零开始的有效顶点编号")
    seen, metrics = set(), []
    for t, face in enumerate(faces):
        if not isinstance(face, list) or len(face) != 3 or not valid_ids(face) or len(set(face)) != 3:
            raise ValueError(f"faces[{t}] 须含三个不同的有效顶点编号")
        key = frozenset(face)
        if key in seen:
            raise ValueError(f"faces[{t}] 重复指定同一三角形")
        seen.add(key)
        metrics.append(_metrics([points[v] for v in face]))
        if not metrics[-1][-1]:
            raise ValueError(f"faces[{t}] 退化，存在重合或共线顶点")

    for t, face in enumerate(faces):
        a, b = hinges[t:t + 2]
        if a == b or a not in face or b not in face:
            return {"status": "conflict", "scope": SCOPE, "face_index": t, "hinges": [a, b],
                    "summary": f"面 {t} 的入口和出口必须是该面的两个不同顶点。"}

    placements = []
    start = [0.0, 0.0]
    for t, face in enumerate(faces):
        i, j = face.index(hinges[t]), face.index(hinges[t + 1])
        try:
            xy = _place([points[v] for v in face], i, j, start)
            if not _verified(xy, metrics[t]):
                raise ArithmeticError
        except ArithmeticError:
            return {"status": "unknown", "scope": SCOPE, "face_index": t,
                    "summary": f"面 {t} 的坐标精度不足以确认严格分带、方向或尺度。"}
        placements.append({"vertices": face[:], "xy": xy, "slab": [start[0], xy[j][0]]})
        start = xy[j]

    return {"status": "feasible", "scope": SCOPE, "placements": placements,
            "hinges": hinges[:], "relative_squared_tolerance": float(TOL),
            "summary": f"{len(faces)} 个面按给定顶点相接，竖带内部互不相交，边长与面积通过数值复核。"}


def analyze(data):
    if not isinstance(data, dict) or set(data) != {"vertices", "faces", "hinges"}:
        raise ValueError("输入对象须含且仅含 vertices、faces 和 hinges")
    return unfold(**data)
