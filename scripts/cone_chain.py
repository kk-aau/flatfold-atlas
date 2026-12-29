"""固定每杆对竖轴的倾角，构造并复验三维定角开链的静态标准形。"""
import math


EXAMPLE = {"lengths": [1, 1, 1], "turns_deg": [60, 60], "alpha_deg": 90}
SCOPE = "给定半顶角 α/2 的定角开链静态标准形，浮点复验，不含运动路径或跨度优化"
LENGTH_RTOL = 1e-10
ANGLE_ATOL_DEG = 1e-8


def _number(value, name):
    if type(value) in (int, float):
        try:
            if math.isfinite(value):
                return float(value)
        except OverflowError:
            pass
    raise ValueError(f"{name} 须为可用浮点数表示的有限数字")


def _rotation(alpha, turn):
    """复平面上的逆时针单位旋转。用正弦乘积避免相切时两数相减。"""
    if turn == 0:
        return 1
    if turn == alpha:
        return -1
    gap = (alpha - turn) / 2
    # sin²(α/2) − sin²(τ/2) = sin((α+τ)/2) sin((α−τ)/2)
    total = (alpha + turn) / 2 if alpha <= 90 else (180 - alpha) + gap
    real = math.sqrt(math.sin(math.radians(total))) * math.sqrt(math.sin(math.radians(gap)))
    half = complex(real, math.sin(math.radians(turn / 2)))
    if not real or not half.imag:
        return None
    return (half / abs(half)) ** 2


def _angle(u, v):
    """单位向量的夹角。用弦长和向量和避免 acos 在两端损失精度。"""
    chord_sum = math.hypot(*(a + b for a, b in zip(u, v)))
    return math.degrees(2 * math.atan2(math.dist(u, v), chord_sum))


def _ccw_xy(u, v):
    """用二次幂缩放，避免两杆尺度导致乘积溢出。抵消至末位时保留不确定性。"""
    def scaled(w):
        exponent = math.frexp(max(abs(w[0]), abs(w[1])))[1]
        return math.ldexp(w[0], -exponent), math.ldexp(w[1], -exponent)

    x, y = scaled(u)
    a, b = scaled(v)
    p, q = x * b, y * a
    return p - q > 4 * (math.ulp(p) + math.ulp(q))


def _unknown(i, reason, **details):
    return dict(status="unknown", scope=SCOPE, summary=f"第 {i+1} 杆{reason}，无法确认标准形",
                bar_index=i, **details)


def canonical_chain(lengths, turns_deg, alpha_deg):
    """从原点沿杆序构造开链。行进转角为相邻两根有向杆之间的夹角。"""
    if not isinstance(lengths, list) or not lengths:
        raise ValueError("lengths 须为非空杆长数组")
    if not isinstance(turns_deg, list) or len(turns_deg) != len(lengths) - 1:
        raise ValueError("turns_deg 须为数组，转角数须比杆数少一")
    lengths = [_number(x, "杆长") for x in lengths]
    turns = [_number(x, "行进转角") for x in turns_deg]
    alpha = _number(alpha_deg, "α")
    if min(lengths) <= 0:
        raise ValueError("杆长须大于零")
    if not 0 <= alpha < 180:
        raise ValueError("严格升高要求 0° ≤ α < 180°")
    if any(not 0 <= t <= 180 for t in turns):
        raise ValueError("行进转角须在 0° 到 180° 之间")
    for i, turn in enumerate(turns):
        if turn > alpha:
            return dict(status="infeasible", scope=SCOPE, summary=f"第 {i+1} 个转角超过指定的 α",
                        turn_index=i, turn_deg=turn, alpha_deg=alpha)

    radius = math.sin(math.radians(alpha / 2))
    rise = math.sin(math.radians((180 - alpha) / 2))
    if alpha and not radius:
        return _unknown(0, "的倾角过小")
    heading = 1 + 0j
    vertices, directions = [[0., 0., 0.]], []
    previous = previous_edge = None
    length_error = direction_error = turn_error = 0.
    for i, length in enumerate(lengths):
        if i:
            rotation = _rotation(alpha, turns[i-1])
            if rotation is None:
                return _unknown(i, "的方位增量无法分辨")
            heading *= rotation
            heading /= abs(heading)
        direction = [radius * heading.real, radius * heading.imag, rise]
        start = vertices[-1]
        end = [p + length * d for p, d in zip(start, direction)]
        if not all(map(math.isfinite, end)) or end[2] <= start[2]:
            return _unknown(i, "的坐标溢出或高度增量丢失")

        # 先按目标杆长缩放，避免次正规数的模长先舍入后掩盖相对误差。
        edge = [b - a for a, b in zip(start, end)]
        scaled = [x / length for x in edge]
        ratio = math.hypot(*scaled)
        if not math.isfinite(ratio) or ratio == 0:
            return _unknown(i, "的相对长度无法分辨")
        unit = [x / ratio for x in scaled]
        length_error = max(length_error, abs(ratio - 1))
        direction_error = max(direction_error, _angle(unit, direction))
        if previous is not None:
            # 无符号夹角无法区分方向球上的两支。直行和相切时无需择支。
            if 0 < turns[i-1] < alpha:
                if not _ccw_xy(directions[-1], direction):
                    return _unknown(i, "的单位方向未通过逆时针转向检查", source="directions")
                if not _ccw_xy(previous_edge, edge):
                    return _unknown(i, "的顶点差未通过逆时针转向检查", source="vertices")
            measured = _angle(previous, unit)
            if turns[i-1] and not measured:
                return _unknown(i, "的非零转角被舍入为零")
            turn_error = max(turn_error, abs(measured - turns[i-1]))
        if length_error > LENGTH_RTOL or max(direction_error, turn_error) > ANGLE_ATOL_DEG:
            return _unknown(i, "的坐标复验误差超限", max_relative_length_error=length_error,
                            max_direction_error_deg=direction_error, max_turn_error_deg=turn_error)
        vertices.append(end)
        directions.append(direction)
        previous, previous_edge = unit, edge

    span = math.hypot(*vertices[-1])
    if not math.isfinite(span):
        return _unknown(len(lengths)-1, "末端跨度溢出")
    return dict(status="feasible", scope=SCOPE, summary="各杆长度、方向和转角通过数值复验，高度严格递增",
                vertices=vertices, directions=directions, span=span, tilt_deg=alpha / 2,
                checks=dict(max_relative_length_error=length_error, max_direction_error_deg=direction_error,
                            max_turn_error_deg=turn_error, strictly_increasing_z=True))


def analyze(data):
    if not isinstance(data, dict) or set(data) != {"lengths", "turns_deg", "alpha_deg"}:
        raise ValueError("仅接受 lengths、turns_deg、alpha_deg 三个必填字段")
    return canonical_chain(**data)
