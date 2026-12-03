#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_logic_templates.py —— L 类逻辑型母版生成器

全部 L 类母版由本脚本产出，不手工编辑。手写 XML 无法保证配色、页面尺寸、
字号与几何对齐在十几个母版之间完全一致，而这些正是「一套图」观感的来源。
改动母版须改本脚本再重新生成；手工改过的母版下次生成会被覆盖。

绘制规则见 `skills/research-figures/references/spec-logic.md`，母版登记见
`spec-logic-masters.md`。本脚本只负责把规则落成确切的坐标。

核心机制：

  一、坐标由布局器算，不手写。行与列的位置、间距、居中由函数算出，
     避免逐节点调坐标时出现一两个像素的错位。
  二、宽度按文字长度换算。中文宽约等于字号，西文约为其一半，据此得节点宽度，
     使框既不空也不挤。
  三、配色只从语义色表取。生成器不提供任意色值入口，越界的色值在校验器里报错。

用法：

    python build_logic_templates.py                  # 生成全部母版
    python build_logic_templates.py --list           # 列出将要生成的文件
    python build_logic_templates.py --only L2.3      # 只生成指定编号
    python build_logic_templates.py --palette gray   # 生成灰度版
    python build_logic_templates.py --outdir 目标目录
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass

# ============================================================================
# 规范常量（与 spec-logic.md 对应，改动规范时须同步此处）
# ============================================================================

PAGE_W = 661              # 通栏宽度，见 spec-logic.md 第五节
PAGE_W_NARROW = 321       # 单栏宽度
FS_BODY = 9               # 正文
FS_LABEL = 11             # 分组标签；矩阵类的格内文字也取此号
FS_TINY = 8               # 极小注释
FS_AXIS = 10              # 矩阵类的轴名。轴名是说明文字，比格内文字
                          # 略小一号才能让格内容先被看到

MARGIN = 30               # 内容距页面边距
NODE_H = 34               # 单行节点高
NODE_H_TALL = 46          # 需强调或文字稍多的节点
NODE_H_DOUBLE = 44        # 两行节点
V_GAP = 62                # 纵向节点间距
H_GAP = 40                # 横向节点间距
PAD_X = 9                 # 节点内左右留白

# 语义色表，见 spec-logic.md 第四节。
#
# 只设三类加中性，不是四类。这不是遗漏，而是权衡的结果：填充色的亮度与色相
# 存在本质冲突，要在灰度下把四类两两分开，最浅一档必须接近白色，色相就丢了，
# 彩色版反而难读。故取三类，把亮度拉开到恰好可分（间隔均超过零点零五），
# 色相也仍可辨。超过三类的情形应改用形状或分组区分，不靠颜色堆。
#
# 各值的亮度经过反算，不得随手改动：改动后校验器会报灰度不可分。
PALETTE = {
    "color": {
        #                  描边      填充      亮度差
        "c1": ("#2F5C8A", "#D8E1E9"),   # 主流程   0.743
        "c2": ("#A8622A", "#F1E6DC"),   # 关键环节 0.805  差 0.061
        "c3": ("#7D9A63", "#ECF0E8"),   # 产出结果 0.860  差 0.056
        "neutral": ("#6c6c6c", "#FFFFFF"),
    },
    "gray": {
        "c1": ("#333333", "#DDDDDD"),   # 0.723
        "c2": ("#333333", "#E7E7E7"),   # 0.799  差 0.076
        "c3": ("#333333", "#F1F1F1"),   # 0.880  差 0.081
        "neutral": ("#666666", "#FFFFFF"),
    },
}

EDGE_COLOR = "#6c6c6c"
EDGE_COLOR_DARK = "#4A4A4A"
EDGE_COLOR_WARM = "#A8622A"

# 节点形状。key 为构造时用的 kind 名
SHAPE = {
    "start": "rounded=1;arcSize=50",
    "end": "rounded=1;arcSize=50",
    "process": "rounded=0",
    "key": "rounded=0",
    "plain": "rounded=0",
    "out": "shape=parallelogram;perimeter=parallelogramPerimeter",
    "judge": "rhombus;perimeter=rhombusPerimeter",
    "store": "shape=cylinder3",
    "doc": "shape=document",
    "sub": "rounded=0;double=1",
}

# 各 kind 的配色槽位
KIND_COLOR = {
    "start": "neutral",
    "end": "neutral",
    "process": "c1",
    "key": "c2",
    "plain": "neutral",
    "out": "c3",
    "judge": "c2",
    "store": "c3",
    "doc": "neutral",
    "sub": "c1",
}

# 连线类型
EDGE_KIND = {
    "main": ("orthogonal", EDGE_COLOR, 1.3, ""),
    "bold": ("orthogonal", EDGE_COLOR_DARK, 2.0, ""),
    "thin": ("orthogonal", EDGE_COLOR, 1.0, ""),
    "dashed": ("orthogonal", EDGE_COLOR_WARM, 1.3, "dashed=1"),
    "back": ("orthogonal", EDGE_COLOR, 1.1, "dashed=1"),
    "straight": ("none", EDGE_COLOR_DARK, 1.4, ""),
    "straightDashed": ("none", EDGE_COLOR_WARM, 1.3, "dashed=1"),
    "cross": ("orthogonal", EDGE_COLOR_DARK, 1.2, ""),
}


# ============================================================================
# 布局器
# ============================================================================

def text_w(s, fs=FS_BODY, pad=None):
    """按文字长度算节点宽度。

    中文与全角字符的宽度约等于字号，西文与数字约为字号的一半略多。
    用字数代替宽度估算会在中西文混排时偏差很大：同样六个字，
    「绿色债券发行」与「Green bond」的宽度差近一倍。
    """
    pad = PAD_X * 2 if pad is None else pad
    longest = 0.0
    for line in str(s).split("<br>"):
        w = sum(fs if ord(ch) > 0x2E80 else fs * 0.56 for ch in line)
        longest = max(longest, w)
    return int(math.ceil(longest)) + pad


def col_x(count, w, left=None, gap=H_GAP, center_on=None):
    """算一行等宽元素的横坐标表。

    count 个宽为 w 的元素等距排开。给了 center_on 则以该点为轴心，
    否则自 left 起排。用于横向并列的节点与容器。
    """
    total = count * w + (count - 1) * gap
    if center_on is not None:
        x0 = center_on - total / 2.0
    else:
        x0 = MARGIN if left is None else left
    return [x0 + i * (w + gap) for i in range(count)]


def fit_width(count, gap=H_GAP, left=None, right=None):
    """算恰好铺满可用宽度的等宽元素宽度。"""
    left = MARGIN if left is None else left
    right = (PAGE_W - MARGIN) if right is None else right
    avail = right - left - (count - 1) * gap
    return int(avail / count)


def row_y(count, h, top=None, gap=V_GAP):
    """算一列等距元素的纵坐标表。"""
    top = MARGIN if top is None else top
    return [top + i * (h + gap) for i in range(count)]


def circle_pts(cx, cy, n, rx, ry, start=-90.0):
    """算绕中心的 n 个等分点的坐标，用于环形布局。"""
    out = []
    for i in range(n):
        a = math.radians(start + i * 360.0 / n)
        out.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return out


# ============================================================================
# 图形构造
# ============================================================================

class Fig:
    """一个 .drawio 文件。逐条加入节点与连线，最后统一转成 XML。"""

    def __init__(self, name, width=PAGE_W, height=900, palette="color"):
        self.name = name
        self.w = width
        self.h = height
        self.pal = PALETTE[palette]
        self.palette_name = palette
        self.cells = []

    # ---- 样式构造 ----

    def _style(self, kind, fs, extra="", color_slot=None, bold=False,
               opacity=None):
        """拼一个样式串。同名键按名归并，一个键只出现一次。

        drawio 对同名样式键是**后者生效**，所以追加重复键能得到正确的图，
        但会把前一个值留在文件里。复查样式的人会读到前一个值，预览器与
        校验器也一样——曾经因此把「外框无填充」读成「白色填充」，白底盖
        掉了象限的底色，而文件本身没有错。故在此归并，不让重复键落盘。
        """
        shape = SHAPE.get(kind, "rounded=0")
        slot = color_slot or KIND_COLOR.get(kind, "neutral")
        stroke, fill = self.pal[slot]

        kv = {}

        def put(part):
            part = part.strip()
            if not part:
                return
            if "=" in part:
                k, v = part.split("=", 1)
                kv[k.strip()] = v.strip()
            else:
                kv[part] = ""

        parts = ["whiteSpace=wrap", "html=1"] + shape.split(";")
        parts += ["fillColor=%s" % fill, "strokeColor=%s" % stroke,
                  "fontSize=%d" % fs, "strokeWidth=1.1"]
        if bold:
            parts.append("fontStyle=1")
        if opacity is not None:
            parts.append("fillOpacity=%d" % opacity)
        parts += extra.split(";")
        for p in parts:
            put(p)

        return ";".join(k if v == "" else "%s=%s" % (k, v)
                        for k, v in kv.items()) + ";"

    # ---- 元素 ----

    def node(self, nid, text, kind="process", x=0, y=0, w=None, h=None,
             parent="1", fs=None, extra="", color_slot=None, bold=False,
             role=None, opacity=None):
        fs = FS_BODY if fs is None else fs
        w = text_w(text, fs) if w is None else w
        h = NODE_H if h is None else h
        self.cells.append({
            "id": nid, "value": text,
            "style": self._style(kind, fs, extra, color_slot, bold, opacity),
            "vertex": 1, "parent": parent, "role": role,
            "geo": (x, y, w, h),
        })
        return (x, y, w, h)

    def container(self, nid, text, x=0, y=0, w=200, h=120, parent="1",
                  fs=None, role="container", dash=True):
        fs = FS_LABEL if fs is None else fs
        extra = "dashed=1;fillColor=none;verticalAlign=top;fontStyle=1;align=left;spacingLeft=8;spacingTop=4"
        if not dash:
            extra = "fillColor=none;verticalAlign=top;fontStyle=1;align=left;spacingLeft=8;spacingTop=4"
        self.cells.append({
            "id": nid, "value": text,
            "style": self._style("plain", fs, extra, "neutral"),
            "vertex": 1, "parent": parent, "role": role,
            "geo": (x, y, w, h),
        })
        return (x, y, w, h)

    def text(self, nid, text, x=0, y=0, w=None, h=None, parent="1",
             fs=None, align="center", valign="middle", bold=False,
             color="#1F1F1F", rotation=None, role="decor"):
        fs = FS_BODY if fs is None else fs
        w = text_w(text, fs) if w is None else w
        h = NODE_H if h is None else h
        parts = ["text", "html=1", "align=%s" % align,
                 "verticalAlign=%s" % valign, "fontSize=%d" % fs,
                 "strokeColor=none", "fillColor=none"]
        if bold:
            parts.append("fontStyle=1")
        if rotation:
            parts.append("rotation=%d" % rotation)
        self.cells.append({
            "id": nid, "value": text,
            "style": ";".join(parts) + ";",
            "vertex": 1, "parent": parent, "role": role,
            "geo": (x, y, w, h),
        })
        return (x, y, w, h)

    def edge(self, eid, src=None, dst=None, label=None, kind="main",
             role=None, exit=None, entry=None, points=None, target_point=None,
             fs=None):
        fs = FS_TINY if fs is None else fs
        style_name, color, width, dash = EDGE_KIND[kind]
        parts = ["endArrow=classic", "html=1",
                 "strokeColor=%s" % color, "strokeWidth=%.1f" % width]
        if style_name != "none":
            parts.insert(1, "edgeStyle=orthogonalEdgeStyle")
        if dash:
            parts.append(dash)
        if label:
            parts.append("fontSize=%d" % fs)
            parts.append("labelBackgroundColor=#FFFFFF")
        if exit:
            parts.append("exitX=%.2f;exitY=%.2f" % exit)
        if entry:
            parts.append("entryX=%.2f;entryY=%.2f" % entry)
        self.cells.append({
            "id": eid, "value": label or "",
            "style": ";".join(parts) + ";",
            "edge": 1, "source": src, "target": dst,
            "role": role,
            "points": points, "target_point": target_point,
        })

    # ---- 导出 ----

    def xml(self) -> str:
        lines = [
            '<mxfile host="app.diagrams.net" agent="research-figures" version="24.0.0">',
            '  <diagram name="%s" id="diagram-1">' % esc(self.name),
            ('    <mxGraphModel dx="1400" dy="1000" grid="0" gridSize="10" '
             'guides="1" tooltips="1" connect="1" arrows="1" fold="1" '
             'page="1" pageScale="1" pageWidth="%d" pageHeight="%d" '
             'math="0" shadow="0">' % (self.w, self.h)),
            "      <root>",
            '        <mxCell id="0"/>',
            '        <mxCell id="1" parent="0"/>',
        ]
        for c in self.cells:
            lines.append(self._cell_xml(c))
        lines += ["      </root>", "    </mxGraphModel>", "  </diagram>",
                  "</mxfile>", ""]
        return "\n".join(lines)

    def _cell_xml(self, c) -> str:
        attrs = ['id="%s"' % c["id"]]
        if c.get("value"):
            attrs.append('value="%s"' % esc(c["value"]))
        attrs.append('style="%s"' % esc(c["style"]))
        if c.get("role"):
            attrs.append('role="%s"' % c["role"])
        if c.get("vertex"):
            attrs.append('vertex="1"')
        if c.get("edge"):
            attrs.append('edge="1"')
        if c.get("source"):
            attrs.append('source="%s"' % c["source"])
        if c.get("target"):
            attrs.append('target="%s"' % c["target"])
        attrs.append('parent="%s"' % c.get("parent", "1"))

        body = []
        if c.get("vertex"):
            x, y, w, h = c["geo"]
            body.append('          <mxGeometry x="%.0f" y="%.0f" '
                        'width="%.0f" height="%.0f" as="geometry"/>'
                        % (x, y, w, h))
        else:
            inner = []
            if c.get("points"):
                inner.append('            <Array as="points">')
                for px, py in c["points"]:
                    inner.append('              <mxPoint x="%.0f" y="%.0f"/>'
                                 % (px, py))
                inner.append("            </Array>")
            if c.get("target_point"):
                tx, ty = c["target_point"]
                inner.append('            <mxPoint x="%.0f" y="%.0f" '
                             'as="targetPoint"/>' % (tx, ty))
            if inner:
                body.append('          <mxGeometry relative="1" as="geometry">')
                body.extend(inner)
                body.append("          </mxGeometry>")
            else:
                body.append('          <mxGeometry relative="1" as="geometry"/>')

        head = "        <mxCell " + " ".join(attrs) + ">"
        return "\n".join([head] + body + ["        </mxCell>"])


def esc(s) -> str:
    """转义 XML 属性值。"""
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


# ============================================================================
# 各图型母版
# ============================================================================

def t_L1_2(palette):
    """L1.2 循环流程（嵌套双层）。外层总体迭代，内层子过程求解。"""
    fig = Fig("L1.2 循环流程", height=660, palette=palette)

    fig.node("n1", "读取初值", "start", PAGE_W / 2.0 - 70, MARGIN, 140, NODE_H)

    ow, oh = 380, 300
    ox = PAGE_W / 2.0 - ow / 2.0
    fig.container("c-outer", "外层迭代", ox, 120, ow, oh)
    fig.node("o1", "更新总体参数", "process", 24, 40, ow - 48, NODE_H,
             parent="c-outer")

    iw, ih = ow - 80, 130
    ix = (ow - iw) / 2.0
    fig.container("c-inner", "内层求解", ix, 112, iw, ih, parent="c-outer")
    fig.node("i1", "求解当期均衡", "process", 20, 40, iw - 40, NODE_H,
             parent="c-inner")
    fig.node("i2", "修正边界条件", "process", 20, 82, iw - 40, NODE_H,
             parent="c-inner")

    fig.node("n2", "总体是否收敛", "judge", PAGE_W / 2.0 - 74, 464, 148, 78)
    fig.node("n3", "输出均衡结果", "out", PAGE_W / 2.0 - 70, 586, 140, NODE_H)

    fig.edge("e1", "n1", "o1", kind="main", exit=(0.5, 1.0), entry=(0.5, 0.0))
    fig.edge("e2", "o1", "i1", kind="main", exit=(0.5, 1.0), entry=(0.5, 0.0))
    fig.edge("e3", "i1", "i2", kind="main", exit=(0.5, 1.0), entry=(0.5, 0.0))
    fig.edge("e4", "i2", "n2", kind="main", exit=(0.5, 1.0), entry=(0.5, 0.0))
    fig.edge("e5", "n2", "n3", "是", kind="main", role="semantic",
             exit=(0.5, 1.0), entry=(0.5, 0.0))
    # 外层未收敛回到外层首步，绕过内外两个容器的右侧
    rx = ox + ow + 40
    fig.edge("e6", "n2", "o1", "否", kind="dashed", role="semantic",
             exit=(1.0, 0.5), entry=(1.0, 0.5),
             points=[(rx, 503), (rx, 120 + 40 + 17)])
    # 内层未收敛回到内层首步，走在内层容器之内、外层容器之外
    ax = ix + iw + (ow - ix - iw) / 2.0
    fig.edge("e7", "i2", "i1", "否", kind="back", role="semantic",
             exit=(1.0, 0.0), entry=(1.0, 0.0),
             points=[(ax, 120 + 112 + 82)])
    return fig


def t_L1_1(palette):
    """L1.1 算法流程。左列处理步骤、右列逐步产出，产出用平行四边形。"""
    fig = Fig("L1.1 算法流程", height=470, palette=palette)
    steps = ["1 定义样本区间", "2 匹配处理组与对照组", "3 估计处理效应",
             "4 检验平行趋势"]
    outs = ["初始样本清单", "匹配后样本", "效应估计值", "检验统计量"]

    sw = max(text_w(s) for s in steps) + 16
    ow = max(text_w(o) for o in outs) + 26
    gap = 50
    total = sw + gap + ow
    sx = PAGE_W / 2.0 - total / 2.0
    ox = sx + sw + gap
    h = 40
    ys = row_y(4, h, top=44, gap=52)

    for i, (s, o, y) in enumerate(zip(steps, outs, ys)):
        fig.node("s%d" % (i + 1), s, "process", sx, y, sw, h)
        fig.node("o%d" % (i + 1), o, "out", ox, y, ow, h)
        fig.edge("eo%d" % (i + 1), "s%d" % (i + 1), "o%d" % (i + 1),
                 kind="thin", exit=(1.0, 0.5), entry=(0.0, 0.5))
    for i in range(3):
        fig.edge("es%d" % (i + 1), "s%d" % (i + 1), "s%d" % (i + 2),
                 kind="bold", exit=(0.5, 1.0), entry=(0.5, 0.0))
    return fig


def t_L2_1(palette):
    """L2.1 分层架构（自上而下若干条带）。层容器套子框。

    同一骨架担两类读法：条带表示构成上的分层（数据层、方法层、结论层），
    或表示论证上的三段推进（前提条件、作用机制、结果表现）。带内要素等宽
    并列，带间用粗箭头连。

    层的区分靠填充色与带名，不靠形状——结构类的形状只有矩形与容器，
    用平行四边形标「产出」会把流程类的语义带进来。
    """
    fig = Fig("L2.1 分层架构", height=470, palette=palette)
    layers = [("数据层", ["财务数据", "治理数据", "环境数据", "市场数据"]),
              ("方法层", ["基准回归", "机制检验", "异质性分析", "稳健性检验"]),
              ("结论层", ["核心结论", "机制解释", "政策含义", "边界条件"])]

    cw = PAGE_W - 2 * MARGIN
    ch = 108
    ys = row_y(3, ch, top=MARGIN, gap=26)

    for li, (lname, items) in enumerate(layers):
        cy = ys[li]
        fig.container("c%d" % (li + 1), lname, MARGIN, cy, cw, ch)
        iw = fit_width(4, gap=18, left=20, right=cw - 20)
        xs = col_x(4, iw, left=20, gap=18)
        for ii, (item, ix) in enumerate(zip(items, xs)):
            fig.node("n%d_%d" % (li + 1, ii + 1), item, "plain",
                     ix, 42, iw, 38, parent="c%d" % (li + 1),
                     color_slot="c%d" % (li + 1))
    for i in range(2):
        fig.edge("e%d" % (i + 1), "c%d" % (i + 1), "c%d" % (i + 2),
                 kind="bold", exit=(0.5, 1.0), entry=(0.5, 0.0))
    return fig


def t_L2_2(palette):
    """L2.2 模块架构（网格）。模块等大，连线标调用方向。"""
    fig = Fig("L2.2 模块架构", height=330, palette=palette)
    mods = ["数据模块", "模型模块", "检验模块", "输出模块", "可视化模块",
            "报告模块"]
    ncol, nrow = 3, 2
    w = fit_width(ncol, gap=48)
    h = 56
    xs = col_x(ncol, w, gap=48)
    ys = [70, 200]
    for i, m in enumerate(mods):
        r, c = divmod(i, ncol)
        fig.node("m%d" % (i + 1), m, "process", xs[c], ys[r], w, h)

    fig.edge("e1", "m1", "m2", "输入", kind="main", role="semantic",
             exit=(1.0, 0.5), entry=(0.0, 0.5))
    fig.edge("e2", "m2", "m3", "校验", kind="main", role="semantic",
             exit=(1.0, 0.5), entry=(0.0, 0.5))
    fig.edge("e3", "m1", "m4", "切片", kind="main", role="semantic",
             exit=(0.5, 1.0), entry=(0.5, 0.0))
    fig.edge("e4", "m3", "m6", "汇总", kind="main", role="semantic",
             exit=(0.5, 1.0), entry=(0.5, 0.0))
    fig.edge("e5", "m4", "m5", "渲染", kind="main", role="semantic",
             exit=(1.0, 0.5), entry=(0.0, 0.5))
    fig.edge("e6", "m5", "m6", "报告", kind="main", role="semantic",
             exit=(1.0, 0.5), entry=(0.0, 0.5))
    return fig


def t_L2_2r(palette):
    """L2.2 模块架构（中心辐射）。核心居中，外围环绕。"""
    fig = Fig("L2.2 模块架构", height=420, palette=palette)
    cx, cy = PAGE_W / 2.0, 210
    cw, chh = 150, 56
    fig.node("core", "研究设计", "key", cx - cw / 2.0, cy - chh / 2.0,
             cw, chh, fs=FS_LABEL, bold=True)

    names = ["样本筛选", "变量构造", "模型设定", "检验设计", "稳健性"]
    w, h = 118, 44
    pts = circle_pts(cx, cy, 5, 232, 148, start=-90.0)
    for i, ((px, py), nm) in enumerate(zip(pts, names)):
        fig.node("r%d" % (i + 1), nm, "process", px - w / 2.0, py - h / 2.0,
                 w, h)
        # 不写 exit 与 entry：让 drawio 自己算边与节点的交点。
        # 写成 0.5,0.5 会强制自节点中心出发，线段会画进节点内部
        fig.edge("er%d" % (i + 1), "core", "r%d" % (i + 1), kind="straight")
    return fig


def t_L2_3(palette):
    """L2.3 技术路线图（三阶段带回溯线）。阶段横向递进，阶段间箭头须写推进说明。

    在「三阶段横向递进」之上加一条回溯线：末阶段失败时回到首阶段修订，
    自末阶段底部下行、横向穿过、再上行回到首阶段底部，绕开全部容器。

    回溯线走在两个底部之间的一条空白带里，不压住任何容器或节点。
    """
    fig = Fig("L2.3 技术路线图", height=470, palette=palette)
    stages = [("阶段一", "问题界定", ["确定研究问题", "梳理理论依据", "提出研究假设"]),
              ("阶段二", "数据构建", ["界定样本范围", "匹配处理组", "构造核心变量"]),
              ("阶段三", "经验分析", ["基准回归", "机制检验", "稳健性检验"])]

    n = len(stages)
    gw = 96                 # 阶段之间的间隔，须容得下箭头上的推进说明文字
    cw = fit_width(n, gap=gw)
    xs = col_x(n, cw, gap=gw)
    cy, chh = MARGIN, 208

    for i, (tag, name, items) in enumerate(stages):
        x = xs[i]
        fig.container("c%d" % (i + 1), "%s %s" % (tag, name), x, cy, cw, chh)
        iw = cw - 32
        for ii, it in enumerate(items):
            fig.node("n%d_%d" % (i + 1, ii + 1), it, "process",
                     16, 44 + ii * 52, iw, 38, parent="c%d" % (i + 1))

    labels = ["转入样本构建", "转入经验分析"]
    for i in range(n - 1):
        x1 = xs[i] + cw
        x2 = xs[i + 1]
        fig.edge("eg%d" % (i + 1), "c%d" % (i + 1), "c%d" % (i + 2),
                 labels[i], kind="bold", role="semantic",
                 exit=(1.0, 0.5), entry=(0.0, 0.5),
                 points=[((x1 + x2) / 2.0, cy + chh / 2.0)])

    lane_y = cy + chh + 76
    fig.edge("efb", "c3", "c1", "失效则回溯修订", kind="dashed",
             role="semantic", exit=(0.5, 1.0), entry=(0.5, 1.0),
             points=[(xs[2] + cw / 2.0, lane_y), (xs[0] + cw / 2.0, lane_y)])
    return fig


def t_L3_1(palette):
    """L3.1 概念关系图（环形网络）。构念绕圆周排布，线宽表强弱。"""
    fig = Fig("L3.1 概念关系图", height=430, palette=palette)
    names = ["信息不对称", "信号传递", "合法性", "融资约束", "代理成本",
             "企业价值"]
    w, h = 112, 42
    cx, cy = PAGE_W / 2.0, 214
    pts = circle_pts(cx, cy, 6, 218, 148, start=-90.0)
    for i, (nm, (px, py)) in enumerate(zip(names, pts)):
        fig.node("n%d" % (i + 1), nm, "process", px - w / 2.0, py - h / 2.0,
                 w, h)
    ring = [(1, 2, "bold"), (2, 3, "straight"), (3, 4, "straight"),
            (4, 5, "straight"), (5, 6, "bold"), (6, 1, "straight")]
    for i, (a, b, k) in enumerate(ring):
        # 同中心辐射：不写 exit 与 entry，避免线画进节点内部
        fig.edge("er%d" % i, "n%d" % a, "n%d" % b, kind=k)
    # 两条跨节点的强关联用短对角线，不用对位弦：对位弦必然在圆心相交，
    # 交叉点会被误读为「这两个构念也相关」
    fig.edge("ec1", "n1", "n3", kind="straightDashed")
    fig.edge("ec2", "n4", "n6", kind="straightDashed")
    return fig


def t_L4_1(palette):
    """L4.1 逻辑树（多叉不等宽）。"""
    fig = Fig("L4.1 逻辑树", height=390, palette=palette)
    rw = 158
    fig.node("r1", "识别障碍", "key", PAGE_W / 2.0 - rw / 2.0, MARGIN,
             rw, 46, fs=FS_LABEL, bold=True)

    widths = [124, 160, 124]
    xs = col_x(3, 0, gap=44)
    total = sum(widths) + 2 * 44
    x0 = PAGE_W / 2.0 - total / 2.0
    xs = [x0, x0 + widths[0] + 44, x0 + widths[0] + widths[1] + 88]
    l2 = ["选择性偏误", "遗漏变量偏误", "测量误差"]
    for i, (nm, w) in enumerate(zip(l2, widths)):
        fig.node("m%d" % (i + 1), nm, "process", xs[i], 152, w, 42)
        fig.edge("em%d" % (i + 1), "r1", "m%d" % (i + 1), kind="main",
                 exit=(0.5, 1.0), entry=(0.5, 0.0))

    w3 = 136
    sub = ["样本自选择", "处理内生"]
    sx = xs[1] - 14
    for i, nm in enumerate(sub):
        fig.node("s%d" % (i + 1), nm, "out", sx + i * (w3 + 20), 264, w3, 40)
        fig.edge("es%d" % (i + 1), "m2", "s%d" % (i + 1), kind="main",
                 exit=(0.5, 1.0), entry=(0.5, 0.0))
    return fig


def t_L4_2(palette):
    """L4.2 矩阵分类（二乘二象限）。

    象限是**整块的矩形面**，不是「十字线加四个贴片」。矩阵之所以读得出
    矩阵，靠的是象限本身是一个面——读者一眼看到四块，而不是先看到一条
    十字再去找标签。故象限铺满格网，十字轴压在象限面上充当分界。

    着色只给**档位一致的那条对角线**，其余留白。理由与手法五相同：
    颜色要指向论证重点，四个象限各配一色会让颜色失去信息量。两维度档位
    一致（低对低、高对高）与不一致是两个可讨论的类型，前者着色即把
    「匹配与否」这一层读法直接摆出来。

    两条轴的轴名位置在二乘二与三乘三里完全一致：横轴名在格网下方居中，
    竖轴名在格网左侧、旋转九十度。同一图型的两个形态若轴名摆法不同，
    同时插入一篇论文会显得不是一套图。
    """
    fig = Fig("L4.2 矩阵分类", height=450, palette=palette)
    x0, x1 = 150, PAGE_W - 62
    y0, y1 = 62, 385
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    qw, qh = mx - x0, my - y0

    # 左为低市场化、右为高市场化；上为强规制、下为弱规制。
    # 档位一致的两个象限在对角线上：左下（低对弱）与右上（高对强）。
    quads = [
        ("低市场化 · 强规制", x0, y0, False),
        ("高市场化 · 强规制", mx, y0, True),
        ("低市场化 · 弱规制", x0, my, True),
        ("高市场化 · 弱规制", mx, my, False),
    ]
    for i, (nm, qx, qy, same) in enumerate(quads):
        fig.node("q%d" % (i + 1), nm, "plain", qx, qy, qw, qh, fs=FS_LABEL,
                 extra="strokeColor=none",
                 color_slot="c1" if same else "neutral")

    # 外框与十字轴。轴比分界粗一点，读者先看到轴、再看到象限
    fig.node("fr", "", "plain", x0, y0, x1 - x0, y1 - y0,
             extra="fillColor=none;strokeColor=#6c6c6c;strokeWidth=2", role="decor")
    fig.node("ax", "", "plain", x0, my - 1, x1 - x0, 2,
             extra="fillColor=#6c6c6c;strokeColor=none", role="decor")
    fig.node("ay", "", "plain", mx - 1, y0, 2, y1 - y0,
             extra="fillColor=#6c6c6c;strokeColor=none", role="decor")

    fig.text("xl", "市场化程度", mx - 60, y1 + 14, 120, 20, fs=FS_AXIS,
             color="#3A3A3A")
    fig.text("yl", "环境规制强度", x0 - 104, my - 10, 120, 20, fs=FS_AXIS,
             color="#3A3A3A", rotation=270)
    return fig


def t_L4_2n(palette):
    """L4.2 矩阵分类（三乘三）。两个维度各三档。

    与二乘二同一套画法：格网是**闭合的表**（四边都有外框），只给档位
    一致的格子着色。三乘三有九格，若逐一着色，颜色就不再承载信息、
    只剩噪声，故颜色只用来点出那条「两维度同档」的对角线。

    格内写的是坐标（横档在前、纵档在后），不另设行列标题——标题与坐标
    说的是同一件事，两者都写就成了重复。轴名已交代两轴是什么，档位由
    坐标文字自带。
    """
    fig = Fig("L4.2 矩阵分类", height=450, palette=palette)
    x0, x1 = 150, PAGE_W - 62
    y0, y1 = 62, 386
    cw = (x1 - x0) / 3.0
    chh = (y1 - y0) / 3.0
    xlev = ["低", "中", "高"]          # 自左向右
    ylev = ["强", "中", "弱"]          # 自上向下
    for r in range(3):
        for c in range(3):
            fig.node("c%d_%d" % (r + 1, c + 1),
                     "%s · %s" % (xlev[c], ylev[r]), "plain",
                     x0 + c * cw, y0 + r * chh, cw, chh, fs=FS_LABEL,
                     extra="strokeColor=none",
                     color_slot="c1" if (2 - r) == c else "neutral")

    # 格线：内部用浅线，四边用深线闭合。缺任意一边，读者会以为没画完
    for i in (1, 2):
        fig.node("gx%d" % i, "", "plain", x0 + i * cw - 1, y0, 2, y1 - y0,
                 extra="fillColor=#c9c9c9;strokeColor=none", role="decor")
        fig.node("gy%d" % i, "", "plain", x0, y0 + i * chh - 1, x1 - x0, 2,
                 extra="fillColor=#c9c9c9;strokeColor=none", role="decor")
    for eid, ex, ey, ew, eh in (("bt", x0, y0 - 1, x1 - x0, 2),
                                ("bb", x0, y1 - 1, x1 - x0, 2),
                                ("bl", x0 - 1, y0, 2, y1 - y0),
                                ("br", x1 - 1, y0, 2, y1 - y0)):
        fig.node(eid, "", "plain", ex, ey, ew, eh,
                 extra="fillColor=#6c6c6c;strokeColor=none", role="decor")

    fig.text("xl", "市场化程度", (x0 + x1) / 2.0 - 60, y1 + 14, 120, 20,
             fs=FS_AXIS, color="#3A3A3A")
    fig.text("yl", "环境规制强度", x0 - 104, (y0 + y1) / 2.0 - 10, 120, 20,
             fs=FS_AXIS, color="#3A3A3A", rotation=270)
    return fig


def t_L5_1(palette):
    """L5.1 泳道图（多角色）。跨道箭头垂直穿越泳道边界。"""
    fig = Fig("L5.1 泳道图", height=400, palette=palette)
    lanes = ["研究者", "数据方", "模型方"]
    acts = [["界定问题", "提出假设"], ["采集数据", "清洗匹配"],
            ["设定模型", "估计检验"]]

    lh = 100
    ys = row_y(3, lh, top=MARGIN, gap=12)
    lx, lw = 40, 132
    cx0, cw = 190, PAGE_W - 190 - 40

    boxes = {}
    for li, (role, items) in enumerate(zip(lanes, acts)):
        fig.node("role%d" % (li + 1), role, "key", lx, ys[li] + 28, lw, 44,
                 fs=FS_LABEL, bold=True)
        fig.container("lane%d" % (li + 1), "", cx0, ys[li], cw, lh)
        iw = int((cw - 60) / 2)
        for ii, it in enumerate(items):
            boxes[(li, ii)] = fig.node(
                "n%d_%d" % (li + 1, ii + 1), it, "process",
                20 + ii * (iw + 20), 30, iw, 40, parent="lane%d" % (li + 1))

    fig.edge("x1", "n1_2", "n2_1", kind="cross",
             exit=(0.5, 1.0), entry=(0.5, 0.0))
    fig.edge("x2", "n2_2", "n3_1", kind="cross",
             exit=(0.5, 1.0), entry=(0.5, 0.0))
    # 回流线走在角色栏与泳道之间的空白里，不压住两侧的任何图元
    fig.edge("x3", "n3_2", "n1_1", "反馈", kind="dashed", role="semantic",
             exit=(0.0, 0.5), entry=(0.0, 0.5),
             points=[(cx0 - 9, ys[2] + 50), (cx0 - 9, ys[0] + 50)])
    return fig


def t_L5_2(palette):
    """L5.2 时间线对照（双轴平行）。同一时点用竖向虚线连接。"""
    fig = Fig("L5.2 时间线对照", height=400, palette=palette)
    x0, x1 = 156, PAGE_W - 40   # 轴起点右移，为左侧的轴名留出位置
    ys = [130, 280]
    names = ["制度演进", "研究方法"]
    events = [[(0.1, "2016 绿色债券指引"), (0.5, "2021 碳中和债"),
               (0.85, "2024 信息披露新规")],
              [(0.2, "PSM 匹配"), (0.55, "DID 估计"),
               (0.9, "异质性分析")]]

    for i, (nm, evs) in enumerate(zip(names, events)):
        y = ys[i]
        fig.text("nm%d" % (i + 1), nm, MARGIN - 6, y - 10, 120, 20,
                 align="right", color="#3A3A3A")
        fig.node("ax%d" % (i + 1), "", "plain", x0, y, x1 - x0, 2,
                 extra="fillColor=#6c6c6c;strokeColor=none", role="decor")
        for j, (frac, txt) in enumerate(evs):
            px = x0 + frac * (x1 - x0)
            fig.node("dt%d_%d" % (i + 1, j + 1), "", "plain",
                     px - 3, y - 3, 7, 7,
                     extra="shape=ellipse;fillColor=#FFFFFF;strokeColor=#6c6c6c",
                     role="decor")
            fig.text("ev%d_%d" % (i + 1, j + 1), txt, px - 58, y + 14,
                     116, 18, fs=FS_TINY, color="#3A3A3A")

    for j, (frac, _) in enumerate(events[0]):
        px = x0 + frac * (x1 - x0)
        fig.node("link%d" % (j + 1), "", "plain", px, ys[0], 1,
                 ys[1] - ys[0],
                 extra="fillColor=#c9c9c9;strokeColor=none;dashed=1",
                 role="decor")
    return fig


TEMPLATES = [
    ("L1.1", "L1.1_算法流程", t_L1_1),
    ("L1.2", "L1.2_循环流程", t_L1_2),
    ("L2.1", "L2.1_分层架构", t_L2_1),
    ("L2.2", "L2.2_模块架构", t_L2_2),
    ("L2.2b", "L2.2_模块架构_中心辐射", t_L2_2r),
    ("L2.3", "L2.3_技术路线图", t_L2_3),
    ("L3.1", "L3.1_概念关系图", t_L3_1),
    ("L4.1", "L4.1_逻辑树", t_L4_1),
    ("L4.2", "L4.2_矩阵分类", t_L4_2),
    ("L4.2b", "L4.2_矩阵分类_三乘三", t_L4_2n),
    ("L5.1", "L5.1_泳道图", t_L5_1),
    ("L5.2", "L5.2_时间线对照", t_L5_2),
]


def default_outdir() -> Path:
    return (Path(__file__).resolve().parent.parent / "skills"
            / "research-figures" / "references" / "templates" / "logic")


def gray_outdir() -> Path:
    """灰度版另放一个目录，不放在同一目录里。

    灰度版与彩色版是同一母版的两种配色，不是两个母版。放在同一目录会让查重
    把每一对都算一次，也让选用时多出一倍的选项。分目录后，彩色版目录保持
    「一个文件即一个母版」的干净关系，灰度版按需整目录取用。
    """
    return (Path(__file__).resolve().parent.parent / "skills"
            / "research-figures" / "references" / "templates" / "logic_gray")


# 必须含语义标注的编号。这些母版的箭头承载「推进了什么」「交接了什么」一类语义，
# 按 spec-logic.md 的构图手法二，不标注即为未完成。
#
# 本表是对校验器的补充：校验器只能看出「声明为承载语义的箭头没写文字」，
# 看不出「本该承载语义却忘了声明」，而这个判断需要知道母版的意图。
# 故把意图写在这里，由生成器在自己身上落实。
REQUIRE_LABELS = {"L2.2", "L2.3", "L5.1"}


def self_check(key, fig):
    """生成后自检，返回问题表。"""
    problems = []
    role_edges = [c for c in fig.cells if c.get("edge") and c.get("role")]
    unlabeled = [c for c in role_edges if not c.get("value")]
    if unlabeled:
        problems.append("声明为承载语义但无文字的连线 %d 条：%s"
                        % (len(unlabeled),
                           "、".join(c["id"] for c in unlabeled)))
    if key in REQUIRE_LABELS:
        labeled = [c for c in fig.cells if c.get("edge") and c.get("value")]
        if not labeled:
            problems.append("该编号应有的语义标注一条也没有")

    # 节点数上限
    nodes = [c for c in fig.cells if c.get("vertex")
             and not c["style"].startswith("text;")
             and "fillColor=none" not in c["style"]]
    if len(nodes) > 20:
        problems.append("节点数 %d 超过上限 20" % len(nodes))

    # 页面宽度
    if fig.w not in (PAGE_W, PAGE_W_NARROW):
        problems.append("页面宽度 %d 不是规范值" % fig.w)

    # 越界
    for c in fig.cells:
        if not c.get("vertex"):
            continue
        x, y, w, h = c["geo"]
        if x < 0 or y < 0 or x + w > fig.w or y + h > fig.h:
            problems.append("节点 %s 越出页面 (%.0f,%.0f,%.0f,%.0f)"
                            % (c["id"], x, y, w, h))
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description="生成 L 类逻辑型图母版")
    ap.add_argument("--outdir", type=Path, default=None)
    ap.add_argument("--palette", choices=["color", "gray"], default="color")
    ap.add_argument("--only", action="append", default=None,
                    help="只生成指定编号，可重复给出")
    ap.add_argument("--list", action="store_true", help="只列出将生成的文件")
    args = ap.parse_args()

    outdir = args.outdir
    if outdir is None:
        outdir = gray_outdir() if args.palette == "gray" else default_outdir()
    if not args.list:
        outdir.mkdir(parents=True, exist_ok=True)

    keys = set(args.only or [])
    n = 0
    bad = 0
    for key, name, fn in TEMPLATES:
        if keys and key not in keys:
            continue
        if args.list:
            print("  %-42s %s" % (name + ".drawio", key))
            continue
        fig = fn(args.palette)
        problems = self_check(key, fig)
        if problems:
            bad += 1
            print("  [FAIL] %-38s" % name)
            for p in problems:
                print("         %s" % p)
            continue
        path = outdir / (name + ".drawio")
        path.write_text(fig.xml(), encoding="utf-8")
        n += 1
        print("  [OK] %-44s %4d x %4d  元素 %d"
              % (path.name, fig.w, fig.h, len(fig.cells)))

    if args.list:
        print("\n共 %d 个母版" % len(TEMPLATES))
        return 0
    print("\n共生成 %d 个文件到 %s" % (n, outdir))
    if bad:
        print("[FAIL] %d 个母版未通过自检，未写出" % bad)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
