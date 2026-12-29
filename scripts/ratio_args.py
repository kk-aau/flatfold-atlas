"""命令行中的有理数。保留符号和分数，不先转成浮点数。"""
import argparse
from fractions import Fraction
import sys


def rational(text):
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("请使用整数、小数或分母非零的分数") from exc


def parse_coordinates(parser):
    # argparse 把 -1/2 当作选项。前置空白使其按参数值读取，Fraction 能直接解析。
    return parser.parse_args([" " + s if s.startswith("-") and s[1:2].isdigit() else s
                              for s in sys.argv[1:]])
