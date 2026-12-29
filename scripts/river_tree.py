"""从圆半径与河流两岸的叶分割重建无二度节点的带权树。"""
from collections import defaultdict
from fractions import Fraction
from itertools import count

if __package__:
    from .fold_numbers import number, rational
else:
    from fold_numbers import number, rational


EXAMPLE = {
    "leaves": {"A": 1, "B": 1, "C": 1, "D": 1},
    "rivers": [{"side": ["A", "B"], "width": "3/2"}],
}
SCOPE = "仅检验给定分割能否共存于抽象树，并按给定长度合并无分叉的连续区段。"
_DEFAULT = object()


def reconstruct(leaves, rivers, *, reference=_DEFAULT):
    """各河只列一岸，其余叶属另一岸。每项贡献独立的正长度。"""
    if not isinstance(leaves, dict) or len(leaves) < 2:
        raise ValueError("leaves 须按名称给出至少两个叶尖及其长度")
    if any(not isinstance(k, str) or not k or k.strip() != k for k in leaves):
        raise ValueError("叶名须为非空字符串，且首尾无空白")
    if reference is _DEFAULT:
        reference = min(leaves)
    if not isinstance(reference, str) or reference not in leaves:
        raise ValueError("reference 须为已列出的叶名")
    if not isinstance(rivers, list):
        raise ValueError("rivers 须为数组，无河时使用空数组")

    # 根取参照叶本身。它的叶边对应整个余集，两叶时两条叶边也归入同一组。
    all_leaves = frozenset(leaves)
    rest = all_leaves - {reference}
    lengths = defaultdict(Fraction)
    sources = {}
    for name, value in leaves.items():
        group = rest if name == reference else frozenset([name])
        lengths[group] += rational(value, "叶长", positive=True)
    for i, river in enumerate(rivers, 1):
        if not isinstance(river, dict) or set(river) != {"side", "width"}:
            raise ValueError(f"第 {i} 条河须且仅须有 side 和 width")
        side = river["side"]
        if not isinstance(side, list) or any(
                not isinstance(k, str) or k not in leaves for k in side):
            raise ValueError(f"第 {i} 条河的 side 须为已有叶名的数组")
        group = frozenset(side)
        if len(group) != len(side) or not group or group == all_leaves:
            raise ValueError(f"第 {i} 条河两岸均须有叶，且叶名不得重复")
        if reference in group:
            group = all_leaves - group
        lengths[group] += rational(river["width"], "河宽", positive=True)
        sources.setdefault(group, i)

    # 按叶数递减插入，每片叶只记当前包含它的最小组。
    ids = (f"N{i}" for i in count(1) if f"N{i}" not in leaves)
    nodes = {None: reference}
    owner = dict.fromkeys(rest)
    edges = []
    for group in sorted(lengths, key=len, reverse=True):
        parent = owner[min(group)]
        if parent is not None and any(owner[k] != parent for k in group):
            # 选最小的相交旧组。新组不大于它，且有叶落在它之外。
            other = min((owner[k] for k in group), key=lambda g: (len(g), sources.get(g, 0)))
            indices = [sources[other], sources[group]]
            a, b = (set(rivers[i - 1]["side"]) for i in indices)
            return {
                "status": "conflict", "scope": SCOPE,
                "summary": "两条河的分割交叉，四种两岸组合都有叶，无法同属一棵树。",
                "rivers": indices,
                "witness": {
                    "both": min(a & b), "first_only": min(a - b),
                    "second_only": min(b - a), "neither": min(all_leaves - a - b),
                },
            }
        node = next(iter(group)) if len(group) == 1 else next(ids)
        nodes[group] = node
        q = lengths[group]
        edges.append([nodes[parent], node, number(q)])
        for k in group:
            owner[k] = group
    return {
        "status": "valid", "scope": SCOPE,
        "summary": f"{len(leaves)} 个叶尖的分割相容，合并二度节点后得到 {len(edges)} 条边。",
        "edges": edges, "reference": reference,
    }


def analyze(data):
    """未指定参照叶时按叶名字典序选取。"""
    keys = {"leaves", "rivers"}
    if not isinstance(data, dict) or not keys <= data.keys() <= keys | {"reference"}:
        raise ValueError("须提供 leaves、rivers，可选 reference，不能有其他字段")
    return reconstruct(**data)
