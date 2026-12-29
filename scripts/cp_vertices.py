"""对已拆分交点、纸边封闭的折痕图逐点验证实际折线。"""
from collections import Counter, defaultdict
from functools import lru_cache

if __package__:
    from .branch_order import sub
    from .vertex_rays import coordinate, check_rays
else:
    from branch_order import sub
    from vertex_rays import coordinate, check_rays


EXAMPLE = {
    "vertices": [[0, 0], [2, 0], [2, 2], [0, 2], [1, 1]],
    "edges": [[0, 1, "B"], [1, 2, "B"], [2, 3, "B"], [3, 0, "B"],
              [0, 4, "M"], [1, 4, "V"], [2, 4, "V"], [3, 4, "V"]],
}
SCOPE = ("假设交点已拆分、纸边标记完整，只检查实际折线各内点的静态平折。"
         "未验证图的嵌入、整纸层序、显色或运动。")


def _graph(data):
    if not isinstance(data, dict) or set(data) != {"vertices", "edges"}:
        raise ValueError("须给出 vertices 和 edges 两个数组")
    points = data["vertices"]
    if not isinstance(points, list) or not all(isinstance(p, list) and len(p) == 2 for p in points):
        raise ValueError("顶点须逐个给出 [x,y]")
    points = [tuple(map(coordinate, p)) for p in points]
    if len(set(points)) != len(points):
        raise ValueError("顶点坐标重复，请先归并同一点")
    if not isinstance(data["edges"], list):
        raise ValueError("edges 须为数组")
    boundary, stars, seen = Counter(), defaultdict(list), set()
    for i, edge in enumerate(data["edges"]):
        if not isinstance(edge, list) or len(edge) != 3:
            raise ValueError(f"边 {i} 须按 [起点编号,终点编号,折线类型] 给出")
        a, b, m = edge
        if any(type(k) is not int or not 0 <= k < len(points) for k in (a,b)) or a == b:
            raise ValueError(f"边 {i} 的端点无效")
        if m not in ("B", "M", "V", "F"):
            raise ValueError(f"边 {i} 请标 B 纸边、M 山、V 谷或 F 留平")
        pair = min(a,b), max(a,b)
        if pair in seen:
            raise ValueError(f"边 {i} 与已有边重复")
        seen.add(pair)
        if m == "B":
            boundary.update(pair)
        elif m != "F":
            stars[a].append((b, m, i))
            stars[b].append((a, m, i))
    if not boundary or any(count != 2 for count in boundary.values()):
        raise ValueError("每个纸边顶点须连接两段 B，不能缺少纸边")
    return points, boundary, stars


def analyze(data):
    points, boundary, stars = _graph(data)
    checked, failures = 0, []
    first = None

    # 重复花纹只缓存本次计算的局部形状。每个点仍按它自己的原边号报告。
    @lru_cache(maxsize=4096)
    def verify(vectors, marks):
        return check_rays(vectors, marks)

    for i in sorted(stars):
        if i in boundary:
            continue
        star = stars[i]
        checked += 1
        if len(star) == 1:
            result = dict(status="infeasible", reason="single_ray", summary="内点仅有一条折痕。")
        else:
            vectors = tuple(sub(points[k], points[i]) for k, _, _ in star)
            try:
                result = verify(vectors, "".join(m for _, m, _ in star))
            except ValueError as exc:
                raise ValueError(f"顶点 {i} 输入有误，{exc}") from exc
        if result["status"] != "feasible":
            failures.append({"vertex": i, "reason": result["reason"]})
            if first is None:
                first = {"vertex": i, "ray_to_edge": [e for _, _, e in star], "detail": result}

    if failures:
        status, summary = "local_conflict", f"检查了 {checked} 个内点，{len(failures)} 个局部条件不成立。"
    elif checked:
        status, summary = "locally_valid", f"{checked} 个内点通过局部平折检查，仍需验整纸层序。"
    else:
        status, summary = "no_interior", "没有需验算的内部折点。贯穿纸面的折线仍需按纸带或整纸检查。"
    return dict(status=status, scope=SCOPE, summary=summary, checked=checked,
                boundary_vertices=len(boundary), conflicts=failures, first_conflict=first)
