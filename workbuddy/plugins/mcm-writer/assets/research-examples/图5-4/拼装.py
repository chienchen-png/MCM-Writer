# -*- coding: utf-8 -*-
"""
图5-4 方案二 组图装配

把四幅面板拼进一个 drawio 文件，形成方案二的完整组图。版式为左侧主图加右侧
三行网格（D8.7 主图加网格）：

    ┌────────────────────────┬──────────────┐
    │         (a)            │     (b)      │  归因总览、依赖_期限
    │                        ├──────────────┤
    │      归因总览           │     (c)      │  依赖_发行规模
    │                        ├──────────────┤
    │                        │     (d)      │  依赖_发行年份
    └────────────────────────┴──────────────┘

两侧高度严格相等：主图高 140 毫米，网格总高 40×3＋10×2＝140 毫米。格高与行间距
改动时主图高会自动跟随，见 绘制方案二 脚本里的推导式。

网格行间距取 10 毫米而不取常规的四到六毫米，是为了容纳面板编号带。三幅依赖图的
左上角虽然无点（实测 0 个），但主图（归因总览）的左上角有一百一十二个点，无法
把编号统一放进图内左上角。故改用图外上方的一条编号带：位置统一、不压任何数据，
代价是行间距须留出一条带的高度。

面板编号 (a)(b)(c)(d) 写在各自面板上方的窄带内，不压图内内容。带高 5 毫米，
主图与网格首格的编号同在组图顶部那一条带内。

三处写法沿用图5-1、图5-2、方案一的装配办法：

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

OUT = SCRIPT_DIR / "图5-4_第一版.drawio"
DIAGRAM_NAME = "图5-4 第一版 SHAP归因组图"

# 面板清单：(键, 文件, 编号)。尺寸不写常数而由各 SVG 的原生尺寸读出：
# 主图高由网格总高反推、宽由目标比例反推，出图脚本里改一格都会牵动主图，
# 把尺寸硬写在装配脚本里必然不同步，且不同步时图会被拉伸
OVERVIEW = ("a", "a_归因总览.svg", "(a)")
GRID = (
    ("b", "b_依赖_期限.svg", "(b)"),
    ("c", "c_依赖_发行规模.svg", "(c)"),
    ("d", "d_依赖_发行年份.svg", "(d)"),
)

# 网格的行间距。须容下该格上方的编号带（4.5 毫米）并留出一点间隙。此值必须与
# 出图脚本里的 GRID_ROW_GAP 一致，否则主图高与网格总高不再相等，两侧不等高
GRID_ROW_GAP = 5.00
# 主图与网格之间的列间距，同样须与出图脚本一致
GROUP_COL_GAP = 3.50
# 画布最外侧到内容距离
OUTER_MM = 3.00

# 面板编号写在面板上方的一条窄带内，不压图内内容
LABEL_BAND_MM = 4.50
LABEL_INSET_MM = (0.20, 0.40)
LABEL_BOX_MM = (14.00, 4.20)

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

# 宽高比与坐标的校验容差。成品坐标取整到两位小数像素，多步相减会累加这一层
# 取整误差，实测可达零点零一像素，故容差取 0.05 像素；真实的拉伸在百分之一的
# 量级，即数像素以上，不会被这个容差放过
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
        raise FileNotFoundError(f"找不到面板文件：{path}")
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
    """算出四幅面板的放置框，返回放置表与画布尺寸。

    各面板的放置尺寸取其 SVG 的原生尺寸，不缩放，字号因而保持出图时的磅值。
    """
    panel_x = OUTER_MM
    panel_y = OUTER_MM + LABEL_BAND_MM

    boxes = []
    for key, name, label in (OVERVIEW,):
        path = SCRIPT_DIR / name
        w, h = native_size_mm(path)
        boxes.append({"key": key, "label": label, "path": path,
                      "x": panel_x, "y": panel_y, "w": w, "h": h,
                      "band_y": OUTER_MM, "nat": (w, h)})

    ov_w, ov_h = boxes[0]["w"], boxes[0]["h"]
    grid_x = OUTER_MM + ov_w + GROUP_COL_GAP

    cursor = panel_y
    for key, name, label in GRID:
        path = SCRIPT_DIR / name
        w, h = native_size_mm(path)
        # 每个格子另占一条编号带，带的下沿紧贴该格上沿
        boxes.append({"key": key, "label": label, "path": path,
                      "x": grid_x, "y": cursor, "w": w, "h": h,
                      "band_y": cursor - LABEL_BAND_MM, "nat": (w, h)})
        cursor += h + GRID_ROW_GAP

    grid_h = cursor - GRID_ROW_GAP - panel_y
    if abs(grid_h - ov_h) > RATIO_TOL:
        raise ValueError(
            f"网格总高 {grid_h:.4f} 与主图高 {ov_h:.4f} 不符，两侧会不等高；"
            f"请先重跑出图脚本"
        )

    content_w = ov_w + GROUP_COL_GAP + boxes[1]["w"]
    content_h = LABEL_BAND_MM + ov_h
    page_w = content_w + OUTER_MM * 2
    page_h = content_h + OUTER_MM * 2
    return boxes, (page_w, page_h), (content_w, content_h)


def build():
    """生成 drawio 的 XML 树，返回根元素与版面参数。"""
    boxes, (page_w, page_h), content = layout()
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

    # 先写四张图，再写四个编号，编号因而叠在图之上
    for box in boxes:
        style = STYLE_IMAGE + "image=" + to_data_uri(clean_svg(box["path"]))
        add_cell(root, f"img-{box['key']}", "", style,
                 (to_px(box["x"]), to_px(box["y"]),
                  to_px(box["w"]), to_px(box["h"])))
    for box in boxes:
        add_cell(root, f"lbl-{box['key']}", box["label"], STYLE_LABEL,
                 (to_px(box["x"] + inset_x), to_px(box["band_y"] + inset_y),
                  label_w, label_h))

    ET.indent(mxfile, space="    ")
    return mxfile, {"page": (page_w, page_h), "boxes": boxes, "content": content}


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

    if images != 1 + len(GRID):
        raise ValueError(f"内嵌图像数量为{images}，应为{1 + len(GRID)}")
    if labels != [OVERVIEW[2]] + [g[2] for g in GRID]:
        raise ValueError(f"面板编号不符：{labels}")

    a = boxes["img-a"]
    b, c, d = (boxes[f"img-{g[0]}"] for g in GRID)

    # 主图与网格等高、顶对齐；三格等宽、右缘对齐
    if abs(a[1] - b[1]) > PX_TOL:
        raise ValueError("主图与网格首格未顶对齐")
    if abs(a[3] - (d[1] + d[3] - b[1])) > PX_TOL:
        raise ValueError("主图高与网格总高不符，两侧不等高")
    for box in (b, c, d):
        if abs(box[2] - b[2]) > PX_TOL:
            raise ValueError("网格三格宽度不等")
    if not (abs(b[0] - c[0]) <= PX_TOL and abs(c[0] - d[0]) <= PX_TOL):
        raise ValueError("网格三格左缘未对齐")
    if abs(b[0] - (a[0] + a[2]) - to_px(GROUP_COL_GAP)) > PX_TOL:
        raise ValueError("主图与网格之间的列间距与设定不符")
    if abs(c[1] - (b[1] + b[3]) - to_px(GRID_ROW_GAP)) > PX_TOL:
        raise ValueError("网格一二行之间的间距与设定不符")
    if abs(d[1] - (c[1] + c[3]) - to_px(GRID_ROW_GAP)) > PX_TOL:
        raise ValueError("网格二三行之间的间距与设定不符")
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
    content_w, content_h = geo["content"]
    boxes = {b["key"]: b for b in geo["boxes"]}

    print(f"[OK] {OUT.name}")
    print(f"[版式] 左主图加右侧三行网格；内嵌图像 {images} 张，"
          f"编号 {' '.join(labels)}")
    for key in ("a", "b", "c", "d"):
        bx = boxes[key]
        print(f"       ({key})  原生与放置同尺寸 {bx['w']:6.2f} x {bx['h']:6.2f} 毫米，"
              f"比例 {bx['w'] / bx['h']:.4f}，"
              f"位置 ({bx['x']:6.2f}, {bx['y']:6.2f})")
    ov_h = boxes["a"]["h"]
    grid_h = (boxes["d"]["y"] + boxes["d"]["h"]) - boxes["b"]["y"]
    print(f"[等高] 主图 {ov_h:.2f} 与网格总高 {grid_h:.2f} 毫米，"
          f"差 {abs(ov_h - grid_h):.4f}")
    print(f"[间距] 列间距 {GROUP_COL_GAP:.2f} 毫米，行间距 {GRID_ROW_GAP:.2f} 毫米，"
          f"外缘 {OUTER_MM:.2f} 毫米")
    print(f"[编号] 写在各面板上方 {LABEL_BAND_MM:.1f} 毫米高的带内，不压图内内容；"
          f"三幅依赖图的左上角虽无点，但主图左上角有一百多个点")
    print(f"[画布] {page_w / 10:.2f} x {page_h / 10:.2f} 厘米，"
          f"{to_px(page_w):.1f} x {to_px(page_h):.1f} 像素")
    print(f"[导出] 内容外接框 {content_w / 10:.2f} x {content_h / 10:.2f} 厘米")
    print("[编码] 图像写作 data:image/svg+xml, 后直接接 base64")


if __name__ == "__main__":
    main()
