"""复算 Brandon Wong 的 SEARCH-22.5 四分支练习，仅适用于以下两例。

https://225.designorigami.net/view?id=2d42
https://225.designorigami.net/view?id=3b247
保留公开导出时的零起始顶点号和边号。练习把 F 另作待定折边，补方向免费。
核对零厚度静态层序，不判断实折路径或显色。仅最后展示面积时使用浮点数。
"""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from functools import cmp_to_key, total_ordering
from itertools import combinations, product
from math import sqrt


@total_ordering
@dataclass(frozen=True)
class Q:
    """a + b√2，异号时比较平方，避免在重边处引入舍入误差。"""
    a: Fraction
    b: Fraction = Fraction(0)

    def __add__(self, v):
        return Q(self.a + v.a, self.b + v.b)

    def __sub__(self, v):
        return Q(self.a - v.a, self.b - v.b)

    def __mul__(self, v):
        return Q(self.a*v.a + 2*self.b*v.b, self.a*v.b + self.b*v.a)

    def __truediv__(self, v):
        num = self * Q(v.a, -v.b)
        den = v.a*v.a - 2*v.b*v.b
        return Q(num.a/den, num.b/den)

    def __lt__(self, v):
        d = self - v
        if d.b < 0:
            return d.a < 0 or d.a*d.a < 2*d.b*d.b
        return d.a < 0 and d.a*d.a > 2*d.b*d.b

    def __float__(self):
        return float(self.a) + float(self.b)*sqrt(2)


def q(a, b=0):
    return Q(Fraction(a, 4), Fraction(b, 4))


Z, U, H = q(0), q(4), q(2)
T, R = q(-4, 4), q(0, 2)  # tan 22.5°, √2/2
CASES = {
    "2d.42": (
        [(Z, Z), (H, H), (Z, U), (U, Z), (U, U), (T*H, H), (H, T*H), (R, R), (R*H, R*H)],
        [(0, 3, "B"), (0, 2, "B"), (1, 2, "V"), (1, 3, "V"), (2, 4, "B"), (3, 4, "B"),
         (5, 1, "M"), (2, 5, "M"), (0, 5, "M"), (6, 3, "M"), (6, 1, "M"), (0, 6, "M"),
         (7, 3, "M"), (7, 4, "M"), (2, 7, "M"), (1, 7, "F"), (0, 8, "V"), (8, 1, "V"),
         (8, 6, "F"), (5, 8, "F")],
        (Q(Fraction(43, 100)), Q(Fraction(5, 100))),
    ),
    "3b.247": (
        [(Z, Z), (T, T), (Z, U), (T, U-T), (U, Z), (U, U), (T*H, H), (R, U-R), (R, R)],
        [(0, 1, "V"), (0, 4, "B"), (0, 2, "B"), (1, 3, "V"), (2, 3, "V"), (2, 5, "B"),
         (4, 5, "B"), (0, 6, "M"), (6, 1, "M"), (6, 3, "M"), (2, 6, "M"), (2, 8, "M"),
         (3, 8, "V"), (1, 7, "V"), (0, 7, "M"), (8, 5, "M"), (7, 4, "M"), (7, 8, "M")],
        (Q(Fraction(3, 10)), Q(Fraction(4, 10))),
    ),
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sub(p, q):
    return p[0]-q[0], p[1]-q[1]


def cross(u, v):
    return u[0]*v[1] - u[1]*v[0]


def dot(u, v):
    return u[0]*v[0] + u[1]*v[1]


def side(a, b, p):
    return cross(sub(b, a), sub(p, a))


def ring(poly):
    return zip(poly, poly[1:] + poly[:1])


def material(points, edges):
    """按极角排序半边，沿每条有向边左侧取面。原几何已在交点处拆线。"""
    graph = defaultdict(list)
    for i, j, _ in edges:
        graph[i].append(j)
        graph[j].append(i)
    for i, neighbors in graph.items():
        def compare(j, k):
            u, v = sub(points[j], points[i]), sub(points[k], points[i])
            def half(x, y):
                return y < Z or (y == Z and x < Z)
            if half(*u) != half(*v):
                return half(*u) - half(*v)
            d = cross(u, v)
            return (d < Z) - (Z < d)
        neighbors.sort(key=cmp_to_key(compare))
    faces, seen, area = [], set(), Z
    for a, b, _ in edges:
        for i, j in ((a, b), (b, a)):
            face = []
            while (i, j) not in seen:
                seen.add((i, j))
                face.append(i)
                i, j = j, graph[j][graph[j].index(i)-1]
            if not face:
                continue
            s = sum((cross(points[u], points[v]) for u, v in ring(face)), Z) * H
            if s < Z:  # 纸外
                continue
            require(s > Z and all(side(points[u], points[v], points[k]) > Z
                                   for u, v in ring(face) for k in face if k not in (u, v)),
                    "仅适用于严格凸的材料面")
            area += s
            faces.append(face)
    require(area == U, "原纸面积不守恒")
    return faces


def project(points, edges, faces):
    """固定面 0。沿公共边反转定向，用边上坐标和有向高恢复相邻面。"""
    owner = {(i, j): f for f, face in enumerate(faces) for i, j in ring(face)}
    image = {v: points[v] for v in faces[0]}
    front, todo = {0: True}, [0]
    while todo:
        f = todo.pop()
        for i, j in ring(faces[f]):
            g = owner.get((j, i))
            if g is None:
                continue
            if g not in front:
                todo.append(g)
                front[g] = not front[f]
            require(front[g] != front[f], "沿折边未反转定向")
            u, v = sub(points[j], points[i]), sub(image[j], image[i])
            for k in faces[g]:
                w = sub(points[k], points[i])
                x = dot(u, w) / dot(u, u)
                y = (cross(u, w) if front[g] else cross(w, u)) / dot(u, u)
                p = image[i][0] + x*v[0] - y*v[1], image[i][1] + x*v[1] + y*v[0]
                require(image.setdefault(k, p) == p, "反射路径不闭合")
    require(len(front) == len(faces), "材料面不连通")
    hinges = {}
    for e, (i, j, mark) in enumerate(edges):
        a, b = owner.get((i, j)), owner.get((j, i))
        require((None in (a, b)) == (mark == "B"), "折边与纸边分类不符")
        if mark != "B":
            hinges[e] = (a, b) if front[a] else (b, a)
    polygons = []
    for f, face in enumerate(faces):
        for i, j in combinations(face, 2):
            u, v = sub(points[i], points[j]), sub(image[i], image[j])
            require(dot(u, u) == dot(v, v), "面片不保距")
        polygons.append([image[i] for i in (face if front[f] else face[::-1])])
    return image, polygons, hinges


def coverage(polygons, witness):
    """凸面共有严格内点，且并集覆盖凸包边界，则内点到边界的线段填满凸包。"""
    spans = [edge for poly in polygons for edge in ring(poly)]
    require(all(side(a, b, witness) > Z for a, b in spans), "未证实共同内点，不能枚举全序")
    points = set(p for p, _ in spans)
    border = set()
    for a, b in spans:
        if any(side(a, b, p) < Z for p in points):
            continue
        cuts = sorted(p for p in points if side(a, b, p) == Z and min(a, b) <= p <= max(a, b))
        if b < a:
            cuts.reverse()
        border.update(zip(cuts, cuts[1:]))
    require(border and Counter(a for a, _ in border) == Counter(b for _, b in border),
            "未证实凸包边界完整覆盖")
    return sum((cross(a, b) for a, b in border), Z) * H


def pierces(a, b, polygon):
    """用每条边的开半平面裁剪折口，单点接触、贴边不计。"""
    lo, hi = Z, U
    for p, q in ring(polygon):
        x, y = side(p, q, a), side(p, q, b)
        if max(x, y) <= Z:
            return False
        if x <= Z:
            lo = max(lo, x/(x-y))
        if y <= Z:
            hi = min(hi, x/(x-y))
    return lo < hi


def constraints(edges, image, polygons, hinges):
    triples, pairs = [], []
    for e, (a, b) in hinges.items():
        i, j, _ = edges[e]
        p, q = sorted((image[i], image[j]))
        for t, polygon in enumerate(polygons):
            if pierces(p, q, polygon):
                triples.append((a, b, t))
        for h, (c, d) in hinges.items():
            if h >= e:
                continue
            i, j, _ = edges[h]
            u, v = sorted((image[i], image[j]))
            if side(p, q, u) == side(p, q, v) == Z and max(p, u) < min(q, v):
                # 共同内点已保证共线折口都朝同一侧。
                pairs.append((a, b, c, d))
    return triples, pairs


def orders(n, triples, pairs):
    """自底向上。平面不得插在折口中间。两个重合折口不能按 ABAB 闭合。"""
    forbid, linked = defaultdict(list), defaultdict(list)
    for a, b, t in triples:
        forbid[t].append((a, b))
    for a, b, c, d in pairs:
        for i, j, x, y in ((a, b, c, d), (c, d, a, b)):
            linked[i].append((j, x, y))
            linked[j].append((i, x, y))
    rank = [-1]*n

    def visit(k):
        if k == n:
            yield tuple(rank)
            return
        for t in range(n):
            if rank[t] >= 0:
                continue
            if any((rank[a] < 0) != (rank[b] < 0) for a, b in forbid[t]):
                continue
            if any(rank[j] >= 0 and min(rank[x], rank[y]) < 0 and rank[j] < max(rank[x], rank[y])
                   for j, x, y in linked[t]):
                continue
            rank[t] = k
            yield from visit(k+1)
            rank[t] = -1
    yield from visit(0)


def solve(points, edges, witness):
    faces = material(points, edges)
    image, polygons, hinges = project(points, edges, faces)
    area = coverage(polygons, witness)
    triples, pairs = constraints(edges, image, polygons, hinges)
    original = {e: edges[e][2] for e in hinges}
    stars = {i: [e for e in hinges if i in edges[e][:2]] for i, (x, y) in enumerate(points)
             if Z < x < U and Z < y < U}

    def imbalance(marks):
        return {i: sum((marks[e] == "M") - (marks[e] == "V") for e in star)
                for i, star in stars.items()}

    def changes(marks):
        edits = tuple(e for e in hinges if original[e] in "MV" and marks[e] != original[e])
        free = tuple((e, marks[e]) for e in hinges if original[e] == "F")
        return edits, free

    local = set()
    for assignment in product("MV", repeat=len(hinges)):
        marks = dict(zip(hinges, assignment))
        if all(abs(d) == 2 for d in imbalance(marks).values()):
            local.add(changes(marks))
    legal, examples = Counter(), {}
    for rank in orders(len(faces), triples, pairs):
        marks = {e: "V" if rank[a] < rank[b] else "M" for e, (a, b) in hinges.items()}
        key = changes(marks)
        require(key in local, "层序与前川必要条件不符")
        legal[key] += 1
        if key not in examples:
            examples[key] = sorted(range(len(faces)), key=rank.__getitem__)
    require(legal, "本次练习未找到合法静态层序")
    return dict(faces=faces, area=area, original=imbalance(original), local=local, legal=legal,
                triples=len(triples), pairs=len(pairs), examples=examples)


def minimum(keys):
    cost = min(len(edits) for edits, _ in keys)
    return cost, sorted(key for key in keys if len(key[0]) == cost)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, help="单跑一例，另列面号与第一种最优分配的层序示例")
    args = parser.parse_args()
    for name in ([args.case] if args.case else CASES):
        r = solve(*CASES[name])
        legal, area = r["legal"], float(r["area"])
        low, candidates = minimum(r["local"])
        best, winners = minimum(legal)
        print(f"{name}  原赋值各内点 M-V（F 平线不计）{r['original']}")
        print(f"  全部内边折平，F 补方向免费。前川最少改 {low} 段，共 {len(candidates)} 种，"
              f"其中整纸可行 {sum(k in legal for k in candidates)} 种")
        for edits, free in candidates:
            if (edits, free) not in legal:
                print(f"  通过前川却无层序的例子，改向 {edits}  另指定 {dict(free)}")
                break
        print(f"  共同内点已核验，峰值 {len(r['faces'])} 层，覆盖 {area:.6%}，平均 {1/area:.6f} 层")
        print(f"  排除穿插后共 {legal.total()} 个层序，最少改 {best} 段，"
              f"{len(winners)} 种分配，{sum(legal[k] for k in winners)} 个层序")
        for edits, free in winners:
            print(f"    改向 {edits}  另指定 {dict(free)}  层序 {legal[edits, free]}")
        if args.case:
            print(f"  原纸各面顶点（面号从 0 起）{r['faces']}")
            print(f"  首种最优分配的一组层序（底到顶）{r['examples'][winners[0]]}")


if __name__ == "__main__":
    main()
