"""可信简单多边形的整边反向粘合。按边界次序求不交叉配对及顶点类角和。"""
from collections import Counter
from fractions import Fraction

if __package__:
    from .fold_numbers import number as _number, rational
else:
    from fold_numbers import number as _number, rational


EXAMPLE = {"lengths": [1] * 8, "angles_deg": [135] * 8}
SCOPE = "仅判给定简单多边形的整边粘合组合条件，允许双层平面退化形，不验原形或求空间坐标"


def _solve(lengths, angles):
    """端点类最小角和。缺键表示没有等长不交叉配对，None 表示均违反角度限制。"""
    n = len(lengths)
    # 展开周界后 v_n 是 v_0 的副本，只在 v_0 处计角。
    best = {(i, i): a for i, a in enumerate(angles + [Fraction(0)])}
    split = {}
    for size in range(2, n + 1, 2):
        for i in range(n + 1 - size):
            j = i + size
            for k in range(i + 1, j, 2):
                inside, outside = (i + 1, k), (k + 1, j)
                if lengths[i] != lengths[k] or inside not in best or outside not in best:
                    continue
                previous = best.setdefault((i, j), None)
                if best[inside] is None or best[outside] is None:
                    continue
                # 内链在另一端封闭，只有外链仍可与首顶点合并。
                angle = angles[i] + best[outside]
                if angle <= 360 and (previous is None or angle < previous):
                    best[i, j] = angle
                    split[i, j] = k
    return best, split


def _witness(n, best, split):
    # 沿外链一直走到同一顶点类的最后一个顶点。每条内链另起一类。
    pending = [(0, n)]
    pairs, groups = [], []
    while pending:
        i, j = pending.pop()
        members = []
        groups.append({"vertices": members, "angle_deg": _number(best[i, j])})
        while i < j:
            members.append(i)
            k = split[i, j]
            pairs.append([i, k])
            pending.append((i + 1, k))
            i = k + 1
        if j != n:
            members.append(j)
    return pairs, groups


def analyze(data):
    """输入环序边长 lengths 和每条边起点的内角 angles_deg，均不重复首项。"""
    if not isinstance(data, dict) or set(data) != {"lengths", "angles_deg"}:
        raise ValueError("须且仅须提供 lengths 和 angles_deg")
    if any(not isinstance(seq, list) for seq in data.values()):
        raise ValueError("边长和内角须分别用数组给出")
    n = len(data["lengths"])
    if n < 3 or len(data["angles_deg"]) != n:
        raise ValueError("至少给出三条边，每条边对应一个起点内角，勿重复首点")
    lengths = [rational(x, "边长", positive=True) for x in data["lengths"]]
    angles = [rational(a, "内角", positive=True) for a in data["angles_deg"]]
    if max(lengths) * 2 >= sum(lengths):
        raise ValueError("简单多边形最长边必须短于其余边长之和")
    if max(angles) >= 360 or sum(angles) != 180 * (n - 2):
        raise ValueError("内角须小于 360°，总和须为 (n−2)×180°，勿重复首点")

    failure = {"scope": SCOPE, "status": "infeasible"}
    for length, count in Counter(lengths).items():
        if count % 2:
            return {**failure, "reason": "odd_multiplicity", "length": _number(length),
                    "count": count, "summary": "有边长出现奇数次，无法整边配齐。"}
    best, split = _solve(lengths, angles)
    if (0, n) not in best:
        return {**failure, "reason": "crossing_required",
                "summary": "每种等长配对都有交叉，无法形成粘合树。"}
    if best[0, n] is None:
        return {**failure, "reason": "angle_exceeded",
                "summary": "每种不交叉等长配对都至少有一处汇合角和超过 360°。"}
    pairs, groups = _witness(n, best, split)
    return {"scope": SCOPE, "status": "feasible", "pairs": pairs,
            "vertex_classes": groups, "min_root_angle_deg": _number(best[0, n]),
            "summary": f"找到 {n // 2} 对整边，全部顶点类角和均不超过 360°。"}
