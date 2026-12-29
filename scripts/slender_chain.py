"""按到两个铰点的距离弱单调性，精确检查一片平面多边形装饰。"""
from itertools import combinations, pairwise

if __package__:
    from .fold_numbers import number as _number, rational
else:
    from fold_numbers import number as _number, rational


EXAMPLE = {"polygon": [[0, 0], [5, 0], [2, 2]], "base": [[0, 0], [5, 0]]}
SCOPE = "单片简单多边形相对指定基杆的弱细长性，不检验整链或运动路径"


def _point(p):
    if not isinstance(p, (list, tuple)) or len(p) != 2:
        raise ValueError("每个点须给出两个坐标")
    return tuple(rational(v, "坐标") for v in p)


def _sub(p, q):
    return p[0] - q[0], p[1] - q[1]


def _dot(u, v):
    return u[0]*v[0] + u[1]*v[1]


def _cross(u, v):
    return u[0]*v[1] - u[1]*v[0]


def _on(p, a, b):
    return min(a, b) <= p <= max(a, b) and not _cross(_sub(b, a), _sub(p, a))


def _hits(a, b, p, q):
    """闭线段交点，共线重叠时只返回交集两端。"""
    d, e, w = _sub(b, a), _sub(q, p), _sub(p, a)
    det = _cross(d, e)
    if not det:
        return {r for r in (a, b, p, q) if _on(r, a, b) and _on(r, p, q)}
    t, u = _cross(w, e)/det, _cross(w, d)/det
    if 0 <= t <= 1 and 0 <= u <= 1:
        return {(a[0] + t*d[0], a[1] + t*d[1])}
    return set()


def _covered(x, edges):
    """水平向右射线穿越奇数次则位于内部，贴边也算在材料内。"""
    inside = False
    for p, q in edges:
        if _on(x, p, q):
            return True
        if (p[1] > x[1]) != (q[1] > x[1]):
            if (_cross(_sub(q, p), _sub(x, p)) > 0) == (q[1] > p[1]):
                inside = not inside
    return inside


def _outside(a, b, edges):
    # 沿同一直线的点按坐标字典序排列。交点之间全在同一侧，或全段贴边。
    cuts = set()
    for p, q in edges:
        cuts.update(_hits(a, b, p, q))
    if a not in cuts or b not in cuts:
        raise ValueError("基杆的两端都须在多边形边界上")
    for p, q in pairwise(sorted(cuts, reverse=a > b)):
        mid = ((p[0]+q[0])/2, (p[1]+q[1])/2)
        if not _covered(mid, edges):
            return list(map(_number, mid))
    return None


def check_slender(polygon, base):
    """输入一圈不重复首点的坐标，基杆为两个边界点。点积使用有理数。"""
    if not isinstance(polygon, (list, tuple)) or len(polygon) < 3:
        raise ValueError("polygon 至少需要三个按边界排列的点")
    if not isinstance(base, (list, tuple)) or len(base) != 2:
        raise ValueError("base 须为两个边界点组成的数组")
    a, b = map(_point, base)
    if a == b:
        raise ValueError("基杆两端不能重合")
    vertices = list(map(_point, polygon))
    if len(set(vertices)) != len(vertices):
        raise ValueError("边界不可重复列点，末尾无需再列首点")
    edges = list(pairwise(vertices + vertices[:1]))
    if not sum(_cross(p, q) for p, q in edges):
        raise ValueError("边界有向面积为零，请检查退化或自交")
    for (i, (p, q)), (j, (r, s)) in combinations(enumerate(edges), 2):
        if _hits(p, q, r, s) != ({p, q} & {r, s}):
            raise ValueError(f"边 {i} 与边 {j} 交叉、重叠或自触")

    outside = _outside(a, b, edges)
    # 保留原边号。每个节点配上沿输入环序从它出发的边号。
    nodes = []
    for i, (p, q) in enumerate(edges):
        nodes.append((p, i))
        hinges = [x for x in (a, b) if x != p and x != q and _on(x, p, q)]
        nodes.extend((x, i) for x in sorted(hinges, reverse=p > q))
    start = next(i for i, (p, _) in enumerate(nodes) if p == a)
    first, bad = None, 0
    for step in (1, -1):
        i = start
        while nodes[i][0] != b:
            p, forward = nodes[i]
            i = (i + step) % len(nodes)
            q, reverse = nodes[i]
            d = _sub(q, p)
            # 距离平方导数的一半，到 A 的最小值在 P，到 B 的最大值在 Q。
            da, db = _dot(_sub(p, a), d), _dot(_sub(q, b), d)
            if da < 0 or db > 0:
                bad += 1
                if first is None:
                    first = dict(edge=forward if step == 1 else reverse, step=step,
                                 p=list(map(_number, p)), q=list(map(_number, q)),
                                 dot_a=_number(da), dot_b=_number(db))
    if outside is not None:
        summary = "基杆有一段穿出材料，无法作为该装饰的基杆"
    elif bad:
        summary = f"有 {bad} 段违反距离单调条件，不能由此断定整链锁死"
    else:
        summary = "基杆在片内或边界上，两条边界弧均符合弱细长性"
    return dict(status="valid" if outside is None and not bad else "conflict",
                scope=SCOPE, summary=summary, outside_point=outside,
                segments=len(nodes), bad_segments=bad, first_bad_edge=first)


def analyze(data):
    if not isinstance(data, dict) or set(data) != {"polygon", "base"}:
        raise ValueError("须且只能提供 polygon 与 base 两个字段")
    return check_slender(**data)
