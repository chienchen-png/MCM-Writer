"""Rebuild the two neutral layouts and thumbnails from the bundled competition figures."""
import base64
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "plugins/mcm-writer/assets"


def main():
    import fitz
    entries = []
    previews = ASSETS / "previews"
    previews.mkdir(exist_ok=True)
    (ASSETS / "layouts").mkdir(exist_ok=True)
    for path in sorted((ASSETS / "examples").glob("*.drawio")):
        num, name = path.stem[1:].split("_", 1)
        pdf = path.with_name("fig" + num + ".pdf")
        with fitz.open(pdf) as doc:
            page = doc[0]
            pix = page.get_pixmap(matrix=fitz.Matrix(820 / page.rect.width, 820 / page.rect.width), alpha=False)
            pix.save(previews / f"fig{num}.png")
        entries.append(f"| 图{num} {name} | [可编辑原件](examples/{path.name}) | [论文版](examples/{pdf.name}) | [预览](previews/fig{num}.png) |")
        if num not in ("4-2", "6-1"):
            continue
        tree = ET.parse(path)
        diagram = tree.find("diagram")
        layout = "double" if num == "4-2" else "main-side"
        diagram.set("name", layout)
        images = [el for el in diagram.iter("mxCell") if "shape=image" in el.get("style", "")]
        labels = [el for el in diagram.iter("mxCell") if el.get("style", "").startswith("text;")]
        if len(images) != len(labels) or len(images) not in (2, 3):
            raise ValueError(path)
        for k, (cell, label) in enumerate(zip(images, labels)):
            char = chr(97+k)
            svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 240"><rect width="400" height="240" fill="#f2f4f5"/></svg>'
            uri = "image=data:image/svg+xml," + base64.b64encode(svg.encode()).decode()
            cell.set("style", re.sub(r"image=data:[^;]*", uri, cell.get("style")))
            cell.set("id", "panel-" + char)
            label.set("id", "caption-" + char)
            label.set("value", f'<font style="font-size: 16px;">({char}) 短标题</font>')
            cell.set("style", cell.get("style").replace("imageAspect=0", "imageAspect=1"))
            if layout == "main-side":
                boxes = ((30, 20, 550, 548), (620, 20, 450, 240), (620, 322, 450, 240))
                caption_boxes = ((30, 580, 550, 28), (620, 270, 450, 28), (620, 580, 450, 28))
                for el, box in ((cell, boxes[k]), (label, caption_boxes[k])):
                    for attr, value in zip(("x", "y", "width", "height"), box):
                        el.find("mxGeometry").set(attr, str(value))
        tree.write(ASSETS / "layouts" / (layout + ".drawio"), encoding="utf-8", xml_declaration=True)
    lines = ["# 图库", "", "先按图意选母版，再按论文版心选版式。项目资源中同名素材优先。", "",
             "[数据分析图与变量索引](plots/gallery.md) · [逻辑图彩色与灰度母版](logic/gallery.md) · [全部组图版式](layouts/index.md) · [科研论文案例](research-examples/index.md)", "",
             "## 科学示意图", "", "| 母版 | 预览 | 使用提示 |", "|---|---|---|"]
    cautions = {
        "free-body-and-moment": "按研究对象重排力的作用点与标签",
        "geometric-projection-angles": "按本题向量与投影面核实角度",
        "spatial-cone-section": "历史空间草图；精确截面优先使用参数化几何主体",
        "spatial-trajectory-effective-zone": "历史空间草图；复核统一投影与目标位置",
    }
    for path in sorted((ASSETS / "figures").glob("*.drawio")):
        title = ET.parse(path).find("diagram").get("name")
        prev = previews / (path.stem + ".png")
        link = f"[预览](previews/{prev.name})" if prev.exists() else "待渲染"
        note = cautions.get(path.stem, "替换本题元素后核对符号与连接")
        lines.append(f"| [{title}](figures/{path.name}) | {link} | {note} |")
    lines += ["", "适用条件与可替换元素见[选型指南](../references/图形选型.md)。", "",
              "## 组图版式", "", "[全部版式](layouts/index.md) · [双栏](layouts/double.drawio) · [左主右双辅](layouts/main-side.drawio)", "",
              "## 本队论文实图", "", "| 图件 | Draw.io | 矢量 PDF | PNG |", "|---|---|---|---|", *entries]
    (ASSETS / "gallery.md").write_text("\n".join(lines) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
