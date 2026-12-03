#!/usr/bin/env python3
"""Validate structural invariants of editable, uncompressed draw.io files."""

from __future__ import annotations

import argparse
import html
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def geometry(cell: ET.Element) -> tuple[float, float, float, float] | None:
    node = cell.find("mxGeometry")
    if node is None or node.get("relative") == "1":
        return None
    try:
        return tuple(float(node.get(key, "0")) for key in ("x", "y", "width", "height"))  # type: ignore[return-value]
    except ValueError:
        return None


def plain_text(value: str) -> str:
    text = html.unescape(value)
    for marker in ("<br>", "<br/>", "<br />"):
        text = text.replace(marker, " ")
    while "<" in text and ">" in text:
        start = text.find("<")
        end = text.find(">", start)
        if end < 0:
            break
        text = text[:start] + text[end + 1 :]
    return " ".join(text.split())


def overlaps(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    overlap_w = min(ax + aw, bx + bw) - max(ax, bx)
    overlap_h = min(ay + ah, by + bh) - max(ay, by)
    return overlap_w > 4 and overlap_h > 4


def validate(path: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        return [f"无法读取 XML: {exc}"], warnings

    if root.tag != "mxfile":
        errors.append("根元素必须是 mxfile")

    cells = root.findall(".//mxCell")
    ids = [cell.get("id", "") for cell in cells]
    duplicates = sorted({cell_id for cell_id in ids if cell_id and ids.count(cell_id) > 1})
    if duplicates:
        errors.append("重复 ID: " + ", ".join(duplicates))

    known = set(ids)
    for cell in cells:
        cell_id = cell.get("id", "<unknown>")
        if cell.get("vertex") == "1" and geometry(cell) is None:
            errors.append(f"节点 {cell_id} 缺少有效的绝对 mxGeometry")
        if cell.get("edge") == "1":
            for attr in ("source", "target"):
                ref = cell.get(attr)
                if ref and ref not in known:
                    errors.append(f"连线 {cell_id} 的 {attr} 引用不存在: {ref}")

        label = plain_text(cell.get("value", ""))
        if len(label) > 42:
            warnings.append(f"节点 {cell_id} 文本较长({len(label)} 字符)，建议换行或加宽")

    models = root.findall(".//mxGraphModel")
    if not models:
        errors.append("缺少 mxGraphModel")
    for model in models:
        page_w = float(model.get("pageWidth", "827"))
        page_h = float(model.get("pageHeight", "1169"))
        for cell in model.findall(".//mxCell[@vertex='1']"):
            box = geometry(cell)
            if not box or cell.get("parent") not in {"1", None}:
                continue
            x, y, width, height = box
            if x < 0 or y < 0 or x + width > page_w or y + height > page_h:
                warnings.append(f"顶层节点 {cell.get('id')} 超出页面边界")

        by_parent: dict[str, list[tuple[ET.Element, tuple[float, float, float, float]]]] = {}
        for cell in model.findall(".//mxCell[@vertex='1']"):
            box = geometry(cell)
            style = cell.get("style", "")
            if (
                box is None
                or cell.get("mcmRole") in {"container", "overlay"}
                or style.startswith("text;")
                or "fillColor=none" in style
                or "shape=flexArrow" in style
            ):
                continue
            by_parent.setdefault(cell.get("parent", "1"), []).append((cell, box))

        for siblings in by_parent.values():
            for index, (left, left_box) in enumerate(siblings):
                for right, right_box in siblings[index + 1 :]:
                    if overlaps(left_box, right_box):
                        warnings.append(
                            f"同层节点可能重叠: {left.get('id')} / {right.get('id')}"
                        )

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args()

    failed = False
    for path in args.files:
        errors, warnings = validate(path)
        print(f"[{path}]")
        for warning in warnings:
            print(f"WARN: {warning}")
        for error in errors:
            print(f"ERROR: {error}")
        if not errors and not warnings:
            print("OK")
        elif not errors:
            print("OK (含警告)")
        failed = failed or bool(errors)
    return 1 if failed else 0


if __name__ == "__main__":
    from process_ops import configure_stdio
    configure_stdio()
    sys.exit(main())
