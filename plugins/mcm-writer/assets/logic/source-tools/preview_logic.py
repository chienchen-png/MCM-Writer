#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
preview_logic.py —— L 类 .drawio 母版的版式预览

用途是**不打开编辑器就能核对版式**。校验器只能查结构是否合法，查不出「节点挤在
一起」「文字压住连线」「留白不均」这类观感问题；而这些恰恰要一眼看过去才知道。

做法是把 .drawio 的节点与连线按坐标画出，形状按 style 还原（矩形、菱形、平行
四边形、胶囊、容器），边按折点走线。连线的走线是近似：drawio 的直角折线由它
自己求解，此处按折点或两端连线画，够判断版式，不作精确复刻。

用法：

    python preview_logic.py --montage 输出.png           渲染全部母版为一整张
    python preview_logic.py --one 文件.drawio 输出.png  渲染单个母版
    python preview_logic.py --montage 输出.png --cols 6  指定每行个数
"""

from __future__ import annotations

import argparse
import html
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Arial"]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False

DEFAULT_DIR = (Path(__file__).resolve().parent.parent / "skills"
               / "research-figures" / "references" / "templates" / "logic")


def style_get(style: str, key: str, default=None):
    """取样式键的值。同名键取**最后一个**，与 drawio 的后者生效一致。

    取第一个会在样式串含重复键时读到旧值，预览与 drawio 的实际渲染不一致。
    """
    ms = re.findall(r"(?:^|;)\s*%s=([^;]*)" % re.escape(key), style)
    return ms[-1] if ms else default


def plain(value: str) -> str:
    t = html.unescape(value or "")
    t = re.sub(r"<br\s*/?>", "\n", t)
    t = re.sub(r"<[^>]+>", "", t)
    return t.strip()


def parse(path: Path):
    """解析出节点与连线。"""
    model = ET.parse(path).getroot().find(".//mxGraphModel")
    page = (float(model.get("pageWidth", "661")),
            float(model.get("pageHeight", "900")))
    cells = list(model.iter("mxCell"))
    by_id = {c.get("id"): c for c in cells}

    def abs_pos(cell):
        """连父坐标一起累加，得到绝对坐标。"""
        g = cell.find("mxGeometry")
        if g is None or g.get("relative") == "1":
            return None
        x, y = float(g.get("x", "0")), float(g.get("y", "0"))
        w, h = float(g.get("width", "0")), float(g.get("height", "0"))
        p = cell.get("parent")
        while p and p not in ("0", "1", None):
            pg = by_id.get(p)
            if pg is None:
                break
            gg = pg.find("mxGeometry")
            if gg is not None:
                x += float(gg.get("x", "0"))
                y += float(gg.get("y", "0"))
            p = pg.get("parent")
        return x, y, w, h

    nodes, edges = [], []
    for c in cells:
        st = c.get("style") or ""
        if c.get("vertex") == "1":
            box = abs_pos(c)
            if box is None:
                continue
            nodes.append({"id": c.get("id"), "text": plain(c.get("value", "")),
                          "style": st, "box": box})
        elif c.get("edge") == "1":
            pts = []
            arr = c.find(".//Array")
            if arr is not None:
                for p in arr.findall("mxPoint"):
                    pts.append((float(p.get("x", "0")), float(p.get("y", "0"))))
            tp = c.find(".//mxPoint[@as='targetPoint']")
            edges.append({
                "id": c.get("id"), "text": plain(c.get("value", "")),
                "style": st,
                "src": c.get("source"), "dst": c.get("target"),
                "points": pts,
                "target_point": ((float(tp.get("x", "0")),
                                  float(tp.get("y", "0"))) if tp is not None
                                 else None),
            })
    return page, nodes, edges, by_id


def node_center(by_id, nid, boxes):
    b = boxes.get(nid)
    if b is None:
        return None
    return (b[0] + b[2] / 2.0, b[1] + b[3] / 2.0)


def edge_point(box, ex, ey):
    """按相对出口位置算边界上的点。"""
    x, y, w, h = box
    return (x + w * ex, y + h * ey)


def clip_to_box(p_out, p_in, box):
    """求线段与矩形边界的交点。

    连线未写 exit 与 entry 时，drawio 把连接点算在节点边界上，线段不会
   进入节点内部。预览若照旧从中心连到中心，线段会穿进节点里，看上去像
    版式出错。故此处按边界裁切，使预览与 drawio 的渲染一致。

    p_out 为线段在外侧的一端，p_in 为落在框内的那端（通常是中心）。
    """
    x, y, w, h = box
    x0, y0 = p_out
    x1, y1 = p_in
    dx, dy = x1 - x0, y1 - y0
    if dx == 0 and dy == 0:
        return p_out

    # 取线段与框四条边的参数交点，保留落在框内且离外侧端最近的那个
    cands = []
    for edge_x, tag in ((x, "l"), (x + w, "r")):
        if dx != 0:
            t = (edge_x - x0) / dx
            py = y0 + t * dy
            if 0.0 <= t <= 1.0 and y <= py <= y + h:
                cands.append((t, (edge_x, py)))
    for edge_y in (y, y + h):
        if dy != 0:
            t = (edge_y - y0) / dy
            px = x0 + t * dx
            if 0.0 <= t <= 1.0 and x <= px <= x + w:
                cands.append((t, (px, edge_y)))
    if not cands:
        return p_out
    cands.sort()
    return cands[0][1]


def draw(ax, page, nodes, edges, by_id, scale=0.38):
    """scale 为像素转磅的比例，由面板宽度与页面宽度算出。

    必须按实际比例换算字号，不能取一个固定值。取固定值时预览里的文字
    会比母版里的实际文字大得多，看上去到处溢出，而那些溢出并不存在。
    """
    boxes = {n["id"]: n["box"] for n in nodes}
    ax.set_xlim(0, page[0])
    ax.set_ylim(page[1], 0)
    ax.set_aspect("equal")
    ax.axis("off")

    # ---- 连线先画，压在节点之下 ----
    for e in edges:
        sbox = boxes.get(e["src"])
        dbox = boxes.get(e["dst"])
        pts = []
        if sbox:
            pts.append(node_center(by_id, e["src"], boxes))
        pts.extend(e["points"])
        if dbox:
            pts.append(node_center(by_id, e["dst"], boxes))
        elif e["target_point"]:
            pts.append(e["target_point"])
        if len(pts) < 2:
            continue

        # 未显式给出出口与入口时，把首末两点裁到节点边界上，
        # 与 drawio 的算点方式一致，避免线段画进节点内部
        has_exit = "exitX=" in e["style"]
        has_entry = "entryX=" in e["style"]
        if sbox and not has_exit and len(pts) >= 2:
            pts[0] = clip_to_box(pts[1], pts[0], sbox)
        if dbox and not has_entry and len(pts) >= 2:
            pts[-1] = clip_to_box(pts[-2], pts[-1], dbox)

        color = style_get(e["style"], "strokeColor", "#6c6c6c")
        lw = float(style_get(e["style"], "strokeWidth", "1.2"))
        dashed = "dashed=1" in e["style"]
        # 折线末段留出箭头
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        ax.plot(xs, ys, color=color, lw=lw,
                linestyle=(0, (5, 3)) if dashed else "-",
                solid_capstyle="round", zorder=1)
        # 箭头
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        dx, dy = x1 - x0, y1 - y0
        n = (dx * dx + dy * dy) ** 0.5 or 1.0
        ux, uy = dx / n, dy / n
        tip = (x1 - ux * 3, y1 - uy * 3)
        ax.plot([tip[0]], [tip[1]], marker=(3, 0, 0), markersize=3.6,
                color=color, zorder=2)

        if e["text"]:
            mx, my = (pts[0][0] + pts[-1][0]) / 2.0, (pts[0][1] + pts[-1][1]) / 2.0
            if e["points"]:
                mx, my = e["points"][0]
            ax.text(mx, my, e["text"], fontsize=6.4 * scale * 2.3,
                    color="#333333", ha="center", va="center", zorder=3,
                    bbox=dict(boxstyle="square,pad=0.12", fc="white",
                              ec="none"))

    # ---- 节点 ----
    for nd in nodes:
        x, y, w, h = nd["box"]
        st = nd["style"]
        fill = style_get(st, "fillColor", "none")
        stroke = style_get(st, "strokeColor", "none")
        lw = float(style_get(st, "strokeWidth", "1.0"))
        op = style_get(st, "fillOpacity")
        alpha = (float(op) / 100.0) if op else 1.0
        dashed = "dashed=1" in st
        is_text = st.startswith("text")
        fs = float(style_get(st, "fontSize", "9"))
        fcolor = style_get(st, "fontColor", "#1F1F1F")

        if not is_text and fill.lower() != "none":
            if "rhombus" in st:
                patch = Polygon([(x + w / 2, y), (x + w, y + h / 2),
                                 (x + w / 2, y + h), (x, y + h / 2)],
                                closed=True)
            elif "parallelogram" in st:
                off = h * 0.28
                patch = Polygon([(x + off, y), (x + w, y),
                                 (x + w - off, y + h), (x, y + h)],
                                closed=True)
            elif "shape=ellipse" in st:
                from matplotlib.patches import Ellipse
                patch = Ellipse((x + w / 2, y + h / 2), w, h)
            else:
                r = 0.0
                if "arcSize=50" in st:
                    r = min(h / 2.0, w / 2.0)
                patch = Rectangle((x, y), w, h,
                                  fill=True)
            patch.set_facecolor(fill)
            patch.set_edgecolor(stroke if stroke.lower() != "none" else "none")
            patch.set_linewidth(lw)
            patch.set_alpha(alpha if "rhombus" not in st else 1.0)
            patch.set_linestyle((0, (4, 2)) if dashed else "-")
            patch.set_zorder(2)
            ax.add_patch(patch)
            if "fillOpacity=" in st:
                # 分层形状半透明，重画一次描边以免被上层盖住
                outline = Rectangle((x, y), w, h, fill=False,
                                    edgecolor=stroke, linewidth=lw)
                outline.set_zorder(4)
                ax.add_patch(outline)
        elif not is_text and stroke.lower() != "none":
            ax.add_patch(Rectangle((x, y), w, h, fill=False, edgecolor=stroke,
                                   linewidth=lw,
                                   linestyle=(0, (4, 2)) if dashed else "-",
                                   zorder=2))

        if nd["text"] and not is_text:
            is_container = "verticalAlign=top" in st
            if is_container:
                # 容器标题在 drawio 里画在左上角，不在中心。画到中心会与
                # 子节点重叠，看上去像版式出错，而那只是预览画错了位置
                ax.text(x + 8, y + 10, nd["text"], fontsize=fs * scale,
                        color="#1F1F1F", ha="left", va="center", zorder=5)
            else:
                ax.text(x + w / 2.0, y + h / 2.0, nd["text"],
                        fontsize=fs * scale, color="#1F1F1F",
                        ha="center", va="center", zorder=5,
                        linespacing=1.25)
        elif is_text and nd["text"]:
            ha = "left" if style_get(st, "align") == "left" else "center"
            tx = x if ha == "left" else x + w / 2.0
            # 旋转的轴名（rotation=270）在 drawio 里绕单元格中心转，宽高
            # 各自不变。预览若不转，竖轴名会被画成横排，看不出与格网是否
            # 相撞——而那正是需要预览来判断的事
            rot = style_get(st, "rotation")
            ax.text(tx, y + h / 2.0, nd["text"], fontsize=fs * scale,
                    color=fcolor, ha=ha, va="center", zorder=5,
                    rotation=float(rot) if rot else 0.0,
                    rotation_mode="anchor" if rot else None)


def render(path: Path, ax, panel_in=3.5, title=True):
    page, nodes, edges, by_id = parse(path)
    scale = 72.0 * panel_in / page[0]
    draw(ax, page, nodes, edges, by_id, scale=scale)
    if title:
        ax.set_title(path.stem, fontsize=7.0, pad=3.0, color="#1F1F1F")


def montage(files, out: Path, cols=4, panel_w=3.5):
    rows = (len(files) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols,
                             figsize=(panel_w * cols, panel_w * 0.86 * rows),
                             facecolor="white")
    axes = axes.ravel() if hasattr(axes, "ravel") else [axes]
    for ax in axes:
        ax.axis("off")
    for ax, f in zip(axes, files):
        render(f, ax, panel_in=panel_w * 0.92)
    fig.tight_layout(pad=0.4)
    fig.savefig(out, dpi=170, facecolor="white")
    plt.close(fig)
    print("  [OK] %s  %d 个母版，%d 行 %d 列" % (out.name, len(files), rows,
                                              cols))


def main() -> int:
    ap = argparse.ArgumentParser(description="L 类 .drawio 母版的版式预览")
    ap.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    ap.add_argument("--montage", type=Path, help="渲染全部母版为一整张图")
    ap.add_argument("--one", action="append", default=None,
                    help="渲染单个文件，可重复给出")
    ap.add_argument("--out", type=Path, default=Path("preview_logic.png"))
    ap.add_argument("--cols", type=int, default=4)
    args = ap.parse_args()

    if args.one:
        files = [Path(p) for p in args.one]
        fig, axes = plt.subplots(1, len(files),
                                 figsize=(3.8 * len(files), 4.6),
                                 facecolor="white")
        axes = axes.ravel() if hasattr(axes, "ravel") else [axes]
        for ax, f in zip(axes, files):
            render(f, ax, panel_in=3.5)
        fig.tight_layout(pad=0.5)
        fig.savefig(args.out, dpi=160, facecolor="white")
        plt.close(fig)
        print("  [OK] %s" % args.out)
        return 0

    if args.montage:
        files = sorted(args.dir.glob("*.drawio"))
        if not files:
            raise SystemExit("目录内无 .drawio：%s" % args.dir)
        montage(files, args.montage, args.cols)
        return 0

    raise SystemExit("需给出 --montage 或 --one")


if __name__ == "__main__":
    sys.exit(main())
