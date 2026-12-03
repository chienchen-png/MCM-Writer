#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_drawio.py —— L 类 .drawio 源文件校验

在结构完整性之外，本脚本还把 `spec-logic.md` 中的视觉规范变成可自动检查的项。
结构错误会让文件打不开或渲染异常，视觉规范错误则更难发现：文件正常打开、看上去
也没问题，但成图与同篇其余图不一致，或黑白印刷后类别不可辨。

检查分四组：

  一、结构     根元素、重复 id、缺失几何、悬空引用、越界、同层重叠
  二、版式     页面宽度、字号、文本长度、节点数
  三、配色     填充与描边是否取自语义色表、灰度的类别可分性
  四、语义     承载语义的箭头是否写了文字

用法：

    python validate_drawio.py 文件.drawio [更多文件…]
    python validate_drawio.py --stats 文件.drawio      # 额外打印统计摘要
    python validate_drawio.py --quiet 文件.drawio      # 只报异常
    python validate_drawio.py --dir 目录               # 校验目录下全部 .drawio

返回值：存在 ERROR 时为 1，否则为 0。WARN 不影响返回值。
"""

from __future__ import annotations

import argparse
import html
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# 终端按 UTF-8 输出，避免 Windows 默认代码页在中文上乱码
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass


# ============================================================================
# 规范常量（与 spec-logic.md 对应，改动规范时须同步此处）
# ============================================================================

# 页面宽度。通栏六百六十一像素，单栏三百二十一像素，见 spec-logic.md 第五节
PAGE_WIDTH_OK = {661, 321}

# 字号。正文九像素，分组标签十一像素，八像素留给极小注释
FONT_SIZE_OK = {8, 9, 10, 11, 12}
FONT_SIZE_BODY = 9
FONT_SIZE_LABEL = 11

# 彩色语义色表，见 spec-logic.md 第四节。改动调色板时须同步此处，
# 否则校验器会把新色当成自创色值报出
PALETTE_COLOR = {
    "#2F5C8A", "#D8E1E9",   # 主流程
    "#A8622A", "#F1E6DC",   # 关键环节
    "#7D9A63", "#ECF0E8",   # 产出结果
    "#6c6c6c", "#FFFFFF",   # 中性
}

# 灰度语义色表，同上。填充亮度与彩色版同序，切换后视觉重量不变
PALETTE_GRAY = {
    "#333333", "#DDDDDD",
    "#E7E7E7",
    "#F1F1F1",
    "#666666", "#FFFFFF",
}

# 结构色：坐标轴、网格线、分割线。不参与语义编码，故不属语义色表，
# 但也应在白名单内，以免被当成自创色值
PALETTE_STRUCT = {"#C9C9C9", "#6C6C6C"}

# 语义填充色与其所属类别。用于灰度可分性检查
SEMANTIC_FILL_COLOR = ["#D8E1E9", "#F1E6DC", "#ECF0E8"]
SEMANTIC_FILL_GRAY = ["#DDDDDD", "#E7E7E7", "#F1F1F1"]

# 无关语义的中性色，不参与灰度可分性检查
NEUTRAL_FILL = {"#F5F5F5", "#FFFFFF", "none"}

# 灰度下两个类别填充的最小亮度差。低于此值时黑白印刷后读者分不出类别。
# 调色板的填充亮度已按此阈值反算，间隔均超过零点零五
MIN_GRAY_DELTA = 0.050

# 流程类允许的形状。结构类与关系类只用矩形，故不出现以下形状
FLOW_SHAPES = {"rhombus", "parallelogram", "cylinder", "document", "swimlane"}

# 形状约定的代表构件，用于检查单图内是否混用多套约定
SHAPE_CONVENTION = {
    "流程图符号": {"rhombus", "parallelogram", "cylinder3", "document"},
    "泳道": {"swimlane"},
    "分层容器": {"verticalAlign=top"},
}

MAX_NODES = 20             # 单图节点上限，见 spec-logic.md 第一节
TEXT_WARN_LEN = 42         # 节点文字长度的告警阈值
OVERLAP_MIN = 5.0          # 重叠判定的最小像素，小于此值视为刻意相邻


# ============================================================================
# 基础工具
# ============================================================================

def geometry(cell: ET.Element):
    """取节点的绝对几何。相对几何（标注点等）返回 None。"""
    node = cell.find("mxGeometry")
    if node is None or node.get("relative") == "1":
        return None
    try:
        return tuple(float(node.get(k, "0")) for k in ("x", "y", "width", "height"))
    except ValueError:
        return None


def plain_text(value: str) -> str:
    """把 value 里的 HTML 标签去掉，得到纯文字。"""
    text = html.unescape(value or "")
    for marker in ("<br>", "<br/>", "<br />"):
        text = text.replace(marker, " ")
    while "<" in text and ">" in text:
        start = text.find("<")
        end = text.find(">", start)
        if end < 0:
            break
        text = text[:start] + text[end + 1:]
    return " ".join(text.split())


def style_of(cell: ET.Element) -> str:
    return cell.get("style") or ""


def style_get(style: str, key: str, default=None):
    """从 style 串里取某个属性的值。同名键取**最后一个**，与 drawio 的后者生效一致。"""
    ms = re.findall(r"(?:^|;)\s*%s=([^;]*)" % re.escape(key), style)
    return ms[-1] if ms else default


def rel_luminance(hex_color: str) -> float:
    """算 sRGB 颜色的相对亮度，用于灰度可分性判断。

    须先对各通道做伽马校正再按感知权重加权。直接用通道值加权会在
    高饱和色上误判。
    """
    c = hex_color.lstrip("#")
    if len(c) != 6:
        return 1.0
    vals = [int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
           for v in vals]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def overlaps(a, b) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ow = min(ax + aw, bx + bw) - max(ax, bx)
    oh = min(ay + ah, by + bh) - max(ay, by)
    return ow > OVERLAP_MIN and oh > OVERLAP_MIN


def is_exempt(cell: ET.Element, style: str) -> bool:
    """是否豁免重叠检查。

    刻意重叠的图元须能声明豁免，否则校验器长期带警告，真问题会被埋掉。
    两类豁免：一是显式用 role 属性声明的容器与叠加层；二是用了透明度分层的
    同心图形，它们本来就该叠在一起。
    """
    role = (cell.get("role") or "").strip().lower()
    if role in {"container", "overlay", "decor"}:
        return True
    if "fillOpacity=" in style:
        return True
    if style.startswith("text;"):
        return True
    if "fillColor=none" in style:
        return True
    return False


# ============================================================================
# 一、结构检查
# ============================================================================

def check_structure(root: ET.Element, cells, errors, warnings):
    if root.tag != "mxfile":
        errors.append("根元素必须是 mxfile")

    ids = [c.get("id", "") for c in cells]
    dup = sorted({i for i in ids if i and ids.count(i) > 1})
    if dup:
        errors.append("重复 ID：" + "、".join(dup))

    known = set(ids)
    for cell in cells:
        cid = cell.get("id", "<无 id>")
        if cell.get("vertex") == "1" and geometry(cell) is None:
            errors.append("节点 %s 缺少有效的绝对 mxGeometry" % cid)
        if cell.get("edge") == "1":
            for attr in ("source", "target"):
                ref = cell.get(attr)
                if ref and ref not in known:
                    errors.append("连线 %s 的 %s 引用不存在：%s" % (cid, attr, ref))

    models = root.findall(".//mxGraphModel")
    if not models:
        errors.append("缺少 mxGraphModel")
        return

    for model in models:
        page_w = float(model.get("pageWidth", "661"))
        page_h = float(model.get("pageHeight", "900"))
        for cell in model.findall(".//mxCell[@vertex='1']"):
            box = geometry(cell)
            if not box or cell.get("parent") not in {"1", None}:
                continue
            x, y, w, h = box
            if x < 0 or y < 0 or x + w > page_w or y + h > page_h:
                warnings.append("顶层节点 %s 超出页面边界" % cell.get("id"))

        by_parent = {}
        for cell in model.findall(".//mxCell[@vertex='1']"):
            box = geometry(cell)
            if box is None or is_exempt(cell, style_of(cell)):
                continue
            by_parent.setdefault(cell.get("parent", "1"), []).append(
                (cell, box))

        for sibs in by_parent.values():
            for i, (left, lb) in enumerate(sibs):
                for right, rb in sibs[i + 1:]:
                    if overlaps(lb, rb):
                        warnings.append("同层节点可能重叠：%s / %s"
                                        % (left.get("id"), right.get("id")))


# ============================================================================
# 二、版式检查
# ============================================================================

def check_layout(root: ET.Element, cells, errors, warnings):
    for model in root.findall(".//mxGraphModel"):
        pw = float(model.get("pageWidth", "661"))
        if int(round(pw)) not in PAGE_WIDTH_OK:
            warnings.append(
                "页面宽度 %.0f 不在规范值内（通栏 661、单栏 321）。"
                "页面宽度须等于最终插入宽度，否则导出后缩放会改变实际字号" % pw)

    # 字号
    sizes = set()
    for cell in cells:
        fs = style_get(style_of(cell), "fontSize")
        if fs is None:
            continue
        try:
            v = float(fs)
        except ValueError:
            continue
        sizes.add(v)
        if v not in FONT_SIZE_OK:
            warnings.append("字号 %.0f 不在规范值 %s 内（节点 %s）"
                            % (v, sorted(FONT_SIZE_OK), cell.get("id")))
    if sizes and FONT_SIZE_BODY not in sizes:
        warnings.append("全文未使用正文规范字号 %d 像素" % FONT_SIZE_BODY)

    # 文本长度与节点数
    vertices = [c for c in cells
                if c.get("vertex") == "1"
                and not style_of(c).startswith("text;")]
    for cell in vertices:
        label = plain_text(cell.get("value", ""))
        if len(label) > TEXT_WARN_LEN:
            warnings.append("节点 %s 文字偏长（%d 字），建议换行或加宽"
                            % (cell.get("id"), len(label)))
    real_nodes = [c for c in vertices
                  if not is_exempt(c, style_of(c))]
    if len(real_nodes) > MAX_NODES:
        warnings.append("节点数 %d 超过上限 %d，建议拆图或改用分组容器"
                        % (len(real_nodes), MAX_NODES))


# ============================================================================
# 三、配色检查
# ============================================================================

def check_palette(cells, errors, warnings):
    """填充与描边须取自语义色表，且灰度下各类别可分。"""
    fills, strokes = set(), set()
    for cell in cells:
        if cell.get("vertex") != "1":
            continue
        st = style_of(cell)
        f = style_get(st, "fillColor")
        s = style_get(st, "strokeColor")
        # none 是结构色（无填充、无描边），不参与语义色表判定
        if f and f.lower() != "none":
            fills.add(f.upper() if f.startswith("#") else f)
        if s and s.lower() != "none":
            strokes.add(s.upper() if s.startswith("#") else s)

    allowed = {c.upper() for c in PALETTE_COLOR} | {c.upper()
                                                    for c in PALETTE_GRAY}
    allowed |= {c.upper() for c in PALETTE_STRUCT}
    # 白底与透明是结构色，不算越界
    allowed |= {"#FFFFFF", "NONE"}

    for f in sorted(fills):
        if f not in allowed:
            warnings.append("填充色 %s 不在语义色表内，可能为自创色值" % f)
    for s in sorted(strokes):
        if s not in allowed:
            warnings.append("描边色 %s 不在语义色表内，可能为自创色值" % s)

    # 灰度可分性：用在节点上的语义填充色，两两亮度须拉开
    used_sem = [f for f in fills
                if f in {c.upper() for c in SEMANTIC_FILL_COLOR}]
    if len(used_sem) >= 2:
        lums = sorted((rel_luminance(f), f) for f in used_sem)
        for i in range(len(lums) - 1):
            if lums[i + 1][0] - lums[i][0] < MIN_GRAY_DELTA:
                warnings.append(
                    "彩色版的 %s 与 %s 在灰度下亮度差仅 %.3f（低于 %.3f），"
                    "黑白印刷后类别不可辨；若可能黑白印刷，"
                    "须改用灰度色表的对应值并实测"
                    % (lums[i][1], lums[i + 1][1],
                       lums[i + 1][0] - lums[i][0], MIN_GRAY_DELTA))


# ============================================================================
# 四、语义检查
# ============================================================================

def check_semantics(cells, errors, warnings):
    """承载语义的箭头必须写文字。

    仅凭结构判断不出哪条箭头承载语义，故由生成器用 role=semantic 显式声明。
    这条规则对应 spec-logic.md 的构图手法二：凡箭头承载语义者一律标注。

    至于「整张图一条标注也没有」，不在此处判为异常：纯流程图的箭头只表达
    先后顺序，而顺序本身已由位置与箭头方向说明，不必再加文字。该不该有标注
    取决于母版的意图，而意图只有生成器知道，故由它的自检负责。
    """
    total_edges = 0
    labeled = 0
    for cell in cells:
        if cell.get("edge") != "1":
            continue
        total_edges += 1
        label = plain_text(cell.get("value", ""))
        if label:
            labeled += 1
            continue
        if (cell.get("role") or "").strip().lower() == "semantic":
            errors.append("连线 %s 声明为承载语义但未写文字" % cell.get("id"))
    return total_edges, labeled


# ============================================================================
# 检查入口
# ============================================================================

def validate(path: Path):
    """校验单个文件，返回 (错误表, 警告表, 统计表)。"""
    errors, warnings, stats = [], [], {}
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        return ["无法读取 XML：%s" % exc], warnings, stats

    cells = root.findall(".//mxCell")

    check_structure(root, cells, errors, warnings)
    check_layout(root, cells, errors, warnings)
    check_palette(cells, errors, warnings)
    n_edge, n_lab = check_semantics(cells, errors, warnings)

    styles = [style_of(c) for c in cells]
    stats = {
        "顶点": sum(1 for c in cells
                    if c.get("vertex") == "1"
                    and not style_of(c).startswith("text;")),
        "连线": n_edge,
        "带标注": n_lab,
        "容器": sum(1 for s in styles if "verticalAlign=top" in s),
        "套用形状": sum(1 for s in styles
                        if any(k in s for k in FLOW_SHAPES)),
        "字号": sorted({float(style_get(s, "fontSize"))
                        for s in styles
                        if style_get(s, "fontSize")}),
    }
    if n_edge and n_lab == 0:
        stats["提示"] = "无标注连线"

    # 形状约定的混用检查：单图内出现两套以上约定时提示
    used = set()
    blob = ";".join(styles)
    for name, keys in SHAPE_CONVENTION.items():
        if any(k in blob for k in keys):
            used.add(name)
    if len(used) > 2:
        warnings.append("单图内出现 %d 套形状约定（%s），"
                        "应按 spec-logic.md 第三节只选一套"
                        % (len(used), "、".join(sorted(used))))

    return errors, warnings, stats


def collect_files(args):
    """收集待校验的文件。

    未给出文件与目录时，默认查 L 类母版的两个目录（彩色与灰度）。这比报错
    退出更合用：最常见的调用就是「刚改完母版，全查一遍」。
    """
    files = []
    for d in args.dir or []:
        p = Path(d)
        if p.is_dir():
            files.extend(sorted(p.rglob("*.drawio")))
        elif p.exists():
            files.append(p)
    files.extend(Path(f) for f in args.files)

    if not files:
        root = (Path(__file__).resolve().parent.parent / "skills"
                / "research-figures" / "references" / "templates")
        for name in ("logic", "logic_gray"):
            p = root / name
            if p.is_dir():
                files.extend(sorted(p.glob("*.drawio")))
    return files


def main() -> int:
    ap = argparse.ArgumentParser(
        description="校验 L 类 .drawio 源文件的结构与视觉规范",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="待校验的 .drawio 文件")
    ap.add_argument("--dir", action="append",
                    help="待校验的目录，可重复给出")
    ap.add_argument("--quiet", action="store_true", help="只报异常，不报 OK")
    ap.add_argument("--stats", action="store_true", help="额外打印统计摘要")
    args = ap.parse_args()

    files = collect_files(args)
    if not files:
        raise SystemExit("未找到待校验的 .drawio 文件")

    failed = False
    n_err = n_warn = 0
    for path in files:
        errors, warnings, stats = validate(path)
        n_err += len(errors)
        n_warn += len(warnings)

        if errors:
            print("[FAIL] %s" % path.name)
        elif warnings:
            print("[WARN] %s" % path.name)
        elif not args.quiet:
            print("[OK]   %s" % path.name)

        for w in warnings:
            print("       WARN: %s" % w)
        for e in errors:
            print("       ERROR: %s" % e)

        if args.stats:
            print("       统计：%s"
                  % "  ".join("%s %s" % (k, v) for k, v in stats.items()))

        failed = failed or bool(errors)

    print("\n合计：%d 个文件，%d 个错误，%d 个警告"
          % (len(files), n_err, n_warn))
    if not failed and n_warn == 0:
        print("[OK] 全部通过")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
