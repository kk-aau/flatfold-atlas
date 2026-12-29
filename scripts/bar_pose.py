"""用有理数消元核对给定平面杆铰构型的一阶刚性和自应力。"""
from fractions import Fraction

if __package__:
    from . import bar_rigidity
    from .fold_numbers import number, rational
else:
    import bar_rigidity
    from fold_numbers import number, rational


EXAMPLE = {"points": [[0, 0], [1, 0], [2, 0]], "edges": [[0, 1], [1, 2], [2, 0]]}


def _kernel(rows, width):
    """返回秩和一个非零核向量。另存阶梯行，保留原矩阵供转置。"""
    basis = {}
    for row in rows:
        for col, pivot in basis.items():
            if row[col]:
                factor = row[col]
                row = [x - factor*y for x, y in zip(row, pivot)]
        col = next((i for i, x in enumerate(row) if x), None)
        if col is not None:
            basis[col] = [x / row[col] for x in row]

    free = next((i for i in range(width) if i not in basis), None)
    if free is None:
        return len(basis), None
    vector = [Fraction(0)] * width
    vector[free] = Fraction(1)
    # 每个新主元行都已消去所有旧主元，按插入的逆序回代。
    for col, row in reversed(basis.items()):
        vector[col] = -sum(x*y for x, y in zip(row, vector) if x and y)
    return len(basis), vector


def pose(points, edges):
    """点号从 0 开始。速度按点序、自应力系数按杆序返回。"""
    if not isinstance(points, list) or len(points) < 2:
        raise ValueError("points 须为至少两个不同平面点组成的数组")
    coords = []
    for i, point in enumerate(points):
        if not isinstance(point, list) or len(point) != 2:
            raise ValueError(f"points[{i}] 须为两个坐标组成的数组")
        coords.append(tuple(rational(x, f"points[{i}] 的坐标") for x in point))
    n = len(coords)
    if len(set(coords)) != n:
        raise ValueError("铰点坐标不能重合")
    generic = bar_rigidity.analyze({"n": n, "edges": edges})

    # 扣除平移令首点速度为零。再选末点绕首点转动时非零的一维令其为零。
    # 任一速度都能唯一减去整体运动满足这三项，删列不改变像空间和左核。
    locked = 2*n - 1 if coords[-1][0] != coords[0][0] else 2*n - 2
    matrix = []
    for i, j in edges:
        row = [Fraction(0)] * (2*n)
        for axis in range(2):
            delta = coords[i][axis] - coords[j][axis]
            row[2*i + axis], row[2*j + axis] = delta, -delta
        del row[locked]
        matrix.append(row[2:])

    rank, velocity = _kernel(matrix, 2*n - 3)
    dof = 2*n - 3 - rank
    if velocity is not None:
        velocity = [0, 0] + [number(x) for x in velocity]
        velocity.insert(locked, 0)
        velocity = [velocity[i:i+2] for i in range(0, 2*n, 2)]
    stress = None
    if len(edges) > rank:
        _, coefficients = _kernel(zip(*matrix), len(edges))
        stress = [number(x) for x in coefficients]

    return {
        "status": "infinitesimally_flexible" if dof else "infinitesimally_rigid",
        "scope": "只验无支座平面定长杆系的给定构型。无穷小运动不保证能延伸成有限运动。",
        "summary": (f"当前秩 {rank}，泛型秩 {generic['rank']}。非平凡无穷小自由度 {dof}，"
                    f"自应力空间维数 {len(edges) - rank}。"),
        "rank": rank,
        "generic_rank": generic["rank"],
        "rank_drop": generic["rank"] - rank,
        "infinitesimal_dof": dof,
        "stress_dimension": len(edges) - rank,
        "velocity_witness": velocity,
        "stress_witness": stress,
    }


def analyze(data):
    if not isinstance(data, dict) or set(data) != {"points", "edges"}:
        raise ValueError("输入对象须含且仅含 points 和 edges")
    return pose(**data)
