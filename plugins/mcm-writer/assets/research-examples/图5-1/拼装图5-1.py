# -*- coding: utf-8 -*-
"""
图5-1 组图装配

把两个面板的 SVG 按最终版式拼进一个 drawio 文件，形成投稿用的图5-1。

两个面板各保持生成时的原尺寸，不缩放，字号因而不变。装配只负责版面与面板编号：

    面板(a)  图5-1_a.svg   森林图加山脊密度
    面板(b)  图5-1_b.svg   路径分解散点图

两点写法上的讲究，都是照同项目的数学建模组图母版取的：

    图像编码   drawio 内嵌图像写的是 data:image/svg+xml, 后直接接 base64，
               不带 ;base64 标记。写成标准的 ;base64 形式反而渲染不出来。
    声明处理   matplotlib 的 SVG 头部带 XML 声明与指向 w3.org 的 DOCTYPE，
               母版里留着这两句也能显示，本脚本仍去掉，图元短一些，也不必
               依赖编辑器对它的容忍。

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

PANEL_SVG = {
    "a": SCRIPT_DIR / "图5-1_a.svg",
    "b": SCRIPT_DIR / "图5-1_b.svg",
}
OUT = SCRIPT_DIR / "图5-1_绿色溢价的路径与渠道效应.drawio"
DIAGRAM_NAME = "图5-1 绿色溢价的路径与渠道效应"
PANEL_TITLE = {"a": "(a)", "b": "(b)"}

# 面板尺寸取各自 SVG 的原尺寸（12.30 × 8.20 厘米），不放大也不缩小
PANEL_W_MM = 123.0
PANEL_H_MM = 82.0

# 面板之间的列间距。两幅图框之间虽是 8 毫米，但 SVG 自身左右还各有墨迹留白
# （面板a 左 5.7 右 2.8 毫米，面板b 左 6.0 右 2.8 毫米），故两图内容之间
# 实际相隔约 16.8 毫米
GAP_MM = 8.0
OUTER_MM = 3.0

# 面板编号写在面板左上角，压在图内，不另占横向空间
LABEL_INSET_MM = (0.6, 0.2)
LABEL_BOX_MM = (30.0, 6.0)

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


# ============================================================================
# 生成区
# ============================================================================

def to_px(mm):
    """毫米换算为像素，保留两位小数。"""
    return round(mm * PX_PER_MM, 2)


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


def build():
    """生成 drawio 的 XML 树，返回根元素与本脚本算出的版面参数。"""
    panel_w, panel_h = to_px(PANEL_W_MM), to_px(PANEL_H_MM)
    gap, outer = to_px(GAP_MM), to_px(OUTER_MM)
    inset_x, inset_y = (to_px(v) for v in LABEL_INSET_MM)
    label_w, label_h = (to_px(v) for v in LABEL_BOX_MM)

    page_w = outer * 2 + panel_w * 2 + gap
    page_h = outer * 2 + panel_h
    columns = {"a": outer, "b": outer + panel_w + gap}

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
        "pageWidth": str(page_w), "pageHeight": str(page_h),
        "math": "0", "shadow": "0", "background": "#FFFFFF",
    })
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})

    for key in ("a", "b"):
        x, y = columns[key], outer
        # 图像本身写在 style 的 image= 里，value 留空，否则 drawio 会把数据
        # URI 当成节点文字
        style = STYLE_IMAGE + "image=" + to_data_uri(clean_svg(PANEL_SVG[key]))
        add_cell(root, f"img-{key}", "", style, (x, y, panel_w, panel_h))
        # 编号压在面板左上角。后于图像写入，故叠在图之上
        add_cell(root, f"lbl-{key}", PANEL_TITLE[key], STYLE_LABEL,
                 (x + inset_x, y + inset_y, label_w, label_h))

    ET.indent(mxfile, space="    ")
    return mxfile, {"page": (page_w, page_h), "columns": columns,
                    "panel": (panel_w, panel_h), "gap": gap, "outer": outer}


def write(mxfile, path):
    """写出 drawio。声明 UTF-8，避免中文图名在别的编辑器里变成乱码。"""
    body = ET.tostring(mxfile, encoding="unicode")
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + body + "\n",
                    encoding="utf-8", newline="\n")
    return path.stat().st_size


def verify(path):
    """回读成品，核对版面不变量、编号齐全、内嵌图像可解回原字节与写法。

    版面不变量逐条写死，是因为曾出现过一个面板宽度被写成 460.66 而非 464.94
    的情形，肉眼看不出来（横向差千分之九），浏览器会照单渲染成轻微压扁。
    把等宽、等高、间距、宽高比四项做成硬校验，这类偏差才会当场抛错。
    """
    root = ET.parse(path).getroot()
    source = {key: clean_svg(value) for key, value in PANEL_SVG.items()}
    images, labels, boxes = 0, [], []
    for cell in root.iter("mxCell"):
        style = cell.get("style") or ""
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
            geo = cell.find("mxGeometry")
            boxes.append(tuple(float(geo.get(k))
                               for k in ("x", "y", "width", "height")))
            images += 1
        elif style.startswith("text;"):
            labels.append(cell.get("value"))

    if images != len(PANEL_SVG):
        raise ValueError(f"内嵌图像数量为{images}，应为{len(PANEL_SVG)}")
    if labels != [PANEL_TITLE["a"], PANEL_TITLE["b"]]:
        raise ValueError(f"面板编号不符：{labels}")

    want_w, want_h = to_px(PANEL_W_MM), to_px(PANEL_H_MM)
    for box in boxes:
        if abs(box[2] - want_w) > 1e-9 or abs(box[3] - want_h) > 1e-9:
            raise ValueError(f"面板尺寸 {box[2]} x {box[3]} 与设定不符")
        if abs(box[2] / box[3] - PANEL_W_MM / PANEL_H_MM) > 1e-9:
            raise ValueError("面板宽高比与源图不符，图会被拉伸")
    if abs(boxes[1][0] - (boxes[0][0] + boxes[0][2]) - to_px(GAP_MM)) > 1e-9:
        raise ValueError("两图的列间距与设定不符")
    if abs(boxes[0][1] - boxes[1][1]) > 1e-9:
        raise ValueError("两图未对齐在同一横线上")
    return images, labels


# ============================================================================
# 主程序区
# ============================================================================

def main():
    mxfile, geo = build()
    write(mxfile, OUT)
    images, labels = verify(OUT)

    page_w, page_h = geo["page"]
    panel_w, panel_h = geo["panel"]
    print(f"[OK] {OUT.name}")
    print(f"[面板] 各 {PANEL_W_MM / 10:.2f} x {PANEL_H_MM / 10:.2f} 厘米，"
          f"原尺寸不缩放，内嵌图像 {images} 张")
    print(f"[编号] {' 与 '.join(labels)} 压在各自面板左上角，"
          f"Times New Roman 加粗 {LABEL_PX} 像素")
    print(f"[间距] 图框间距 {GAP_MM:.1f} 毫米，外缘 {OUTER_MM:.1f} 毫米")
    print("[间隙] 两图内容之间约 16.8 毫米（含 SVG 自身左右的墨迹留白）")
    print(f"[图体] {page_w / PX_PER_MM / 10:.2f} x "
          f"{page_h / PX_PER_MM / 10:.2f} 厘米，"
          f"{panel_w:.1f} x {panel_h:.1f} 像素")
    print("[编码] 图像写作 data:image/svg+xml, 后直接接 base64")


if __name__ == "__main__":
    main()
