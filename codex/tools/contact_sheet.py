"""Build a numbered contact sheet of the real template previews."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "plugins/mcm-writer/assets"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--examples", action="store_true")
    args = parser.parse_args()
    names = [file.stem for file in sorted((ROOT / "figures").glob("*.drawio"))]
    if args.examples:
        names = sorted(file.stem for file in (ROOT / "previews").glob("fig*.png"))
    width, height = 420, 280
    canvas = Image.new("RGB", (width * 4, height * ((len(names) + 3)//4)), "#e6e9eb")
    draw = ImageDraw.Draw(canvas)
    for i, name in enumerate(names):
        x, y = (i % 4)*width, (i//4)*height
        with Image.open(ROOT / "previews" / (name + ".png")) as image:
            image.thumbnail((width-16, height-38))
            canvas.paste(image, (x+(width-image.width)//2, y+8))
        draw.text((x+8, y+height-24), f"{i+1:02d} {name[:45]}", fill="#111111")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(args.output)


if __name__ == "__main__":
    main()
