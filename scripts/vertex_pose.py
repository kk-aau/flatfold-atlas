"""单内点刚性面片的姿态闭合。扇角、折角均用度，所有射线由顶点向外。"""
from fractions import Fraction
from math import cos, sin, pi, fsum, dist, isfinite
import sys


EXAMPLE = {"angles": [45, 90, 135, 90], "folds": [-45, 90, 45, 90]}
SCOPE = "只核对单顶点这一帧的刚性面姿态闭合，未检查叠层、自交、全纸或连续运动。"
STEP = Fraction(45, 2)
COS = tuple(cos(k*pi/8) for k in range(4))


def _deg(v):
    if type(v) is float and isfinite(v):
        v = str(v)
    if type(v) not in (str, int, Fraction):
        raise ValueError("角度须为有限数或分数字符串")
    try:
        return Fraction(v)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("请检查角度格式或分母") from exc


# 用 1、cos(π/8)、cos(2π/8)、cos(3π/8) 的有理系数表示精确方向分量。
# 只需乘单个余弦。积化和差后按周期、奇偶与补角回到这四项。
def _mul_cos(coeff, k):
    out = [Fraction(0)] * 4
    for i, c in enumerate(coeff):
        for j in (i + k, i - k):
            t = j % 16
            t = min(t, 16-t)
            if t < 4:
                out[t] += c / 2
            elif t > 4:
                out[8-t] -= c / 2
    return tuple(out)


def _rotate(first, second, deg, exact):
    """绕正向法轴旋转平面内的一对单位基向量。"""
    if not exact:
        rad = float(deg) * pi / 180
        c, s = cos(rad), sin(rad)
        return ([c*x+s*y for x, y in zip(first, second)],
                [c*y-s*x for x, y in zip(first, second)])
    k = int(deg / STEP)
    def combine(x, y, sign):
        return tuple(a + sign*b for a, b in zip(_mul_cos(x, k), _mul_cos(y, 4-k)))
    return ([combine(x, y, 1) for x, y in zip(first, second)],
            [combine(y, x, -1) for x, y in zip(first, second)])


def _flat_frame(angles, folds):
    """0 和 ±180° 只需翻转方向。方位角、面朝向和闭合结论均可精确计算。"""
    heading, sign = Fraction(0), 1
    rays, normals = [], []

    def axes():
        t = float(heading % 360) * pi / 180
        c, s = cos(t), sin(t)
        return [[c, s, 0], [-sign*s, sign*c, 0], [0, 0, sign]]

    for theta, rho in zip(angles, folds):
        rays.append(axes()[0])
        if rho:
            sign = -sign
        normals.append([0, 0, sign])
        heading += sign*theta
    closed = sign == 1 and heading % 360 == 0
    offset = (heading + 180) % 360 - 180
    gap = 2 if sign == -1 else 2*abs(sin(float(offset) * pi / 360))
    return dict(scope=SCOPE, rays=rays, normals=normals, end_frame=axes(),
                max_axis_gap=gap, mode="exact_flat", status="closed" if closed else "open",
                summary="三根坐标轴精确闭合。" if closed else "末面方向或朝向与起始面不符。")


def pose(angles, folds):
    """沿选定的逆时针顺序，先绕射线 i 折，再在新面内走过扇角 i。"""
    if not isinstance(angles, list) or not isinstance(folds, list) or len(angles) != len(folds) or len(angles) < 2:
        raise ValueError("angles、folds 须为等长数组，至少两条射线")
    angles, folds = (list(map(_deg, seq)) for seq in (angles, folds))
    if any(a <= 0 for a in angles) or sum(angles) != 360:
        raise ValueError("须输入一圈正扇角，总和为 360°")
    if any(abs(b) > 180 for b in folds):
        raise ValueError("有向折角须在 −180° 至 180° 之间")
    exact = all(x % STEP == 0 for x in angles + folds)
    if not exact and all(rho in (0, -180, 180) for rho in folds):
        return _flat_frame(angles, folds)

    def unit(i):
        if exact:
            return [tuple(Fraction(i == j and k == 0) for k in range(4)) for j in range(3)]
        return [float(j == i) for j in range(3)]

    def display(vec):
        if exact:
            return [fsum(float(y)*v for y, v in zip(c, COS)) for c in vec]
        return vec

    initial = [unit(i) for i in range(3)]
    x, y, normal = initial
    rays, normals = [], []
    for theta, rho in zip(angles, folds):
        rays.append(display(x))
        y, normal = _rotate(y, normal, rho, exact)
        normals.append(display(normal))
        x, y = _rotate(x, y, theta, exact)

    final = [x, y, normal]
    gap = max(dist(display(a), display(b)) for a, b in zip(initial, final))
    result = dict(scope=SCOPE, rays=rays, normals=normals,
                  end_frame=[display(v) for v in final], max_axis_gap=gap)
    if exact:
        ok = initial == final
        return dict(result, status="closed" if ok else "open", mode="exact_22_5",
                    summary="三根坐标轴精确闭合。" if ok else "绕顶点一周无法闭合，须调整折角。")
    # 任意角度仅报告数值相容性。累计舍入不容忽视时不作肯定判断。
    tol = 1e-9
    guard = 128 * len(angles) * sys.float_info.epsilon
    if guard >= tol or abs(gap-tol) <= guard or not isfinite(gap):
        status, label = "unknown", "累积舍入或临界误差，暂不判定。"
    elif gap < tol:
        status, label = "within_tolerance", "三轴偏差在数值阈值内，未证明精确闭合。"
    else:
        status, label = "outside_tolerance", "末帧三轴偏差超过数值阈值。"
    return dict(result, status=status, summary=label, mode="numeric", tolerance=tol)


def analyze(data):
    if not isinstance(data, dict) or set(data) != {"angles", "folds"}:
        raise ValueError("仅接受 angles 和 folds 两个字段")
    return pose(**data)
