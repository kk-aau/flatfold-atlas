"""一维全折纸带的端折与夹褶判定，保留可回放的原折点编号。"""

if __package__:
    from .fold_numbers import number as _number, rational
else:
    from fold_numbers import number as _number, rational


EXAMPLE = {"lengths": [3, 1, 3, 4], "marks": "MVM"}


def strip_crimp(lengths, marks):
    """段长按原纸从左到右排列。折点从 1 起编号，M 表示山，V 表示谷。"""
    if not isinstance(lengths, list) or not lengths:
        raise ValueError("lengths 须为非空的段长数组")
    if not isinstance(marks, str) or set(marks) - {"M", "V"} or len(marks) != len(lengths) - 1:
        raise ValueError("marks 须为仅含 M 和 V 的字符串，字符数比段数少一")

    # 每项为（左边界原折点号，有效段长）。0 表示当前纸带的左端。
    stack = []
    steps = []

    def window(parts):
        ids = [i for i, _ in parts[1:]]
        return {"creases": ids, "marks": "".join(marks[i - 1] for i in ids),
                "lengths": [_number(q) for _, q in parts]}

    def merge(op, count, span):
        before = window(stack[-count:])
        steps.append({"op": op, "creases": before["creases"], "marks": before["marks"],
                      "before": before["lengths"], "after": _number(span)})
        stack[-count:] = [(stack[-count][0], span)]

    for i, value in enumerate(lengths):
        stack.append((i, rational(value, f"第 {i + 1} 段", positive=True)))
        # 只在栈尾引入了新的相邻关系。暂不做右端折，右侧可能还有未读的纸。
        while len(stack) >= 3:
            (_, a), (left, b), (right, c) = stack[-3:]
            if b > min(a, c) or marks[left - 1] == marks[right - 1]:
                break
            merge("crimp", 3, a - b + c)
        if len(stack) == 2 and stack[0][1] <= stack[1][1]:
            merge("left", 2, stack[1][1])

    # 右端折保留邻段原长，剩余前缀内部无需重新扫描。
    while len(stack) >= 2 and stack[-1][1] <= stack[-2][1]:
        merge("right", 2, stack[-2][1])

    remaining = window(stack)
    blocked = []
    if len(stack) > 1:
        ids = remaining["creases"]
        blocked.append({"op": "left", "creases": ids[:1], "reasons": ["左端段长于邻段"]})
        for j in range(1, len(stack) - 1):
            (_, a), (left, b), (right, c) = stack[j - 1:j + 2]
            reasons = []
            if marks[left - 1] == marks[right - 1]:
                reasons.append("两折点同号")
            if b > a:
                reasons.append("中段长于左邻")
            if b > c:
                reasons.append("中段长于右邻")
            blocked.append({"op": "crimp", "creases": [left, right], "reasons": reasons})
        blocked.append({"op": "right", "creases": ids[-1:], "reasons": ["右端段长于邻段"]})

    return {
        "status": "infeasible" if blocked else "feasible",
        "scope": "指定全部山谷的一维零厚纸带静态平折，允许不等宽，不判全层简单折或显色",
        "summary": (f"还剩 {len(stack) - 1} 个折点，端折和夹褶均受阻，无法平折。"
                    if blocked else f"经 {len(steps)} 步消完全部折点，可以平折。"),
        "steps": steps, "remaining": remaining, "blocked": blocked,
    }


def analyze(data):
    if not isinstance(data, dict) or set(data) != {"lengths", "marks"}:
        raise ValueError("输入对象须且仅须包含 lengths 和 marks")
    return strip_crimp(data["lengths"], data["marks"])
