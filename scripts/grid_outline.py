"""只读检查方正模式的新字稿。输入一个含 parts[].rings 的 12 格坐标文件。"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import sys


def point(v):
    if not isinstance(v, list) or len(v) != 2 or any(type(x) not in (int, float, Fraction) for x in v):
        raise ValueError("每个端点需给两个数值坐标")
    return tuple(4 * Fraction(x) for x in v)


def allowed(p):
    return all(0 <= x <= 48 and x.denominator == 1 for x in p) and (p[0] - p[1]) % 2 == 0


def edge(a, b):
    x, y = (abs(u-v) for u, v in zip(a, b))
    if x == y == 0:
        return None, "零长边"
    if x % 2 or y % 2:
        return None, "横纵走格量须分别为半格整数倍"
    if not x:
        return "竖", None
    if not y:
        return "横", None
    if x == y:
        return "45°", None
    if x == 2 * y:
        return "2∶1", None
    if y == 2 * x:
        return "1∶2", None
    return None, "方向超出方正规则"


def analyze(doc, dots=()):
    if not isinstance(doc, dict) or doc.get("size", 12) != 12:
        raise ValueError("只受理 12 格坐标稿")
    parts = doc.get("parts")
    if not isinstance(parts, list) or not parts:
        raise ValueError("需要非空的 parts 数组")
    errors, counts = [], Counter()
    ring_no = edges = 0
    dots = set(dots)
    for part in parts:
        rs = part.get("rings") if isinstance(part, dict) else None
        if not isinstance(rs, list) or not rs:
            raise ValueError("每个部件需含非空 rings 数组")
        for ring in rs:
            ring_no += 1
            if not isinstance(ring, list) or len(ring) < 3:
                raise ValueError(f"第 {ring_no} 环至少需要三个顶点，首尾自动闭合")
            vs = list(map(point, ring))
            for i, (a, b) in enumerate(zip(vs, vs[1:] + vs[:1]), 1):
                edges += 1
                label, reason = edge(a, b)
                if not allowed(a) or not allowed(b):
                    reason = "端点超框或不属于半格和斜交点"
                elif not reason and ring_no in dots and label != "45°":
                    reason = "指定的点画轮廓须沿 45° 斜线"
                if reason:
                    errors.append(dict(ring=ring_no, edge=i, reason=reason))
                else:
                    counts[label] += 1
    if any(type(n) is not int or not 1 <= n <= ring_no for n in dots):
        raise ValueError("点画环号应从 1 开始，且不能超过总环数")
    return dict(status="invalid" if errors else "passed", rings=ring_no, edges=edges,
                directions=dict(counts), errors=errors,
                scope="只核新字稿端点、步长、方向和指定点画。未查自交、重叠、笔形比例、CP 或可折性。")


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path)
    cli.add_argument("--dots", type=int, nargs="+", default=[], help="从 1 起按部件顺序列出全部点画环号")
    args = cli.parse_args(argv)
    try:
        data = json.loads(args.file.read_text(encoding="utf-8-sig"), parse_float=Fraction)
        result = analyze(data, args.dots)
    except (OSError, ValueError, OverflowError, ZeroDivisionError) as error:
        cli.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    sys.exit(main())
