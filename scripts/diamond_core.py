"""斜方心十二线基本型。一张方纸，原纸坐标向右、向下，正面朝上。"""
import math

if __package__:
    from .fold_numbers import rational, number
else:
    from fold_numbers import rational, number

EXAMPLE = {"paper": 24, "core": 12}
SCOPE = ("只计算正中斜方心的十二线基本型。纸幅条件按有理数平方比较，图线坐标为近似值。"
         "叠层按方法卡的八个对称三角区计算，未验证另加笔画、连续折叠或纸厚。")


def analyze(data):
    if not isinstance(data, dict) or set(data) not in (
            {"paper", "core"}, {"half_diagonal", "core"}):
        raise ValueError("须给 core，并在 paper 和 half_diagonal 中选一个")
    c = rational(data["core"], "方心边长", positive=True)
    if "paper" in data:
        n = rational(data["paper"], "原纸边长", positive=True)
        ratio2 = n * n / (2 * c * c)
    else:
        d = rational(data["half_diagonal"], "原纸半对角线", positive=True)
        ratio2 = (d / c) ** 2
    base = dict(scope=SCOPE, core=number(c), mean=number(2 * ratio2))
    if ratio2 <= 1:
        return dict(base, status="too_small", summary="原纸无法给完整斜方心的四个顶点留出正宽余边。")
    if 4 * ratio2 > 9:
        return dict(base, status="outside",
                    summary="这套十二线折法超出方心适用范围。可缩小纸幅或另设回折后重验。")
    try:
        side = float(c)
        t = float(ratio2 - 1) / (math.sqrt(float(ratio2)) + 1)
    except OverflowError:
        raise ValueError("数值过大，请换用合适单位") from None
    boundary = 4 * ratio2 == 9
    if (not math.isfinite(side * 3) or side < 1e-100
            or t < 1e-10 or (not boundary and .5 - t < 1e-10)):
        return dict(base, status="near_limit", summary="数值太接近退化边界，未输出浮点折线。")

    r = side / math.sqrt(2)
    b = r * t
    m = r + b
    n = 2 * m
    lines, core = [], []
    # 绕原纸中心顺时针转四次。每一条连续线只记一次。
    for k in range(4):
        def turn(x, y):
            for _ in range(k):
                x, y = n - y, x
            return [x, y]
        core.append(turn(m, b))
        lines.extend([["V", *turn(0, m + b), *turn(m + b, 0)],
                      ["M", *turn(0, b), *turn(n, b)],
                      ["V", *turn(0, 2 * b), *turn(2 * b, 0)]])

    # 先按原纸左上八分之一处的材料来源记层，面积为整幅成品占比。
    regions = [
        {"stack": ["底三角", "方心"], "share": 4 * (.5 - t) ** 2},
        {"stack": ["斜带", "底三角", "方心"], "share": 4 * t * (1 - 2 * t)},
        {"stack": ["边中片", "斜带", "底三角", "方心"], "share": 2 * t * t},
        {"stack": ["角方片", "回折片", "斜带", "底三角", "方心"], "share": 2 * t * t},
    ]
    regions = [row for row in regions if row["share"] > 0]
    return dict(base, status="limit" if boundary else "layout", paper_approx=n,
                half_diagonal_approx=side * (1 + t), inset=b, t=t, core_vertices=core,
                creases=lines, corner_landing=[side * (.5 - t), side / 2],
                landed_regions=regions, peak=5, front_share=4 * t - 6 * t * t,
                summary=("纸角刚好触及成品边中点。仅列正面积区，须另查接触。"
                         if boundary else "四条内谷、四条横竖山、四条角谷。基本型最厚 5 层。"))
