"""各折叠算法共用的精确 JSON 数值约定。"""
from fractions import Fraction
import re


def rational(value, field="长度", *, positive=False):
    if type(value) in (int, Fraction) or (
            isinstance(value, str) and re.fullmatch(r"[+-]?[0-9]+(?:/[0-9]+)?", value)):
        try:
            x = Fraction(value)
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"{field}须为有效有理数，分母不能为零") from exc
    else:
        raise ValueError(f"{field}须用整数或分数字符串表示，如 3 或 \"1/2\"")
    if positive and x <= 0:
        raise ValueError(f"{field}须为正数")
    return x


def sectors(angles):
    if not isinstance(angles, list) or len(angles) < 2:
        raise ValueError("angles 须为至少两个扇角组成的数组")
    arcs = [rational(v, "扇角", positive=True) for v in angles]
    if sum(arcs) != 360:
        raise ValueError("平纸内点的一整圈扇角之和须精确等于 360°")
    return arcs


def number(q):
    return q.numerator if q.denominator == 1 else str(q)
