"""单轴基形的叶对距离约束。假定所有叶位都在同一张完整凸纸上。"""
from fractions import Fraction
from math import isqrt

if __package__:
    from .fold_numbers import number as _out, rational as _number
else:
    from fold_numbers import number as _out, rational as _number


EXAMPLE = {
    "edges": [["A", "X", 1], ["B", "X", 1], ["X", "Y", 2],
              ["C", "Y", 1], ["D", "Y", 1]],
    "points": {"A": [0, 0], "B": [0, 2], "C": [4, 0], "D": [4, 2]},
    "scale": 1,
}
_DEFAULT = object()


def _walk(graph, start):
    parent = {start: None}
    distance = {start: Fraction(0)}
    stack = [start]
    while stack:
        u = stack.pop()
        for v, length in graph[u].items():
            if v not in parent:
                parent[v] = u
                distance[v] = distance[u] + length
                stack.append(v)
    return parent, distance


def _tree(edges):
    if not isinstance(edges, list) or not edges:
        raise ValueError("edges 须为非空边表")
    graph = {}
    for edge in edges:
        if not isinstance(edge, list) or len(edge) != 3:
            raise ValueError("每条边须依次给出两端的节点名和枝长")
        u, v, length = edge
        if any(not isinstance(x, str) or not x or x.strip() != x for x in (u, v)):
            raise ValueError("节点名须为非空字符串，首尾不能有空白")
        if u == v or v in graph.get(u, {}):
            raise ValueError("树不能有自环或重复边")
        q = _number(length, "枝长", positive=True)
        graph.setdefault(u, {})[v] = q
        graph.setdefault(v, {})[u] = q
    if len(edges) != len(graph) - 1 or len(_walk(graph, edges[0][0])[0]) != len(graph):
        raise ValueError("所有边须组成一棵连通且无环的树")
    return graph


def _pairs(graph, points):
    leaves = sorted(points)
    for i, u in enumerate(leaves[:-1]):
        parent, distance = _walk(graph, u)
        x, y = points[u]
        for v in leaves[i + 1:]:
            a, b = points[v]
            yield [u, v], distance[v], (x - a)**2 + (y - b)**2, parent


def _root(q):
    r = Fraction(isqrt(q.numerator), isqrt(q.denominator))
    return _out(r) if r*r == q else f"sqrt({q})"


def validate_layout(leaves, points, *, scale=_DEFAULT):
    """返回核验后的坐标与可选正尺度。"""
    if not isinstance(points, dict) or points.keys() != leaves:
        raise ValueError("points 须恰好为每个度数为一的叶节点给出一个纸上位置")
    coords = {}
    for u, xy in points.items():
        if not isinstance(xy, list) or len(xy) != 2:
            raise ValueError(f"叶点 {u} 须给出两个直角坐标")
        coords[u] = tuple(_number(x, "坐标") for x in xy)
    if scale is not _DEFAULT:
        scale = _number(scale, "尺度", positive=True)
    return coords, scale


def screen(edges, points, *, scale=_DEFAULT):
    """仅验 λD ≤ d。省略 scale 时按上界评估，精确返回 d²−λ²D²。"""
    graph = _tree(edges)
    leaves = {u for u in graph if len(graph[u]) == 1}
    coords, scale = validate_layout(leaves, points, scale=scale)
    specified = scale is not _DEFAULT
    # 分两遍遍历，无需保存每对叶子的完整路径或近似根号值。
    bound2 = min(d2 / D**2 for _, D, d2, _ in _pairs(graph, coords))
    scale2 = scale**2 if specified else bound2
    checks, limiting, tight, violations = [], [], [], []
    for pair, D, d2, parent in _pairs(graph, coords):
        margin = d2 - scale2 * D**2
        checks.append({"pair": pair, "tree_length": _out(D), "paper_squared": _out(d2),
                       "squared_margin": _out(margin)})
        if d2 == bound2 * D**2:
            limiting.append(pair)
        if margin < 0:
            violations.append(pair)
        elif margin == 0 and scale2 > 0:
            path = [pair[1]]
            while path[-1] != pair[0]:
                path.append(parent[path[-1]])
            tight.append(path[::-1])

    bound = _root(bound2)
    if bound2 == 0:
        status, summary = "infeasible", "不同叶点的纸上位置重合，没有正尺度满足约束。"
    elif violations:
        status, summary = "infeasible", f"指定尺度超过上界 {bound}，有 {len(violations)} 对叶点间距不足。"
    elif specified:
        status, summary = "feasible", f"指定尺度通过全部叶对间距检查，固定布局的尺度上界为 {bound}。"
    else:
        status, summary = "bound", f"固定布局的尺度上界为 {bound}，共 {len(limiting)} 对叶点限制尺度。"
    return {
        "status": status, "summary": summary,
        "scope": "仅检查同一凸纸上固定叶位的单轴基形距离约束，不生成折痕图或证明无自交。",
        "scale_bound": bound, "scale_bound_squared": _out(bound2), "checked_scale": _root(scale2),
        "limiting_pairs": limiting, "tight_paths": tight, "violations": violations, "checks": checks,
    }


def analyze(data):
    required = {"edges", "points"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"scale"}:
        raise ValueError("须提供 edges 和 points，可选字段只有 scale")
    return screen(**data)
