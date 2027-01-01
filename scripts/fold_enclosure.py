"""在已分开的投影折口上验层位，另按原纸次序统计平行同向折。"""
if __package__:
    from .fold_numbers import rational, number
else:
    from fold_numbers import rational, number


# 同一横向截线在折后遇到两个不同开段。CE 是另一方向投来的折口。
EXAMPLE = {
    "contacts": [
        {"stack": list("ABCDEFGHIJ"), "folds": [["M", "A", "G"], ["M", "B", "F"], ["V", "C", "E"]],
         "ends": ["D"], "through": list("HIJ")},
        {"stack": list("AFGHIJ"), "folds": [["M", "A", "F"], ["V", "G", "H"]],
         "ends": [], "through": list("IJ")},
    ],
    "trace": [["1/2", 0, 1], [1, 1, 0], ["3/2", 0, 0], [2, 1, 1]],
    "near": 1,
}
SCOPE = ("假定每组已经按同一投影开段、同一侧分开，面序自顶到底。"
         "只检查所列折口及可选原纸截线，未验证几何、山谷配向、整纸层序、显色、运动或真实纸厚。")


def _ids(items):
    return isinstance(items, list) and all(
        type(x) is int and x >= 0 or isinstance(x, str) and x.strip() for x in items)


def _contact(data, index):
    """一组的两翼、贯穿面与终止在该段的原纸边须覆盖整叠，且不重不漏。"""
    if not isinstance(data, dict) or set(data) != {"stack", "folds", "through", "ends"}:
        raise ValueError(f"组 {index} 须给 stack、folds、through、ends")
    stack, folds = data["stack"], data["folds"]
    if not _ids(stack) or len(set(stack)) != len(stack) or not stack:
        raise ValueError(f"组 {index} 的层序须列出互异的面编号")
    if not _ids(data["through"]) or not _ids(data["ends"]):
        raise ValueError(f"组 {index} 的 through、ends 应为面编号数组")
    if not isinstance(folds, list) or not folds:
        raise ValueError(f"组 {index} 须给至少一对折口")
    role = data["through"] + data["ends"]
    for row in folds:
        if not isinstance(row, list) or len(row) != 3 or row[0] not in ("M", "V") or not _ids(row[1:]):
            raise ValueError("每个折口须按 [M 或 V, 面号, 面号] 给出")
        role.extend(row[1:])
    if len(role) != len(stack) or set(role) != set(stack):
        raise ValueError(f"组 {index} 的每个面须且仅须归入一个折口、贯穿面或终止纸边")

    rank = {face: i for i, face in enumerate(stack, 1)}
    through = set(data["through"])
    at, rows = {}, []
    for i, (mark, a, b) in enumerate(folds):
        left, right = sorted((rank[a], rank[b]))
        at[left] = at[right] = i
        rows.append(dict(fold=i, mark=mark, span=[left, right], inside=right-left-1))

    # 合法的层位区间只能分离或严格嵌套，后打开的折口应先闭合。
    active = []
    for pos, face in enumerate(stack, 1):
        if face in through and active:
            return {"contact": index, "conflict": "through", "face": face, "fold": active[-1]}
        if pos not in at:
            continue
        i = at[pos]
        if pos == rows[i]["span"][0]:
            active.append(i)
            rows[i]["nesting"] = len(active)
        elif active[-1] != i:
            return {"contact": index, "conflict": "interleaved", "folds": [i, active[-1]]}
        else:
            active.pop()
    return {"contact": index, "depth": len(stack), "folds": rows}


def _trace(data, groups):
    if "trace" not in data:
        if "near" in data:
            raise ValueError("near 须与 trace 一同提供")
        return None
    trace = data["trace"]
    if not isinstance(trace, list) or not trace or trace[0] is None or trace[-1] is None:
        raise ValueError("trace 须按递增的截线坐标给出，首尾须为折口")
    near = rational(data.get("near", 1), "近距", positive=True)
    last, previous = None, None
    run = close = longest = nearest = 0
    seen, events = set(), []
    for event in trace:
        if event is None:
            previous = None
            events.append(None)
            continue
        if not isinstance(event, list) or len(event) != 3:
            raise ValueError("截线记录须为 [坐标, 组号, 折口号] 或 null")
        pos = rational(event[0], "截线坐标")
        group, i = event[1:]
        if (type(group) is not int or not 0 <= group < len(groups) or type(i) is not int
                or not 0 <= i < len(data["contacts"][group]["folds"])):
            raise ValueError("截线的组号或折口号越界，编号从零开始")
        if (group, i) in seen or (last is not None and pos <= last):
            raise ValueError("同一截线不能重用折口，坐标须严格递增")
        seen.add((group, i))
        mark = data["contacts"][group]["folds"][i][0]
        run = run+1 if previous == mark else 1
        close = close+1 if previous == mark and pos-last <= near else 1
        longest, nearest = max(longest, run), max(nearest, close)
        record = dict(position=number(pos), contact=group, fold=i, mark=mark)
        if "conflict" not in groups[group]:
            record["inside"] = groups[group]["folds"][i]["inside"]
        events.append(record)
        last, previous = pos, mark
    return dict(near=number(near), max_same_run=longest, max_close_run=nearest, events=events)


def analyze(data):
    if (not isinstance(data, dict) or not set(data) <= {"contacts", "trace", "near"}
            or not isinstance(data.get("contacts"), list) or not data["contacts"]):
        raise ValueError("须提供非空 contacts 数组，可另给 trace 和 near")
    groups = [_contact(c, i) for i, c in enumerate(data["contacts"])]
    trace = _trace(data, groups)
    conflicts = [g for g in groups if "conflict" in g]
    if conflicts:
        return dict(status="conflict", summary="所列层序有折口交错或夹入贯穿面，先重排纸层。",
                    conflicts=conflicts, scope=SCOPE)
    rows = [row for group in groups for row in group["folds"]]
    inside, depth = max(r["inside"] for r in rows), max(r["nesting"] for r in rows)
    result = dict(status="locally_valid", scope=SCOPE, contacts=groups,
                  max_inside=inside, max_nesting=depth,
                  summary=f"所列折口最多夹 {inside} 层，最深嵌套 {depth} 级（含自身）。")
    if trace is not None:
        result["trace"] = trace
        result["summary"] += f"原纸截线最长连续同向 {trace['max_same_run']} 道，其中近距连续最多 {trace['max_close_run']} 道。"
    return result
