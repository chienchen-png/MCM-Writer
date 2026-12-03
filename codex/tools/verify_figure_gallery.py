"""Render all composition layouts and assemble actual-resource contact sheets."""
import argparse
import hashlib
import json
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image

from build_plot_gallery import sheet
from render_masters import render

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "plugins/mcm-writer"
ASSETS = PACKAGE / "assets"
sys.path.insert(0, str(PACKAGE / "scripts"))
from compose_figure import compose
from plot_demo import demo_spec
from plot_data import render as render_plot


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--viewer", required=True, type=Path)
    args = parser.parse_args()
    source = ASSETS / "plots/generated"
    source_files = sorted(source.glob("*.svg"))
    before = {path: digest(path) for path in source_files}
    checks = []
    previews = ASSETS / "layouts/previews"
    previews.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        work = Path(temp)
        portrait = demo_spec("D6.1")
        portrait["options"].update({"width_mm": 95, "height_mm": 170, "preview": False})
        portrait_svg = work / "attribution.svg"
        render_plot(portrait, portrait_svg)
        for template in sorted((ASSETS / "layouts").glob("*.drawio")):
            cells = ET.parse(template).iter("mxCell")
            ids = sorted(cell.get("id")[6:] for cell in cells if cell.get("id", "").startswith("panel-"))
            choices = (("N1", "边界响应"), ("N3", "径向剖面"), ("N4", "误差收敛"),
                       ("N5", "参数扰动"), ("N6", "灵敏度"), ("N7", "计算性能"))
            panels = []
            for index, key in enumerate(ids):
                if index == 0:
                    tall = template.stem in ("main-grid", "main-three")
                    panels.append((key, portrait_svg if tall else source / "N2.svg", "归因总览" if tall else "径向温度场"))
                else:
                    ident, caption = choices[(index-1) % len(choices)]
                    panels.append((key, source / (ident+".svg"), caption))
            output = work / (template.stem + ".drawio")
            compose(output, template.stem, panels)
            render(output, work, args.browser.resolve(), args.viewer.resolve(), previews)
            with Image.open(previews / (template.stem + ".png")) as picture:
                checks.append({"layout": template.stem, "panels": len(ids), "preview_size": list(picture.size)})
            print(template.stem, flush=True)
    if any(digest(path) != value for path, value in before.items()):
        raise ValueError("Composition changed an input SVG")
    groups = ((ASSETS / "logic", "previews", "logic"),
              (ASSETS / "research-examples", "previews", "research"),
              (ASSETS / "layouts", "previews", "layouts"))
    records = []
    for root, folder, kind in groups:
        files = sorted((root / folder).rglob("*.png"))
        if not files:
            raise ValueError("No actual previews for " + kind)
        pictures = [(path.stem, path) for path in files]
        sheet(pictures, root / "overview.png", columns=4 if kind != "layouts" else 3)
        records.append({"kind": kind, "actual_previews": len(files)})
    report = {"renderer": "Chromium with local diagrams.net viewer; SVGs rendered natively",
              "layout_checks": checks, "input_svgs_unchanged": True, "groups": records,
              "visual_review": "Contact sheets and representative full-size panels require visual inspection"}
    (ROOT / "docs/图件渲染检查.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
