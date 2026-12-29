"""用 (2,3) 卵石游戏判定无支座平面杆铰图的泛型刚性。"""
from collections import defaultdict

EXAMPLE = {
    "n": 5,
    "edges": [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3], [2, 3], [0, 4]],
}


def _gather(out, u, v):
    """收齐两端的四枚卵石。失败时返回已达到 Laman 上界的可达点集。"""
    # 每点的两枚石子中，恰有 len(out[点]) 枚已用于出边。
    while out[u] or out[v]:
        parent = {u: None, v: None}
        stack = [u, v]
        while stack:
            x = stack.pop()
            if x not in (u, v) and len(out[x]) < 2:
                # 从空闲石子所在处逆转整条路径，只改变起点和终点的空闲数。
                while parent[x] is not None:
                    p = parent[x]
                    out[p].remove(x)
                    out[x].append(p)
                    x = p
                break
            for y in out[x]:
                if y not in parent:
                    parent[y] = x
                    stack.append(y)
        else:
            # 可达集无外指出边，且至多余三枚石子。由旧边独立性知恰余三枚。
            return list(parent)
    return None


def rigidity(n, edges):
    """点号为 0 到 n−1，含孤立点。按输入顺序提取一个极大独立边集。"""
    if type(n) is not int or n < 2:
        raise ValueError("n 须为至少 2 的整数")
    if not isinstance(edges, list):
        raise ValueError("edges 须为边数组")
    out = defaultdict(list)
    seen = set()
    independent, redundant = [], []
    witness = None
    for i, pair in enumerate(edges):
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f"edges[{i}] 须为两个点号组成的数组")
        u, v = pair
        if any(type(x) is not int or not 0 <= x < n for x in pair):
            raise ValueError(f"edges[{i}] 的点号须为 0 到 n−1 的整数")
        if u == v:
            raise ValueError(f"edges[{i}] 是自环")
        key = (min(u, v), max(u, v))
        if key in seen:
            raise ValueError(f"edges[{i}] 重复指定了同一条无向边")
        seen.add(key)

        tight = _gather(out, u, v)
        if tight is None:
            out[u].append(v)
            independent.append([u, v])
        else:
            redundant.append([u, v])
            if witness is None:
                witness = {"edge": [u, v], "vertices": tight}

    rank, target = len(independent), 2 * n - 3
    rigid = rank == target
    return {
        "status": "generically_rigid" if rigid else "generically_flexible",
        "scope": "无支座二维杆铰简单图的泛型局部刚性，不判特殊坐标、刚性折面或三维运动。",
        "summary": (f"独立杆 {rank} 条，达到 {target} 条，框架泛型刚性。" if rigid else
                    f"独立杆 {rank} 条，扣除整体运动后泛型自由度为 {target - rank}。"),
        "generically_rigid": rigid,
        "rank": rank,
        "target_rank": target,
        "generic_dof": target - rank,
        "independent_edges": independent,
        "redundant_edges": redundant,
        "first_witness": witness,
    }


def analyze(data):
    """读取仅含 n 和 edges 的 JSON 对象。"""
    if not isinstance(data, dict) or set(data) != {"n", "edges"}:
        raise ValueError("输入对象须含且仅含 n 和 edges")
    return rigidity(data["n"], data["edges"])
