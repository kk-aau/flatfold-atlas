"""平纸单内点全部射线折平。角 i 从原射线 i 量到下一条，编号从 0 起。"""
from collections import deque
from functools import reduce
from operator import add

if __package__:
    from .fold_numbers import number as _number, sectors
else:
    from fold_numbers import number as _number, sectors


EXAMPLE = {"angles": [15, 5, 20, 70, 145, 105], "marks": "MMVVMM"}
SCOPE = "平纸单内点全部射线的局部静态平折，不含整纸层序和运动路径"


def fold_vertex(angles, marks=None):
    """检查全指定的山谷串，或在未指定时给出一种分配和可重放的消褶步骤。"""
    return reduce_ring(sectors(angles), marks, _number)


def reduce_ring(arc, marks, show):
    """输入已知绕一整圈的正扇角。原地消褶，支持度数和精确转向两种表示。"""
    n = len(arc)
    if marks is not None and (
        not isinstance(marks, str) or len(marks) != n or set(marks) - {"M", "V"}
    ):
        raise ValueError("marks 须按原射线顺序逐条给出 M 或 V，全部未知时省略该字段")

    steps = []

    def fail(reason, message, **details):
        return dict(status="infeasible", scope=SCOPE, summary=message,
                    reason=reason, steps=steps, **details)

    if n % 2:
        return fail("odd_degree", "实际折平的射线数必须为偶数", degree=n)
    sums = [reduce(add, arc[j::2]) for j in (0, 1)]
    if sums[0] != sums[1]:
        return fail("angle_sum", "交替取角的两组和不相等", sums=list(map(show, sums)))
    if marks is not None:
        delta = marks.count("M") - marks.count("V")
        if abs(delta) != 2:
            return fail("mark_count", "山谷数差的绝对值须为二", difference=delta)

    # 环的下标始终指向原射线。每一步只改变合并角及其前后邻角的候选资格。
    mv = list(marks) if marks is not None else ["M"] * n
    left = [(i - 1) % n for i in range(n)]
    right = [(i + 1) % n for i in range(n)]
    live = [True] * n
    queue = deque(range(n))
    while queue and n - 2 * len(steps) > 2:
        i = queue.popleft()
        if not live[i]:
            continue
        p, j = left[i], right[i]
        a, b, c = arc[p], arc[i], arc[j]
        if b > a or b > c or (marks is not None and mv[i] == mv[j]):
            continue
        # 等角时也可以收掉相邻异向对。未指定时给每对 M、V，末对保留 M、M。
        if marks is None:
            mv[j] = "V"
        k = right[j]
        arc[p] = a - b + c
        steps.append({"pair": [i, j], "at": p, "angles": list(map(show, (a, b, c))),
                      "merged": show(arc[p])})
        live[i] = live[j] = False
        right[p], left[k] = k, p
        queue.extend((left[p], p, k))

    remaining = [i for i, active in enumerate(live) if active]
    if len(remaining) > 2:
        return fail("no_crimp", "剩余角环没有夹在一山一谷之间且不大于两邻角的扇角",
                    remaining=remaining, angles=[show(arc[i]) for i in remaining])
    i, j = remaining
    if arc[i] != arc[j] or mv[i] != mv[j]:
        return fail("last_pair", "末对折痕须同向且两角相等", remaining=remaining,
                    angles=[show(arc[i]), show(arc[j])])
    return dict(status="feasible", scope=SCOPE, summary="该内点可按返回的山谷串局部平折",
                marks="".join(mv), steps=steps, remaining=remaining, final_angle=show(arc[i]))


def analyze(data):
    if not isinstance(data, dict) or set(data) not in ({"angles"}, {"angles", "marks"}):
        raise ValueError("请提供 angles，可选 marks，不接受其他字段")
    if "marks" in data and data["marks"] is None:
        raise ValueError("未知山谷请省略 marks，不能传入空值")
    return fold_vertex(**data)
