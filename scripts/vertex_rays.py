"""由原纸有向射线复核平纸单内点。以旋转的方向向量表示扇角，不取反三角函数。"""
from functools import total_ordering
from math import lcm

if __package__:
    from .branch_order import Q, Z, dot, cross
    from .fold_numbers import rational, number
    from .vertex_fold import reduce_ring
else:
    from branch_order import Q, Z, dot, cross
    from fold_numbers import rational, number
    from vertex_fold import reduce_ring


EXAMPLE = {"rays": [[0, 1], [1, 0], [-1, -2], [2, 1]], "marks": "VMVV"}


def coordinate(v):
    """整数、分数字符串，或 [a,b,d] 表示 (a+b√2)/d。"""
    if isinstance(v, list):
        if len(v) != 3 or any(type(w) is not int for w in v) or v[2] <= 0:
            raise ValueError("二次域分量须为 [a,b,d] 三个整数，且 d 为正")
        a, b, d = v
        return Q(rational(a)/d, rational(b)/d)
    return Q(rational(v, "向量分量"))


def _scalar(q):
    if not q.b:
        return number(q.a)
    d = lcm(q.a.denominator, q.b.denominator)
    return [int(q.a*d), int(q.b*d), d]


@total_ordering
class _Turn:
    """复数相乘对应角度相加。正比例缩放不改变比较结果。"""
    __slots__ = ("v", "second")

    def __init__(self, x, y):
        if x == y == Z:
            raise ValueError("折痕向量不能为零")
        self.v = (x, y)
        self.second = y < Z or (y == Z and x < Z)

    def __eq__(self, other):
        return self.second == other.second and cross(self.v, other.v) == Z

    def __lt__(self, other):
        if self.second != other.second:
            return self.second < other.second
        return cross(self.v, other.v) > Z

    def __add__(self, other):
        x, y = self.v
        u, v = other.v
        return _Turn(x*u - y*v, x*v + y*u)

    def __sub__(self, other):
        return _Turn(dot(other.v, self.v), cross(other.v, self.v))

    def encode(self):
        """给出与 (cos θ, sin θ) 同向的最简坐标，保留象限。"""
        x, y = self.v
        if x == Z:
            return [0, 1 if y > Z else -1]
        return [1, _scalar(y/x)] if x > Z else [-1, _scalar(y/(Z-x))]


def check_rays(vectors, marks=None):
    """输入 Q 坐标对，所有索引均回填到用户提供的顺序。"""
    turns = [_Turn(*v) for v in vectors]
    n = len(turns)
    if n < 2:
        raise ValueError("至少需要两条实际折平的射线")
    if marks is not None and (not isinstance(marks, str) or len(marks) != n or set(marks) - {"M", "V"}):
        raise ValueError("marks 须按输入顺序逐条给出 M 或 V，全部未知时省略")
    order = sorted(range(n), key=turns.__getitem__)
    ring = [turns[i] for i in order]
    if any(a == b for a, b in zip(ring, ring[1:])):
        raise ValueError("存在同向重合射线，请先在交点拆分并归并重边")
    arc = [b-a for a, b in zip(ring, ring[1:]+ring[:1])]
    directions = [a.encode() for a in arc]
    result = reduce_ring(arc, None if marks is None else "".join(marks[i] for i in order),
                         _Turn.encode)
    result.update(order=order, sector_turns=directions, angle_format="direction_xy")
    for step in result["steps"]:
        step["pair"] = [order[i] for i in step["pair"]]
        step["at"] = order[step["at"]]
    if "remaining" in result:
        result["remaining"] = [order[i] for i in result["remaining"]]
    if "marks" in result:
        restored = [""] * n
        for i, m in zip(order, result["marks"]):
            restored[i] = m
        result["marks"] = "".join(restored)
    return result


def analyze(data):
    if not isinstance(data, dict) or set(data) not in ({"rays"}, {"rays", "marks"}):
        raise ValueError("须给出 rays，可选 marks，不能有其他字段")
    rays = data["rays"]
    if not isinstance(rays, list) or not all(isinstance(r, list) and len(r) == 2 for r in rays):
        raise ValueError("rays 须按平面向量 [dx,dy] 列表给出")
    if "marks" in data and data["marks"] is None:
        raise ValueError("未知山谷请省略 marks")
    return check_rays([tuple(map(coordinate, r)) for r in rays], data.get("marks"))
