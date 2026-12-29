"""平纸单内顶点的可选铰线。用精确半周子集恢复一组非空折线。"""
from math import lcm

if __package__:
    from .fold_numbers import number, sectors
else:
    from fold_numbers import number, sectors


EXAMPLE = {"angles": [70, 40, 60, 50, 80, 60]}
SCOPE = "平纸单内顶点，各射线可折或留平且山谷未定，只判断非空局部静态平折"


_LIMIT = object()


def _half_turn(arcs, max_states):
    if max(arcs) > 180:
        return None
    # 先查有无相对射线。连续半周或其补集必有一段不跨首尾。
    prefix = {0: 0}
    total = 0
    for end, angle in enumerate(arcs, 1):
        total += angle
        if total - 180 in prefix:
            return set(range(prefix[total - 180], end))
        prefix[total] = end

    # 整数化仅作精确换单位。大分母不能决定数组大小，只存实际可达的和。
    unit = lcm(*(a.denominator for a in arcs))
    goal = 180 * unit
    weights = [a.numerator * (unit // a.denominator) for a in arcs]
    last = {0: None}
    for i, weight in enumerate(weights):
        for previous in tuple(last):  # 仅从上轮出发，同一扇区不能选两次。
            current = previous + weight
            if current > goal or current in last:
                continue
            if len(last) >= max_states:
                return _LIMIT
            last[current] = i
            if current == goal:
                selected = set()
                while current:
                    j = last[current]
                    selected.add(j)
                    current -= weights[j]
                return selected
    return None


def choose_hinges(angles, *, max_states=250_000):
    """角 i 从射线 i 量到下一条射线。合并后的扇角按启用射线的原编号升序排列。"""
    arcs = sectors(angles)
    if type(max_states) is not int or max_states < 1:
        raise ValueError("max_states 须为正整数")
    selected = _half_turn(arcs, max_states)
    if selected is _LIMIT:
        return dict(status="unknown", scope=SCOPE, reason="state_limit", max_states=max_states,
                    summary=f"动态规划已保留 {max_states} 个不同角度和，搜索尚未完成。可按内存情况增大 max_states。")
    if selected is None:
        return dict(status="infeasible", scope=SCOPE,
                    summary="没有扇区子集恰好合成 180°，无法启用非空折线组")

    n = len(arcs)
    active, flat = [], []
    for i in range(n):
        boundary = (i in selected) != ((i - 1) % n in selected)
        (active if boundary else flat).append(i)
    merged = []
    for start, stop in zip(active, active[1:] + [active[0] + n]):
        angle = sum(arcs[k % n] for k in range(start, stop))
        merged.append(number(angle))
    return dict(status="feasible", scope=SCOPE,
                summary=f"找到一组可局部平折的 {len(active)} 条射线，另有 {len(flat)} 条留平",
                active_rays=active, flat_rays=flat, positive_sectors=sorted(selected),
                merged_angles=merged)


def analyze(data):
    if not isinstance(data, dict) or not {"angles"} <= data.keys() <= {"angles", "max_states"}:
        raise ValueError("须给出 angles，可选 max_states，不能指定山谷或其他字段")
    return choose_hinges(**data)
