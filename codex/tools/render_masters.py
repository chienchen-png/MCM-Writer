"""Render Draw.io masters using a local diagrams.net viewer and Chromium."""
import argparse
import base64
import html
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

ASSETS = Path(__file__).resolve().parents[1] / "plugins/mcm-writer/assets"


def render(path, work, browser, viewer, output):
    page = work / "view.html"
    if path.suffix.lower() == ".svg":
        markup = '<meta charset="utf-8"><style>body{margin:0;background:white}img{max-width:2200px;max-height:1850px}</style><img src="data:image/svg+xml;base64,' + base64.b64encode(path.read_bytes()).decode("ascii") + '">'
    else:
        options = {"xml": path.read_text(encoding="utf-8-sig"), "toolbar": "", "nav": False,
                   "resize": True, "check-visible-state": False, "lightbox": False}
        markup = ('<meta charset="utf-8"><style>body{margin:0;background:white} '
                  '.mxgraph{width:2200px;max-width:none;border:0!important}</style>'
                  '<div class="mxgraph" data-mxgraph="' + html.escape(json.dumps(options), quote=True)
                  + '"></div><script src="' + viewer.as_uri() + '"></script>')
    page.write_text(markup, encoding="utf8")
    shot = work / "frame.png"
    shot.unlink(missing_ok=True)
    subprocess.run([str(browser), "--headless", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                    "--disable-background-networking", "--allow-file-access-from-files",
                    "--user-data-dir=" + str(work / "profile"), "--window-size=2400,2000",
                    "--virtual-time-budget=5000", "--screenshot=" + str(shot), page.as_uri()],
                   timeout=45, check=True, capture_output=True)
    if not shot.is_file():
        raise RuntimeError(f"Browser produced no screenshot for {path.name}; use an installed Chromium headless binary")
    with Image.open(shot) as inp:
        im = inp.convert("RGB")
        bbox = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
        if not bbox or bbox[2]-bbox[0] < 150 or bbox[3]-bbox[1] < 65:
            raise ValueError(f"空预览或尺寸异常 {path.name}")
        if bbox[2] >= im.width-2 or bbox[3] >= im.height-2:
            raise ValueError(f"Preview touches the viewport edge; enlarge the viewport for {path.name}")
        im = im.crop(bbox)
        im.thumbnail((850, 700))
        im.save(output / (path.stem + ".png"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--viewer", required=True, type=Path)
    parser.add_argument("--source", type=Path, default=ASSETS / "figures")
    parser.add_argument("--output-dir", type=Path, default=ASSETS / "previews")
    parser.add_argument("--recursive", action="store_true")
    parser.add_argument("--include-svg", action="store_true")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as stage:
        candidates = args.source.rglob("*") if args.recursive else args.source.iterdir()
        for path in sorted(candidates):
            if path.suffix.lower() not in ((".drawio", ".svg") if args.include_svg else (".drawio",)):
                continue
            output = args.output_dir / path.relative_to(args.source).parent
            output.mkdir(parents=True, exist_ok=True)
            render(path, Path(stage), args.browser.resolve(), args.viewer.resolve(), output)
            print(path.name, flush=True)
