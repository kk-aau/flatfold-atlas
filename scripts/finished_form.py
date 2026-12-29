"""由成品的点、边和遮挡要求反求局部位置。只用标准库，不求整纸层序。"""
import argparse
from fractions import Fraction

if __package__:
    from .branch_order import Q, Z, U, H, R, T, sub, dot, cross
    from .ratio_args import rational
else:
    from branch_order import Q, Z, U, H, R, T, sub, dot, cross
    from ratio_args import rational


def number(value):
    """坐标按 a+b√2 精确运算，避免在端点附近误判是否越过线段。"""
    if isinstance(value, Q):
        if all(type(v) in (int, Fraction) for v in (value.a, value.b)):
            return Q(Fraction(value.a), Fraction(value.b))
    if type(value) in (int, Fraction):
        return Q(Fraction(value))
    raise ValueError("请用整数、Fraction 或精确的 Q(a,b)")


def point(p):
    x, y = p
    return number(x), number(y)


def slide_contact(anchor, start, end, direction):
    """求 a + s(b−a) + h·d = anchor。返回位移参数 h 和线段参数 s。"""
    anchor, a, b, d = map(point, (anchor, start, end, direction))
    edge, offset = sub(b, a), sub(anchor, a)
    if a == b or d == (Z, Z):
        raise ValueError("边段和移动方向都须有正长度")
    det = cross(d, edge)
    if det == Z:
        if cross(offset, edge) == Z:
            raise ValueError("沿边滑移，接触位置不唯一")
        raise ValueError("沿边滑移无法接触目标点")
    h, s = cross(offset, edge) / det, cross(d, offset) / det
    if not Z <= s <= U:
        raise ValueError("目标点只在延长线上，须改变长度、方向或接法")
    return h, s


def single_fold(source, target):
    """固定相邻面后，由同一片上至少三个不共线点反求一折 ax+by=c。"""
    src, dst = [list(map(point, pts)) for pts in (source, target)]
    if len(src) != len(dst) or len(src) < 3:
        raise ValueError("需至少三对有序对应点")
    if all(p == src[0] for p in src):
        raise ValueError("原纸点不能全部重合")
    direction = next(sub(p, src[0]) for p in src if p != src[0])
    if all(cross(direction, sub(p, src[0])) == Z for p in src):
        raise ValueError("原纸点共线，不能确定面姿态")
    moved = next(((p, q) for p, q in zip(src, dst) if p != q), None)
    if moved is None:
        raise ValueError("三个不共线点均不动，不对应一次翻面")
    p, q = moved
    normal = sub(q, p)
    c = (dot(q, q) - dot(p, p)) * H
    for u, v in zip(src, dst):
        gap = c - dot(normal, u)
        if gap < Z:
            raise ValueError("原纸面跨过候选折线，不能将其视作单侧整片翻折")
        k = (gap + gap) / dot(normal, normal)
        if sub(v, u) != tuple(k * z for z in normal):
            raise ValueError("同一条折线不能满足所有对应点")
    scale = normal[0] if normal[0] != Z else normal[1]
    return tuple(x / scale for x in (*normal, c))


def rhombus_pair(parent, child):
    """两片均为 45° 锐角菱形，长轴相差 45°，子片沿母轴平移。"""
    a, b = number(parent), number(child)
    if not a > b > Z:
        raise ValueError("本例须母片长于子片，长轴均为正")
    shoulder = T*a*H, a*H
    near = T*b*H, b*H
    tip = R*b, R*b  # R = √2/2
    h, s = slide_contact(shoulder, near, tip, (0, 1))
    if not Z < s < U:
        raise ValueError("接触在端点，不满足本例部分压叠的条件")
    return h, s


def frame(width, height, left, right, top, bottom):
    """方纸四翼各翻一次，先上下再左右。输入成品外框与左、右、上、下留白。"""
    params = width, height, left, right, top, bottom
    if not all(type(z) in (int, Fraction) and z > 0 for z in params):
        raise ValueError("外框与四边留白须为正整数或正分数")
    if left+right >= width or top+bottom >= height:
        raise ValueError("四边留白必须给中间保留正面积")
    w, h = width+left+right, height+top+bottom
    if w != h:
        raise ValueError(f"四翼各翻一次须用 {w} × {h} 矩形，不满足方纸。换取纸方法再验。")
    x0, x1, y0, y1 = left, left+width, top, top+height
    folds = [(0, y, w, y, "V") for y in (y0, y1)]
    for x in (x0, x1):
        folds.extend([(x, 0, x, y0, "M"), (x, y0, x, y1, "V"), (x, y1, x, h, "M")])
    return dict(side=w, folds=folds, dark=(left, top, width-right, height-bottom))


def maple(side):
    """纸边 side，主片下端为原点，向右、向上为正。位置均为成品坐标。"""
    side = number(side)
    if side <= Z:
        raise ValueError("纸边长须为正")
    lengths = side*H, side*H*R, side*H*H
    h, first = rhombus_pair(*lengths[:2])
    k, second = rhombus_pair(*lengths[1:])
    dx = k*R
    return dict(lengths=lengths, widths=tuple(T*v for v in lengths),
                roots=((Z, Z), (Z, h), (dx, h+dx)), hidden=(first, second))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    case = parser.add_mutually_exclusive_group()
    case.add_argument("--side", type=rational, default=Fraction(150), help="五裂练习的方纸边长，单位 mm")
    case.add_argument("--pair", type=rational, nargs=2, metavar=("L", "B"),
                      help="只试相邻菱形，指定母片与子片长轴")
    case.add_argument("--frame", type=rational, nargs=6, metavar=("W", "H", "L", "R", "T", "B"),
                      help="双色边框练习，输入成品宽、高、左、右、上、下留白")
    args = parser.parse_args()
    try:
        if args.frame:
            layout = frame(*args.frame)
            x0, y0, x1, y1 = layout["dark"]
            print(f"原纸边长 {layout['side']}　成品墨区左上 ({x0}, {y0})，右下 ({x1}, {y1})")
            print("折线以原纸左上为原点，向右、向下为正。深色朝上。先翻上下两翼，再整叠翻入左右两翼。")
            for x, y, u, v, mark in layout["folds"]:
                print(f"{mark}  ({x}, {y}) → ({u}, {v})")
        elif args.pair:
            parent, child = map(number, args.pair)
            if parent > child > Z and child <= (U-R)*parent:
                s = T*(parent-child)/child
                reason = "只在延长线上" if s > U else "恰在尖端"
                parser.error(f"母肩{reason}，沿子片边走到 {100*float(s):.4f}%。"
                             f"须 (1−√2/2)L < b < L，下限约 {float((U-R)*parent):.6f}。")
            h, s = rhombus_pair(parent, child)
            print(f"沿母轴移动 {float(h):.6f}，两片间的遮挡占子片 {100*float(s):.4f}%")
        else:
            result = maple(args.side)
            print("按主片、右斜片、右横片列出。左侧镜像。单位 mm。")
            for name, length, width, (x, y) in zip(
                    ("主", "斜", "横"), result["lengths"], result["widths"], result["roots"]):
                print(f"{name}  长 {float(length):.4f}  宽 {float(width):.4f}  内端 ({float(x):.4f}, {float(y):.4f})")
            print("相邻两片间的遮挡占下片", "、".join(f"{float(v)*100:.4f}%" for v in result["hidden"]))
    except ValueError as exc:
        parser.error(str(exc))
    if args.frame:
        print("仅限上述四翼构造，纸厚和连续折法另验。")
    else:
        print("仅复算成品排布。原纸分配、整纸层序和实折另验。")


if __name__ == "__main__":
    main()
