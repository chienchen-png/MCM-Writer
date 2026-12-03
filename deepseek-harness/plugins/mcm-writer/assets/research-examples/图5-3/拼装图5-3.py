# -*- coding: utf-8 -*-
"""
图5-3 组图装配

把四幅面板拼进一个 drawio 文件，形成投稿用的图5-3。版式为 2×2：

    ┌───────────────────┬──────────────────┐
    │        (a)        │       (b)        │  产权性质、行业碳强度
    ├───────────────────┼──────────────────┤
    │        (c)        │       (d)        │  市场阶段、区域绿色政策
    └───────────────────┴──────────────────┘

不放图例。三种元素由栏内图形本身表达：矩形加中位线是分位结构，散点是原始观测，
右侧半幅钟形是密度形态，形态自解释；再加一行符号说明反成赞笔。

纵轴标题只在左列两幅保留，右列两幅不写。四幅的纵轴量纲相同，按组图规范
「轴标题整组只保留一份，置于外侧面板」，同一句「个体处理效应（百分点）」不应
在图中出现两次。两列的留白位置一致，故四幅图幅与绘图区尺寸仍完全一致。

面板编号 (a)(b)(c)(d) 压在各面板绘图区的左上角，与图3-1、图5-1 同一套写法。

三处写法沿用图5-1、图5-2 的装配办法：

    图像编码   drawio 内嵌图像写作 data:image/svg+xml, 后直接接 base64，
               不带 ;base64 标记。写成标准的 ;base64 形式反而渲染不出来。
    声明处理   matplotlib 的 SVG 头部带 XML 声明与指向 w3.org 的 DOCTYPE，
               内嵌前去掉。
    比例校验   放置框的宽高比必须等于 SVG 的原生宽高比，否则图会被拉伸，
               而拉伸在 drawio 里肉眼极难察觉。

运行方式：直接执行本脚本，无需参数。
输出：同目录下的一份 drawio。
"""

import base64
import re
import xml.etree.ElementTree as ET
from pathlib import Path


# ============================================================================
# 版式区
# ============================================================================

SCRIPT_DIR = Path(__file__).resolve().parent

OUT = SCRIPT_DIR / "图5-3_个体效应分布.drawio"
DIAGRAM_NAME = "图5-3 个体处理效应的分布"

# 版面清单：(键, 文件, 编号, 列, 行, 宽, 高)，尺寸单位为毫米。
# 四幅面板与图例均由 绘制图5-3 脚本产出，尺寸固定，故此处直接写明并可校验
PANELS = (
    ("a", "图5-3_a_产权性质.svg", "(a)", 0, 0, 70.00, 46.00),
    ("b", "图5-3_b_行业碳强度.svg", "(b)", 1, 0, 70.00, 46.00),
    ("c", "图5-3_c_市场阶段.svg", "(c)", 0, 1, 70.00, 46.00),
    ("d", "图5-3_d_区域绿色政策.svg", "(d)", 1, 1, 70.00, 46.00),
)

# 横向尺寸。列间距取 6.40 毫米，使两列之和恰为 146.40 毫米，即正文有效宽度
# 14.64 厘米，插入时不缩放
COL_W_MM = 70.00
GAP_MM = 6.40
# 纵向尺寸。行间距取 5.00 毫米；两幅之间另有面板自身上下边距共约十毫米，
# 故上下两排内容之间实际相隔约十五毫米
ROW_H_MM = 46.00
ROW_GAP_MM = 5.00
# 画布最外侧到内容的距离
OUTER_MM = 3.00

# 面板编号的位置，以各面板绘图区的左上角为基准。
# 绘图区左缘距面板左缘为面板宽的 15.5%（容纵轴标题与刻度），上缘距面板上缘
# 为面板高的 3.0%。编号再向内缩一点，落在绘图区内的空白处
PLOT_LEFT_RATIO = 0.155
PLOT_TOP_RATIO = 0.030
LABEL_INSET_MM = (1.60, 0.60)
LABEL_BOX_MM = (20.00, 5.00)

PX_PER_MM = 3.78
LABEL_PX = 11

STYLE_IMAGE = "shape=image;verticalLabelPosition=bottom;verticalAlign=top;imageAspect=0;"
STYLE_LABEL = ("text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;"
               "fontFamily=Times New Roman;fontSize=" + str(LABEL_PX)
               + ";fontStyle=1;fontColor=#000000;strokeColor=none;fillColor=none;")

XML_DECL_RE = re.compile(r"<\?xml[^>]*\?>")
DOCTYPE_RE = re.compile(r"<!DOCTYPE[^>]*>")
SVG_SIZE_RE = re.compile(
    r'<svg[^>]*?\swidth="([\d.]+)(pt|px|mm|cm)"\s+height="([\d.]+)(pt|px|mm|cm)"')
UNIT_MM = {"pt": 25.4 / 72.0, "px": 25.4 / 96.0, "mm": 1.0, "cm": 10.0}

# 宽高比与坐标的校验容差。SVG 尺寸保留六位小数，换算成毫米后末位有约 1e-9 的
# 偏差；成品里的坐标已取整到两位小数像素，多步相减会把这一层取整误差累加，实测
# 可达零点零一像素。故版面校验的容差取 0.05 像素——仍比肉眼可辨的错位小三个
# 量级（真实的拉伸约在百分之一的量级，即数像素以上），但不会被取整噪声误报
RATIO_TOL = 1e-6
PX_TOL = 0.05


# ============================================================================
# 生成区
# ============================================================================

def to_px(mm):
    """毫米换算为像素，保留两位小数。"""
    return round(mm * PX_PER_MM, 2)


def native_size_mm(path):
    """从 SVG 根元素读出原生宽高，单位为毫米。"""
    head = path.read_text(encoding="utf-8")[:2000]
    match = SVG_SIZE_RE.search(head)
    if not match:
        raise ValueError(f"读不出 SVG 原生尺寸：{path.name}")
    w, wu, h, hu = match.groups()
    return float(w) * UNIT_MM[wu], float(h) * UNIT_MM[hu]


def clean_svg(path):
    """读入 SVG，剥掉 XML 声明与外部 DTD，返回可直接嵌入的字节。"""
    if not path.exists():
        raise FileNotFoundError(f"找不到文件：{path}")
    text = path.read_text(encoding="utf-8")
    text = XML_DECL_RE.sub("", text)
    text = DOCTYPE_RE.sub("", text)
    text = text.lstrip("\ufeff \t\r\n")
    if not text.startswith("<svg"):
        raise ValueError(f"剥离声明后的内容不是 SVG 根元素：{path.name}")
    ET.fromstring(text.encode("utf-8"))
    return text.encode("utf-8")


def to_data_uri(payload):
    """字节转 drawio 用的数据 URI。媒体类型后直接接 base64，不加 ;base64。"""
    return "data:image/svg+xml," + base64.b64encode(payload).decode("ascii")


def add_cell(root, cell_id, value, style, box):
    """写入一个图元节点，坐标与尺寸显式给全，不让编辑器自动排版。"""
    cell = ET.SubElement(root, "mxCell", {
        "id": cell_id, "value": value, "style": style,
        "vertex": "1", "parent": "1",
    })
    x, y, width, height = box
    ET.SubElement(cell, "mxGeometry", {
        "x": str(x), "y": str(y), "width": str(width), "height": str(height),
        "as": "geometry",
    })


def layout():
    """算出各面板的放置框，返回放置表与画布尺寸。"""
    span_w = COL_W_MM * 2 + GAP_MM
    row_y = (OUTER_MM, OUTER_MM + ROW_H_MM + ROW_GAP_MM)
    col_x = (OUTER_MM, OUTER_MM + COL_W_MM + GAP_MM)

    boxes = []
    for key, name, label, col, row, w, h in PANELS:
        path = SCRIPT_DIR / name
        nat_w, nat_h = native_size_mm(path)
        if abs(w / h - nat_w / nat_h) > RATIO_TOL:
            raise ValueError(
                f"面板{key}放置框比例 {w / h:.6f} 与原生比例 {nat_w / nat_h:.6f} "
                f"不符，图会被拉伸"
            )
        boxes.append({"key": key, "label": label, "path": path,
                      "x": col_x[col], "y": row_y[row], "w": w, "h": h,
                      "nat": (nat_w, nat_h)})

    page_w = OUTER_MM * 2 + span_w
    page_h = OUTER_MM * 2 + ROW_H_MM * 2 + ROW_GAP_MM
    return boxes, (page_w, page_h), span_w


def build():
    """生成 drawio 的 XML 树，返回根元素与版面参数。"""
    boxes, (page_w, page_h), span_w = layout()
    inset_x, inset_y = (to_px(v) for v in LABEL_INSET_MM)
    label_w, label_h = (to_px(v) for v in LABEL_BOX_MM)

    mxfile = ET.Element("mxfile", {
        "host": "app.diagrams.net", "agent": "research-figures",
        "version": "24.0.0",
    })
    diagram = ET.SubElement(mxfile, "diagram",
                            {"name": DIAGRAM_NAME, "id": "diagram-1"})
    model = ET.SubElement(diagram, "mxGraphModel", {
        "dx": "1400", "dy": "1000", "grid": "0", "gridSize": "10",
        "guides": "1", "tooltips": "1", "connect": "1", "arrows": "1",
        "fold": "1", "page": "1", "pageScale": "1",
        "pageWidth": str(to_px(page_w)), "pageHeight": str(to_px(page_h)),
        "math": "0", "shadow": "0", "background": "#FFFFFF",
    })
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})

    # 先写五张图，再写四个编号，编号因而叠在图之上
    for box in boxes:
        style = STYLE_IMAGE + "image=" + to_data_uri(clean_svg(box["path"]))
        add_cell(root, f"img-{box['key']}", "", style,
                 (to_px(box["x"]), to_px(box["y"]),
                  to_px(box["w"]), to_px(box["h"])))
    for box in boxes:
        if box["label"] is None:
            continue
        add_cell(root, f"lbl-{box['key']}", box["label"], STYLE_LABEL,
                 (to_px(box["x"] + box["w"] * PLOT_LEFT_RATIO + inset_x),
                  to_px(box["y"] + box["h"] * PLOT_TOP_RATIO + inset_y),
                  label_w, label_h))

    ET.indent(mxfile, space="    ")
    return mxfile, {"page": (page_w, page_h), "boxes": boxes, "span": span_w}


def write(mxfile, path):
    """写出 drawio。声明 UTF-8，避免中文图名在别的编辑器里变成乱码。"""
    body = ET.tostring(mxfile, encoding="unicode")
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + body + "\n",
                    encoding="utf-8", newline="\n")
    return path.stat().st_size


def verify(path):
    """回读成品，核对版面不变量、编号齐全、内嵌图像可解回原字节与写法。"""
    root = ET.parse(path).getroot()
    source = {b["key"]: clean_svg(b["path"]) for b in layout()[0]}
    images, labels, boxes = 0, [], {}
    for cell in root.iter("mxCell"):
        style = cell.get("style") or ""
        geo = cell.find("mxGeometry")
        if "shape=image" in style:
            if ";base64," in style:
                raise ValueError("图像仍写成 ;base64 形式，drawio 不渲染")
            if not re.search(r"image=data:image/svg\+xml,[A-Za-z0-9+/=]+$", style):
                raise ValueError("图像数据 URI 形式不对")
            decoded = base64.b64decode(style.split("image=", 1)[1].split(",", 1)[1])
            if decoded not in source.values():
                raise ValueError("内嵌图像与源 SVG 不一致")
            if b"<!DOCTYPE" in decoded or b"<?xml" in decoded:
                raise ValueError("内嵌图像仍带外部声明")
            ET.fromstring(decoded)
            boxes[cell.get("id")] = tuple(float(geo.get(k))
                                          for k in ("x", "y", "width", "height"))
            images += 1
        elif style.startswith("text;"):
            labels.append(cell.get("value"))

    if images != len(PANELS):
        raise ValueError(f"内嵌图像数量为{images}，应为{len(PANELS)}")
    if labels != [p[2] for p in PANELS]:
        raise ValueError(f"面板编号不符：{labels}")

    a, b = boxes["img-a"], boxes["img-b"]
    c, d = boxes["img-c"], boxes["img-d"]
    if abs(a[1] - b[1]) > PX_TOL or abs(a[3] - b[3]) > PX_TOL:
        raise ValueError("上排两图未对齐或高度不等")
    if abs(c[1] - d[1]) > PX_TOL or abs(c[3] - d[3]) > PX_TOL:
        raise ValueError("下排两图未对齐或高度不等")
    if abs(a[0] - c[0]) > PX_TOL or abs(b[0] - d[0]) > PX_TOL:
        raise ValueError("左右两列未对齐")
    if abs(b[0] - (a[0] + a[2]) - to_px(GAP_MM)) > PX_TOL:
        raise ValueError("列间距与设定不符")
    if abs(c[1] - (a[1] + a[3]) - to_px(ROW_GAP_MM)) > PX_TOL:
        raise ValueError("行间距与设定不符")
    for box in layout()[0]:
        _, _, w, h = boxes[f"img-{box['key']}"]
        nat_w, nat_h = box["nat"]
        if abs(w / h - nat_w / nat_h) > PX_TOL:
            raise ValueError(
                f"{box['key']}的宽高比 {w / h:.6f} 与原生 {nat_w / nat_h:.6f} 不符")
    return images, labels


# ============================================================================
# 主程序区
# ============================================================================

def main():
    mxfile, geo = build()
    write(mxfile, OUT)
    images, labels = verify(OUT)

    page_w, page_h = geo["page"]
    boxes = {b["key"]: b for b in geo["boxes"]}
    span = geo["span"]

    print(f"[OK] {OUT.name}")
    print(f"[版式] 2×2；内嵌图像 {images} 张，编号 {' '.join(labels)}")
    for key in ("a", "b", "c", "d"):
        bx = boxes[key]
        print(f"       ({key})  原生 {bx['nat'][0]:5.2f} x {bx['nat'][1]:5.2f} -> "
              f"放置 {bx['w']:5.2f} x {bx['h']:5.2f} 毫米，"
              f"比例 {bx['w'] / bx['h']:.4f}，"
              f"位置 ({bx['x']:6.2f}, {bx['y']:6.2f})")
    print(f"[间距] 列间距 {GAP_MM:.2f} 毫米，行间距 {ROW_GAP_MM:.2f} 毫米，"
          f"外缘 {OUTER_MM:.2f} 毫米")
    print(f"[画布] {page_w / 10:.2f} x {page_h / 10:.2f} 厘米，"
          f"{to_px(page_w):.1f} x {to_px(page_h):.1f} 像素")
    # drawio 导出的是内容外接框，不含画布外缘留白
    content_w = span
    content_h = page_h - OUTER_MM * 2
    print(f"[导出] 内容外接框 {content_w / 10:.2f} x {content_h / 10:.2f} 厘米；"
          f"宽度等于两列之和加列间距，即 {span / 10:.2f} 厘米")
    print("[编号] (a)(b)(c)(d) 压在各面板绘图区左上角，Times New Roman 加粗")
    print("[标题] 纵轴标题只在左列两幅，右列两幅不写；绘图区尺寸四幅一致")
    print("[编码] 图像写作 data:image/svg+xml, 后直接接 base64")


if __name__ == "__main__":
    main()

