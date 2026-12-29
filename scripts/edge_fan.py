"""在三角形纸边片上枚举四个 22.5° 扇区的保距投影。

本模块只核对局部接口，输出的正负表示面向，不是山谷。用于构造阶段。
使用与 branch_order 相同的 a+b√2 精确运算，所有坐标单位相同。
"""
from fractions import Fraction
from itertools import combinations, product
if __package__:
    from .branch_order import Q, Z, U, T, H, R, sub, dot, side, require
else:
    from branch_order import Q, Z, U, T, H, R, sub, dot, side, require


def rational(n):
    require(isinstance(n, (int, Fraction)), "使用整格或有理数，不能先舍入定位点")
    return Q(Fraction(n))


def distance2(a, b):
    v = sub(a, b)
    return dot(v, v)


def fan(distance, anchor, joined, signs):
    """纸边在 y=0，纸内向下。anchor 是纸内顶点投影，joined 是两端的共同投影。"""
    require(len(signs) == 4 and set(signs) == {1, -1} and sum(signs) == 0,
            "四步须两正两负才能回到原方向")
    d = rational(distance)
    require(d > Z and len(anchor) == len(joined) == 2, "请检查接口尺寸")
    p = tuple(map(rational, anchor))
    e = tuple((rational(a)-b)/d for a, b in zip(joined, p))
    require(all(v in (U, Z-U) for v in e), "两端投影应沿同一格网对角方向，各轴跨度等于顶点距纸边的距离")
    k = (Z-e[1], e[0])
    rim = [(x*d, Z) for x in (Z-U, Z-T, Z, T, U)]
    projected = []
    turn = 0
    for i in range(5):
        if i in (0, 4):
            a, b = U, Z
        elif i in (1, 3):
            a, b = R, (U-R)*rational(turn)
        elif turn:
            a, b = H, H*rational(turn//2)
        else:
            a, b = R, Z
        projected.append(tuple(o+d*(a*f+b*g) for o, f, g in zip(p, e, k)))
        if i < 4:
            turn += signs[i]
    require(projected[0] == projected[4] == tuple(map(rational, joined)), "端点没有闭合")
    apex = (Z, d)
    for i, sign in enumerate(signs):
        src = [apex, rim[i], rim[i+1]]
        dst = [p, projected[i], projected[i+1]]
        require(all(distance2(src[a], src[b]) == distance2(dst[a], dst[b])
                    for a, b in combinations(range(3), 2)), "三角片不保距")
        require(side(*src)*rational(sign) == side(*dst), "面向不一致")
    creases = [i for i in (1, 2, 3) if signs[i-1] != signs[i]]
    return rim, projected, creases


def label(x):
    if not x.b:
        return str(x.a)
    return f"({x.a})+({x.b})√2"


if __name__ == "__main__":
    for d, p, a in [(1, (1, 2), (2, 1)), (2, (6, 1), (4, 3))]:
        print("距边", d, "顶点投影", p, "纸边两端同落", a)
        for s in product((1, -1), repeat=4):
            if sum(s):
                continue
            _, image, creases = fan(d, p, a, s)
            print("".join("+" if t > 0 else "-" for t in s), "内折线的纸边点编号", creases,
                  "三个中间点投影", [tuple(map(label, v)) for v in image[1:-1]])
