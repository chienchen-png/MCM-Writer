"""Build neutral multi-panel Draw.io canvases with explicit, non-overlapping slots."""
import base64
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "plugins/mcm-writer/assets/layouts"


def build(name, boxes, page_height):
    root = ET.Element("mxfile", host="app.diagrams.net")
    diagram = ET.SubElement(root, "diagram", id=name, name=name)
    model = ET.SubElement(diagram, "mxGraphModel", grid="0", page="1", pageWidth="1100", pageHeight=str(page_height), background="#ffffff", math="1")
    cells = ET.SubElement(model, "root")
    ET.SubElement(cells, "mxCell", id="0")
    ET.SubElement(cells, "mxCell", id="1", parent="0")
    svg = base64.b64encode(b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 240"><rect width="400" height="240" fill="#f2f4f5"/></svg>').decode("ascii")
    for index, (x, y, width, height) in enumerate(boxes):
        key = chr(97+index)
        image = ET.SubElement(cells, "mxCell", id="panel-"+key, parent="1", vertex="1",
                              style="shape=image;imageAspect=1;image=data:image/svg+xml,"+svg+";")
        ET.SubElement(image, "mxGeometry", {"x": str(x), "y": str(y), "width": str(width), "height": str(height), "as": "geometry"})
        caption = ET.SubElement(cells, "mxCell", id="caption-"+key, parent="1", vertex="1", value=f"({key}) 短标题",
                                style="text;html=1;align=center;verticalAlign=middle;fontFamily=Microsoft YaHei;fontSize=16;strokeColor=none;fillColor=none;")
        ET.SubElement(caption, "mxGeometry", {"x": str(x), "y": str(y+height+8), "width": str(width), "height": "28", "as": "geometry"})
    OUT.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(OUT / (name+".drawio"), encoding="utf-8", xml_declaration=True)


def main():
    definitions = {
        "triple": ([(30+i*355, 25, 330, 245) for i in range(3)], 330),
        "grid-2x2": ([(30+(i % 2)*540, 25+(i//2)*355, 500, 295) for i in range(4)], 750),
        "top-two-bottom": ([(30, 25, 500, 295), (570, 25, 500, 295), (30, 390, 1040, 320)], 775),
        "main-three": ([(30, 25, 570, 810), (640, 25, 430, 220), (640, 320, 430, 220), (640, 615, 430, 220)], 900),
        "vertical": ([(30, 25, 1040, 320), (30, 420, 1040, 320)], 805),
        "grid-2x3": ([(30+(i % 3)*355, 25+(i//3)*305, 330, 245) for i in range(6)], 650),
        "main-grid": ([(30, 25, 390, 800)] + [(455+(i % 2)*320, 25+(i//2)*275, 295, 220) for i in range(6)], 890),
    }
    for name, (boxes, page_height) in definitions.items():
        build(name, boxes, page_height)
    links = [f"- [{path.stem}]({path.name})" for path in sorted(OUT.glob("*.drawio"))]
    (OUT / "index.md").write_text("# 组图版式\n\nPython 原生组图与 Draw.io 组装使用同名版式。各画布的 panel-a、caption-a 等 ID 用于定点更新。SVG 保持原比例，短标题独立编辑。\n\n![实际插图版式](overview.png)\n\nmain-three 与 main-grid 的主槽位适合竖长归因图，横版物理场优先选 main-side 或并列版式。按原图比例选择槽位，避免把横图塞进纵长主栏造成过多留白。\n\n" + "\n".join(links) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
