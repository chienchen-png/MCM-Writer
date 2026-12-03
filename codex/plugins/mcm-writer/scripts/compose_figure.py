"""Insert standalone SVGs into an editable multi-panel Draw.io figure."""
import argparse
import base64
import html
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from file_ops import atomic_write, file_lock
from process_ops import configure_stdio
from inspect_svg import inspect_svg
from workspace import load, parent_project, resolve_resource

LAYOUTS = Path(__file__).resolve().parents[1] / "assets/layouts"


def encoded_svg(path):
    data = path.read_bytes()
    node = ET.fromstring(data)
    if node.tag.split("}")[-1] != "svg":
        raise ValueError(f"需要 SVG: {path}")
    box = [float(x) for x in re.split(r"[,\s]+", node.get("viewBox", "").strip()) if x]
    if len(box) != 4 or not all(map(math.isfinite, box)) or min(box[2:]) <= 0:
        raise ValueError(f"缺少有效 viewBox: {path}")
    for el in node.iter():
        for k, v in el.attrib.items():
            if k.split("}")[-1] == "href" and not v.startswith(("#", "data:")):
                raise ValueError(f"SVG 含外部依赖 {v}，请先嵌入")
    external = [issue for issue in inspect_svg(path) if "外部" in issue]
    if external:
        raise ValueError("\n".join(external))
    return "data:image/svg+xml," + base64.b64encode(data).decode("ascii")


def compose(out, layout, panels, template=None, project=None):
    with file_lock(out):
        compose_locked(out, layout, panels, template, project)


def compose_locked(out, layout, panels, template, project):
    existing = out.exists()
    root = project.resolve() if project else parent_project(out.resolve().parent)
    if not template:
        template = resolve_resource(root, load(root), f"layouts/{layout}.drawio") if root else LAYOUTS / (layout + ".drawio")
    tree = ET.parse(out if existing else template)
    if len(tree.findall("diagram")) != 1:
        raise ValueError("组图需要单页、未压缩的 Draw.io 文件")
    cells = list(tree.iter("mxCell"))
    nodes = {c.get("id"): c for c in cells}
    if len(nodes) != len(cells):
        raise ValueError("组图有重复的图元 ID")
    slots = {k[6:] for k in nodes if k and k.startswith("panel-")}
    supplied = [key for key, _, _ in panels]
    if not slots or len(set(supplied)) != len(supplied) or not set(supplied) <= slots:
        raise ValueError("面板 ID 不匹配；按版式中的 panel-a、panel-b 等 ID 更新")
    if not existing and set(supplied) != slots:
        raise ValueError("新组图需要填写所有面板")
    for key, filename, caption in panels:
        cell = nodes["panel-" + key]
        styles = [s for s in cell.get("style", "").split(";") if s and not s.startswith(("image=", "imageAspect="))]
        styles.extend(["imageAspect=1", "image=" + encoded_svg(Path(filename))])
        cell.set("style", ";".join(styles) + ";")
        label = nodes["caption-" + key]
        label.set("value", '<font style="font-size: 16px;">(' + key + ") " + html.escape(caption) + "</font>")
    atomic_write(out, ET.tostring(tree.getroot(), encoding="utf-8", xml_declaration=True))


if __name__ == "__main__":
    configure_stdio()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--layout", choices=tuple(path.stem for path in sorted(LAYOUTS.glob("*.drawio"))), default="main-side")
    p.add_argument("--template", type=Path, help="使用自行调整过的单页版式文件")
    p.add_argument("--project", type=Path, help="比赛根目录；按项目覆盖优先选择版式")
    p.add_argument("--panel", action="append", nargs=3, required=True, metavar=("ID", "SVG", "短标题"))
    args = p.parse_args()
    try:
        compose(args.output, args.layout, args.panel, args.template, args.project)
    except (ValueError, OSError, ET.ParseError) as exc:
        p.exit(1, str(exc) + "\n")
