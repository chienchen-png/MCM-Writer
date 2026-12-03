# -*- coding: utf-8 -*-
"""
图5-2 组图装配

把三个面板的 SVG 拼进一个 drawio 文件，形成投稿用的图5-2。版式为上排两栏、
下排通栏：

    ┌──────────┬──────────┐
    │   (a)    │   (b)    │   基学习器稳健性、估计设定与样本稳健性
    ├──────────┴──────────┤
    │         (c)         │   随机置换检验
    └─────────────────────┘

下排通栏是版式上的要求：面板(c)是对整体的检验，宽度须等于上排两面板之和加列
间距，读者才会把它读作对整体的检验，而不是第三幅并列图。故列间距不是任取的，
它由三个面板的原生宽度反推——面板(c) 原生宽 146.40 毫米，正好等于两个 72.00
毫米加 2.40 毫米。这条等式写成硬校验，改动任一面板宽度都会当场报错。

146.40 毫米同时是正文版心宽（A4 纸宽 210.00 减左右页边距各 31.80），故整图
插入时不必缩放。列间距因此只剩 2.40 毫米的余地——上排要尽量宽，就只能从
间距上霍。不过这个间距是两图框之间的距离，而面板内行标签一侧本身还有约 14
毫米空白，故内容之间的实际距离仍有约 17 毫米。

三处写法沿用图5-1 的装配办法：

    图像编码   drawio 内嵌图像写作 data:image/svg+xml, 后直接接 base64，
               不带 ;base64 标记。写成标准的 ;base64 形式反而渲染不出来。
    声明处理   matplotlib 的 SVG 头部带 XML 声明与指向 w3.org 的 DOCTYPE，
               内嵌前去掉。
    面板编号   (a)(b)(c) 压在各自面板左上角，Times New Roman 加粗。

另有一条本脚本特有的硬校验：**放置框的宽高比必须等于 SVG 的原生宽高比**。
放置框与原生比例不符即意味着图被拉伸，而拉伸在 drawio 里肉眼极难察觉。
图5-1 的成品中两个面板分别被拉成 1.477 与 1.535（原生 1.500），即属此类。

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

OUT = SCRIPT_DIR / "图5-2_稳健性与随机置换检验.drawio"
DIAGRAM_NAME = "图5-2 绿色债券利差效应的稳健性与随机置换检验"

# 三列布局的横向尺寸。面板尺寸取各自 SVG 的原生尺寸（单位毫米），不放大不缩小：
# 面板(a)(b) 原生 72.00 × 48.00，面板(c) 原生 146.40 × 48.00
COL_W_MM = (72.00, 72.00)
ROW_H_MM = (48.00, 48.00)

# 列间距由(c)的通栏宽反推，使(c)与外框严格对齐：
#   72.00 + 72.00 + 2.40 = 146.40
GAP_MM = 2.40
# 行间距。上排的横轴刻度与轴标题落在其下边距内约 2.29 毫米处，故两排内容之间
# 的实际距离还要加上这一截与下排的上边距
ROW_GAP_MM = 6.00
# 画布最外侧到面板的距离
OUTER_MM = 3.00

# 面板清单：(键, 文件, 编号, 起始列, 跨列数, 行, 宽, 高)。
# (c) 跨两列，宽度由 COL_W_MM 与 GAP_MM 算出，不另赋常数
PANELS = (
    ("a", "图5-2_a_基学习器稳健性.svg", "(a)", 0, 1, 0, 72.00, 48.00),
    ("b", "图5-2_b_估计设定与样本稳健性.svg", "(b)", 1, 1, 0, 72.00, 48.00),
    ("c", "图5-2_c_随机置换检验.svg", "(c)", 0, 2, 1, None, 48.00),
)

# 面板编号写在面板左上角，压在图内，不另占横向空间
LABEL_INSET_MM = (0.60, 0.60)
LABEL_BOX_MM = (20.00, 5.00)

# 毫米到像素的换算。与逻辑图规范一致，每厘米约三十七点八像素
PX_PER_MM = 3.78
LABEL_PX = 11

STYLE_IMAGE = "shape=image;verticalLabelPosition=bottom;verticalAlign=top;imageAspect=0;"
STYLE_LABEL = ("text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;"
               "fontFamily=Times New Roman;fontSize=" + str(LABEL_PX)
               + ";fontStyle=1;fontColor=#000000;strokeColor=none;fillColor=none;")

# SVG 头部两句待剥离的声明。DTD 那句含换行，故不启用点号通配
XML_DECL_RE = re.compile(r"<\?xml[^>]*\?>")
DOCTYPE_RE = re.compile(r"<!DOCTYPE[^>]*>")

# SVG 根元素的 width/height 属性，用于读原生尺寸
SVG_SIZE_RE = re.compile(r'<svg[^>]*?\swidth="([\d.]+)(pt|px|mm|cm)"\s+height="([\d.]+)(pt|px|mm|cm)"')
UNIT_MM = {"pt": 25.4 / 72.0, "px": 25.4 / 96.0, "mm": 1.0, "cm": 10.0}

# 宽高比校验的容差。SVG 里的尺寸保留六位小数，换算成毫米后末位有约 1e-9 的
# 偏差，故容差取 1e-6：既不会因浮点噪声误报，也远小于真实拉伸的量级
# （图5-1 成品中两个面板被拉到 1.477 与 1.535，偏差约两个百分点）
RATIO_TOL = 1e-6

# 回读校验的容差。成品里的坐标已取整到两位小数像素，在 553 像素宽的画布上
# 相对误差可达 2e-5，故回读时用像素级容差。取 1e-4 仍比真实拉伸小两个量级
PX_TOL = 1e-4


# ============================================================================
# 生成区
# ============================================================================

def to_px(mm):
    """毫米换算为像素，保留两位小数。"""
    return round(mm * PX_PER_MM, 2)


def column_x():
    """按列宽与列间距算出各列的起始横坐标（相对面板区左缘）。"""
    offsets, cursor = [0.0], 0.0
    for width in COL_W_MM[:-1]:
        cursor += width + GAP_MM
        offsets.append(cursor)
    return tuple(offsets)


def row_y():
    """按行高与行间距算出各行的起始纵坐标（相对面板区上缘）。"""
    offsets, cursor = [0.0], 0.0
    for height in ROW_H_MM[:-1]:
        cursor += height + ROW_GAP_MM
        offsets.append(cursor)
    return tuple(offsets)


def span_width(ncol):
    """跨 ncol 列的面板宽度，等于这几列的列宽之和加中间的列间距。"""
    return sum(COL_W_MM[:ncol]) + GAP_MM * (ncol - 1)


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
        raise FileNotFoundError(f"找不到面板文件：{path}")
    text = path.read_text(encoding="utf-8")
    text = XML_DECL_RE.sub("", text)
    text = DOCTYPE_RE.sub("", text)
    text = text.lstrip("\ufeff \t\r\n")
    if not text.startswith("<svg"):
        raise ValueError(f"剥离声明后的内容不是 SVG 根元素：{path.name}")
    # 回读一遍，确认剥声明没有把文件弄坏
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
    """算出三个面板的放置框与画布尺寸，返回放置表与版面参数。"""
    cols, rows = column_x(), row_y()
    boxes, checks = [], []
    for key, name, label, col, ncol, row, width, height in PANELS:
        path = SCRIPT_DIR / name
        nat_w, nat_h = native_size_mm(path)
        if width is None:
            width = span_width(ncol)
        if abs(width / height - nat_w / nat_h) > RATIO_TOL:
            raise ValueError(
                f"面板{key}放置框比例 {width / height:.6f} 与原生比例 "
                f"{nat_w / nat_h:.6f} 不符，图会被拉伸"
            )
        # 跨全部列的面板，其宽度必须与通栏宽一致，否则与上排错位
        if ncol == len(COL_W_MM) and abs(width - span_width(ncol)) > RATIO_TOL:
            raise ValueError(f"面板{key}的通栏宽 {width} 与上排两栏之和 {span_width(ncol)} 不符")
        boxes.append({"key": key, "label": label, "path": path,
                      "x": OUTER_MM + cols[col], "y": OUTER_MM + rows[row],
                      "w": width, "h": height,
                      "nat": (nat_w, nat_h)})
        checks.append((key, nat_w, nat_h, width, height))
    return boxes, checks


def build():
    """生成 drawio 的 XML 树，返回根元素与版面参数。"""
    boxes, checks = layout()
    outer = OUTER_MM
    page_w = outer * 2 + span_width(len(COL_W_MM))
    page_h = outer * 2 + sum(ROW_H_MM) + ROW_GAP_MM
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

    # 先写三张图，再写三个编号，编号因而叠在图之上
    for box in boxes:
        style = STYLE_IMAGE + "image=" + to_data_uri(clean_svg(box["path"]))
        add_cell(root, f"img-{box['key']}", "", style,
                 (to_px(box["x"]), to_px(box["y"]), to_px(box["w"]), to_px(box["h"])))
    for box in boxes:
        add_cell(root, f"lbl-{box['key']}", box["label"], STYLE_LABEL,
                 (to_px(box["x"] + LABEL_INSET_MM[0]),
                  to_px(box["y"] + LABEL_INSET_MM[1]),
                  label_w, label_h))

    ET.indent(mxfile, space="    ")
    return mxfile, {"page": (page_w, page_h), "boxes": boxes, "checks": checks}


def write(mxfile, path):
    """写出 drawio。声明 UTF-8，避免中文图名在别的编辑器里变成乱码。"""
    body = ET.tostring(mxfile, encoding="unicode")
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + body + "\n",
                    encoding="utf-8", newline="\n")
    return path.stat().st_size


def verify(path):
    """回读成品，核对版面不变量、编号齐全、内嵌图像可解回原字节与写法。"""
    root = ET.parse(path).getroot()
    source = {key: clean_svg(SCRIPT_DIR / name)
              for key, name, *_ in PANELS}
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

    # 版面不变量：上排两图等高同线，下排通栏且与外框对齐，三图比例均未被拉伸
    a, b, c = (boxes[f"img-{k}"] for k in ("a", "b", "c"))
    if abs(a[1] - b[1]) > PX_TOL or abs(a[3] - b[3]) > PX_TOL:
        raise ValueError("上排两图未对齐或高度不等")
    if abs(b[0] - (a[0] + a[2]) - to_px(GAP_MM)) > PX_TOL:
        raise ValueError("上排两图的列间距与设定不符")
    if abs(c[0] - a[0]) > PX_TOL:
        raise ValueError("下排左缘与上排左缘未对齐")
    if abs(c[2] - (b[0] + b[2] - a[0])) > PX_TOL:
        raise ValueError("下排通栏宽与上排两图总宽不符")
    if abs(c[1] - (a[1] + a[3]) - to_px(ROW_GAP_MM)) > PX_TOL:
        raise ValueError("两排之间的行间距与设定不符")
    for key, name, *_ in PANELS:
        nat_w, nat_h = native_size_mm(SCRIPT_DIR / name)
        _, _, w, h = boxes[f"img-{key}"]
        if abs(w / h - nat_w / nat_h) > PX_TOL:
            raise ValueError(f"面板{key}宽高比 {w / h:.6f} 与原生 {nat_w / nat_h:.6f} 不符")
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

    print(f"[OK] {OUT.name}")
    print(f"[版式] 上排 (a)(b) 两栏，下排 (c) 通栏；"
          f"内嵌图像 {images} 张，编号 {' '.join(labels)}")
    print(f"[面板] 原生尺寸与放置框逐一同比例，无拉伸")
    for key in ("a", "b", "c"):
        nat_w, nat_h = boxes[key]["nat"]
        print(f"       ({key})  原生 {nat_w:6.2f} x {nat_h:5.2f} -> "
              f"放置 {boxes[key]['w']:6.2f} x {boxes[key]['h']:5.2f} 毫米，"
              f"比例 {boxes[key]['w'] / boxes[key]['h']:.4f}")
    print(f"[间距] 列间距 {GAP_MM:.2f} 毫米，行间距 {ROW_GAP_MM:.2f} 毫米，"
          f"外缘 {OUTER_MM:.2f} 毫米")
    print(f"[对齐] 通栏宽 {span_width(2):.2f} = "
          f"{COL_W_MM[0]:.2f} + {COL_W_MM[1]:.2f} + {GAP_MM:.2f}，"
          f"下排与上排外框严格对齐")
    print("[编号] 面板编号压在图内左上角，其缩进 "
          f"{LABEL_INSET_MM[0]:.2f} x {LABEL_INSET_MM[1]:.2f} 毫米")
    print(f"[画布] {page_w / 10:.2f} x {page_h / 10:.2f} 厘米，"
          f"{to_px(page_w):.1f} x {to_px(page_h):.1f} 像素")
    # drawio 导出的是内容外接框，不含画布的外缘留白
    content_w = span_width(2)
    content_h = sum(ROW_H_MM) + ROW_GAP_MM
    print(f"[导出] 内容外接框 {content_w / 10:.2f} x {content_h / 10:.2f} 厘米；"
          f"宽度恰等于正文有效宽度 14.64 厘米，插入时不缩放")
    print("[编码] 图像写作 data:image/svg+xml, 后直接接 base64")


if __name__ == "__main__":
    main()
