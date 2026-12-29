"""精确核对给定凸面片对直刀线的逆像。只比较正长度的几何刀痕。"""
from collections import defaultdict
from itertools import combinations

if __package__:
    from .boundary_distance import _check_convex
    from .fold_numbers import number, rational
else:
    from boundary_distance import _check_convex
    from fold_numbers import number, rational


EXAMPLE = {
    "faces": [
        {"source": [[0, 0], [2, 0], [2, 3], [0, 3]], "folded": [[0, 0], [2, 0], [2, 3], [0, 3]]},
        {"source": [[2, 0], [4, 0], [4, 3], [2, 3]], "folded": [[2, 0], [0, 0], [0, 3], [2, 3]]},
    ],
    "line": [[1, 1], [1, 2]],
    "target": [[[1, 0], [1, 3]], [[3, 0], [3, 3]]],
}
SCOPE = "仅核对给定等距凸面上直刀线的正长逆像，含沿边接触。未验整纸拼合、层序或运动。"


def _fields(data, keys):
    if not isinstance(data, dict) or data.keys() != set(keys):
        raise ValueError("字段须恰为 " + "、".join(keys))


def _array(value):
    if not isinstance(value, (list, tuple)):
        raise ValueError("面、环、线段和点请按约定嵌套数组")
    return value


def _point(p):
    if len(_array(p)) != 2:
        raise ValueError("每点须给出两个坐标")
    return tuple(rational(v, "坐标") for v in p)


def _segment(segment):
    if len(_array(segment)) != 2:
        raise ValueError("刀线和目标线段均须由两点确定")
    p, q = map(_point, segment)
    if p == q:
        raise ValueError("刀线和目标线段的两点须不同")
    return p, q


def _face(row):
    _fields(row, ["source", "folded"])
    rings = [[_point(p) for p in _array(row[key])] for key in ("source", "folded")]
    if len(rings[0]) != len(rings[1]):
        raise ValueError("折前、折后顶点须一一对应")
    for ring in rings:
        _check_convex(ring)
    return rings


def _intersection(source, folded, a, b):
    """在折后环上求交，按同一边参数插回原环。返回接触类型与原纸上的点。"""
    side = [(b[0]-a[0])*(y-a[1]) - (b[1]-a[1])*(x-a[0]) for x, y in folded]
    points = []
    for i, v in enumerate(side):
        u = side[i - 1]
        if v == 0:
            points.append(source[i])
        elif u * v < 0:
            t = u / (u - v)
            points.append(tuple(x + t*(y-x) for x, y in zip(source[i-1], source[i])))
    if len(points) < 2:
        return ("touch" if points else "miss"), points
    # 支撑线可能经过多个共线细分点。
    return ("cross" if min(side) < 0 < max(side) else "edge"), [min(points), max(points)]


def _encode(point):
    return [number(x) for x in point]


def _compare(actual, target):
    """按支撑直线扫描区间端点，保留两组覆盖重数。不同直线相交只贡献孤点。"""
    events = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for group, segments in enumerate((actual, target)):
        for (x, y), (u, v) in segments:
            if x == u:
                key, ends = (True, 0, x), (y, v)
            else:
                slope = (v-y) / (u-x)
                key, ends = (False, slope, y-slope*x), (x, u)
            events[key][min(ends)][group] += 1
            events[key][max(ends)][group] -= 1

    def coverage(cut, wanted):
        return {"actual": cut, "matched": cut and wanted, "missing": wanted and not cut,
                "extra": cut and not wanted, "repeated": cut > 1, "target_repeated": wanted > 1}

    result = {k: [] for k in coverage(0, 0)}
    for (vertical, m, c), changes in sorted(events.items()):
        starts = {}
        cut = wanted = 0
        for t, (dc, dw) in sorted(changes.items()):
            cut += dc
            wanted += dw
            point = _encode((c, t) if vertical else (t, m*t+c))
            for key, present in coverage(cut, wanted).items():
                if present:
                    starts.setdefault(key, point)
                elif key in starts:
                    result[key].append([starts.pop(key), point])
    return result


def trace(faces, line, target):
    """二维正交坐标，允许整数、分数字符串或 Fraction。面和顶点号从 0 起。"""
    a, b = _segment(line)
    wanted = [_segment(s) for s in _array(target)]
    rings = [_face(row) for row in _array(faces)]
    if not rings:
        raise ValueError("至少需要一对面环")
    hits, actual = [], []
    for index, (source, folded) in enumerate(rings):
        for i, j in combinations(range(len(source)), 2):
            before, after = (sum((x-y)**2 for x, y in zip(r[i], r[j])) for r in (source, folded))
            if before != after:
                return {"status": "conflict", "scope": SCOPE,
                        "summary": f"面 {index} 的顶点 {i}、{j} 间距离改变，无法反算整组刀痕。",
                        "face": index, "vertices": [i, j], "squared_distances": _encode((before, after))}
        kind, points = _intersection(source, folded, a, b)
        hits.append({"face": index, "kind": kind, "source": list(map(_encode, points))})
        if len(points) == 2:
            actual.append(points)

    parts = _compare(actual, wanted)
    missing, extra = len(parts["missing"]), len(parts["extra"])
    ok = not (missing or extra)
    summary = "给定面片的刀痕并集与目标一致。" if ok else f"漏剪 {missing} 段，多剪 {extra} 段。"
    return {"status": "valid" if ok else "conflict", "scope": SCOPE, "summary": summary,
            "hits": hits, **parts}


def analyze(data):
    _fields(data, ["faces", "line", "target"])
    return trace(**data)
