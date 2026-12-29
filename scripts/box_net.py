"""用有向单位边在长方体表面传播纸格，验算同一格网纸样的多种折法。"""

from collections import Counter
from itertools import product

EXAMPLE = {
    "cells": [[x, 0] for x in range(10)] +
             [[0, 1], [1, 1], [4, 1], [7, 1], [8, 1], [8, 2],
              [0, -1], [1, -1], [3, -1], [7, -1], [8, -1], [7, -2]],
    "boxes": [[5, 1, 1], [3, 2, 1]],
}

# 纸面从左下角逆时针绕行，对应的邻格依次在下、右、上、左。
_CORNERS = ((0, 0), (1, 0), (1, 1), (0, 1))
_STEPS = ((0, -1), (1, 0), (0, 1), (-1, 0))


def _paper(cells):
    """记录连通遍历顺序，每条共边访问一次，包括非树边。"""
    queue = [min(cells)]
    seen = set(queue)
    done = set()
    edges = []
    for x, y in queue:
        for i, (dx, dy) in enumerate(_STEPS):
            other = x + dx, y + dy
            if other not in cells or other in done:
                continue
            edges.append(((x, y), i, other))
            if other not in seen:
                queue.append(other)
                seen.add(other)
        done.add((x, y))
    if len(done) != len(cells):
        raise ValueError("纸样必须通过单位格的公共边连通")
    return queue[0], edges


def _surface(box):
    """每条有向边唯一指定一块朝外面格，逆向即为另一侧面格。"""
    along = {}
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for h, x, y in product((0, box[axis]), range(box[u]), range(box[v])):
            quad = []
            for dx, dy in _CORNERS:
                p = [0, 0, 0]
                p[axis], p[u], p[v] = h, x + dx, y + dy
                quad.append(tuple(p))
            if h == 0:
                quad.reverse()
            for i in range(4):
                pose = tuple(quad[i:] + quad[:i])
                along[pose[:2]] = pose
    return along


def _place(root, edges, along, start):
    poses = {root: start}
    owner = {frozenset(start): root}
    for cell, side, other in edges:
        quad = poses[cell]
        # 相邻纸格沿同一条边反向行走。将反向边对齐到邻格的对边。
        adjacent = along[quad[(side + 1) % 4], quad[side]]
        j = (side + 2) % 4
        target = adjacent[-j:] + adjacent[:-j]
        if other in poses:
            if poses[other] != target:
                return "cycle", {"cell": other, "poses": [poses[other], target]}
            continue
        face = frozenset(target)
        if face in owner:
            return "overlap", {"cells": [owner[face], other], "square": target}
        poses[other] = target
        owner[face] = other

    # 只有顶点接触的两格也可能经不同路径到达，必须落到同一点。
    points = {}
    for (x, y), quad in poses.items():
        for (dx, dy), p in zip(_CORNERS, quad):
            vertex = x + dx, y + dy
            old = points.setdefault(vertex, p)
            if old != p:
                return "vertex", {"vertex": vertex, "images": [old, p]}
    return "ok", {"vertices": [[*v, *p] for v, p in sorted(points.items())]}


def _check(box, count, root, edges):
    a, b, c = box
    area = 2 * (a*b + b*c + c*a)
    result = {"box": box, "area": area, "status": "infeasible", "tried": 0}
    if area != count:
        return dict(result, reason="area")
    along = _surface(box)
    failures = Counter()
    examples = {}
    for start in along.values():
        result["tried"] += 1
        kind, evidence = _place(root, edges, along, start)
        if kind == "ok":
            # 面积相等且不同纸格落到不同箱面格，覆盖必然完整。
            return dict(result, status="feasible", **evidence)
        if kind not in examples:
            examples[kind] = {"root": root, "start": start, **evidence}
        failures[kind] += 1
    return dict(result, reason="exhausted", failures=dict(failures), conflicts=examples)


def analyze(data):
    """cells 为单位格左下角，boxes 为一组长宽高。返回各箱的首个解或穷举结果。"""
    if not isinstance(data, dict) or set(data) != {"cells", "boxes"}:
        raise ValueError("输入必须且只能包含 cells 与 boxes")
    for key, width in (("cells", 2), ("boxes", 3)):
        rows = data[key]
        if not isinstance(rows, list) or not rows:
            raise ValueError(f"{key} 必须是非空数组")
        for row in rows:
            if (not isinstance(row, list) or len(row) != width
                    or any(type(n) is not int for n in row)):
                raise ValueError(f"{key} 的每项必须是含 {width} 个整数的数组")
    if any(min(box) < 1 for box in data["boxes"]):
        raise ValueError("箱体的三条边长必须是正整数")
    cells = set(map(tuple, data["cells"]))
    if len(cells) != len(data["cells"]):
        raise ValueError("单位格坐标重复")
    root, edges = _paper(cells)
    results = [_check(box, len(cells), root, edges) for box in data["boxes"]]
    passed = sum(item["status"] == "feasible" for item in results)
    return {
        "status": "feasible" if passed == len(results) else "infeasible",
        "scope": "共边不切开，原纸同点不拆分，沿格边折到箱面单位网格，单层静态覆盖",
        "summary": f"{len(cells)} 格纸样可完整覆盖 {passed}/{len(results)} 个给定箱体。",
        "cell_count": len(cells),
        "results": results,
    }
