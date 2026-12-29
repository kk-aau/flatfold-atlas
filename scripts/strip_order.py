"""等宽条带逐道全折。固定最左条正面朝上，层序从上到下。"""
import argparse
from string import ascii_uppercase


def front_up(face):
    """原纸面号自左向右由 0 起，过一道折线就翻面一次。"""
    return face % 2 == 0


def strip_orders(marks):
    """按原纸顺序插入下一条，已有条带的相对次序不变。"""
    if not isinstance(marks, str) or not marks or set(marks) - {"M", "V"}:
        raise ValueError("请从左到右输入非空的山谷串，只用 M 和 V")

    def extend(pile):
        i = len(pile) - 1
        if i == len(marks):
            yield pile
            return
        # 山折时正面朝上的那条在上，谷折时在下。
        left_above = (marks[i] == "M") == front_up(i)
        rank = pile.index(i)
        slots = range(rank + 1, len(pile) + 1) if left_above else range(rank + 1)
        for slot in slots:
            # 新折口两翼之间，旧的同侧折口必须两翼都在或都不在。
            inside = set(pile[rank + 1:slot] if left_above else pile[slot:rank])
            if any((j in inside) != (j + 1 in inside) for j in range(i % 2, i, 2)):
                continue
            yield from extend(pile[:slot] + (i + 1,) + pile[slot:])

    return extend((0,))


def visible_colors(pile):
    return ("正色" if front_up(pile[0]) else "反色",
            "反色" if front_up(pile[-1]) else "正色")


def label(face):
    return ascii_uppercase[face] if face < 26 else f"#{face + 1}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("marks", nargs="?", default="MMV", help="从左到右，M 山、V 谷")
    args = parser.parse_args()
    try:
        orders = strip_orders(args.marks)
    except ValueError as error:
        parser.error(str(error))
    faces = range(len(args.marks) + 1)
    print("朝上面", " ".join(label(i) + ("正" if front_up(i) else "反") for i in faces))
    count = 0
    for count, pile in enumerate(orders, 1):
        top, bottom = visible_colors(pile)
        print("从上到下", " ".join(map(label, pile)), "上看", label(pile[0]), top,
              "下看", label(pile[-1]), bottom)
    print(args.marks, "静态层序数", count)
