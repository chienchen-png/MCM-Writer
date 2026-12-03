"""Check that a manuscript edit stays within selected original lines and preserves math."""
import argparse
import difflib
import json
import re
from pathlib import Path
from process_ops import configure_stdio


MATH = re.compile(
    r"\\begin\{(equation\*?|align\*?|gather\*?|multline\*?)\}.*?\\end\{\1\}"
    r"|\\\[.*?\\\]|\\\(.*?\\\)|(?<!\\)\$\$.*?(?<!\\)\$\$|(?<!\\)\$[^$]*?(?<!\\)\$",
    re.S,
)


def check_revision(before, after, ranges, preserve_numbers=True):
    old = before.splitlines(keepends=True)
    new = after.splitlines(keepends=True)
    allowed = set()
    for start, end in ranges:
        if start < 1 or end < start or end > len(old):
            raise ValueError("允许范围必须指向修改前的有效行号")
        allowed.update(range(start - 1, end))
    issues = []
    for operation, i, j, _, _ in difflib.SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes():
        if operation == "equal":
            continue
        covered = set(range(i, j)) if j > i else {i}
        if not covered <= allowed:
            issues.append(f"改动超出授权行 {i+1} 至 {max(i+1, j)}")
    if [m.group() for m in MATH.finditer(before)] != [m.group() for m in MATH.finditer(after)]:
        issues.append("数学表达式发生变化，请对照用户对公式的修改要求逐项核实")
    number = r"(?<![\w])\d+(?:\.\d+)?"
    if preserve_numbers and re.findall(number, before) != re.findall(number, after):
        issues.append("数字出现变化，请逐项核对结果来源")
    return issues


if __name__ == "__main__":
    configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True, type=Path)
    parser.add_argument("--after", required=True, type=Path)
    parser.add_argument("--range", required=True, action="append", dest="ranges",
                        help="修改前原文的允许行号，形如 12:16，可重复")
    parser.add_argument("--allow-numbers", action="store_true", help="本次任务明确涉及数字调整时使用")
    args = parser.parse_args()
    try:
        ranges = [tuple(map(int, span.split(":"))) for span in args.ranges]
        if any(len(span) != 2 for span in ranges):
            raise ValueError("范围格式应为 起始行:末行")
        issues = check_revision(args.before.read_text(encoding="utf8"),
                                args.after.read_text(encoding="utf8"), ranges,
                                preserve_numbers=not args.allow_numbers)
        print(json.dumps({"issues": issues}, ensure_ascii=False, indent=2))
        raise SystemExit(1 if issues else 0)
    except (ValueError, OSError) as exc:
        parser.exit(1, str(exc) + "\n")
