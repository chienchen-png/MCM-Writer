"""Check an SVG viewport, external dependencies and specified label text."""
import argparse
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from process_ops import configure_stdio


def inspect_svg(path, expected=()):
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    root = ET.fromstring(path.read_bytes(), parser=parser)
    warnings = []
    values = [float(x) for x in re.split(r"[,\s]+", root.get("viewBox", "").strip()) if x]
    if root.tag.split("}")[-1] != "svg" or len(values) != 4 or not all(map(math.isfinite, values)) or values[2] <= 0 or values[3] <= 0:
        return ["缺少有效 SVG viewBox"]
    visible = "".join(root.itertext())
    for label in expected:
        if label not in visible:
            warnings.append(f"未在 SVG 文本或图形生成注释中找到预期标注 {label}")
    if re.search(r"\\(?:frac|partial|mathrm|begin)\b|\$\$", visible):
        warnings.append("存在原始 TeX 命令，请确认是否已转换为图形或可显示公式")
    def external_css(value):
        return "@import" in value or any(
            not url.strip(" \t\r\n\"'").startswith(("#", "data:"))
            for url in re.findall(r"url\((.*?)\)", value, re.I | re.S)
        )

    def walk(node, transformed=False):
        transformed = transformed or bool(node.get("transform"))
        if node.tag == "{http://www.w3.org/2000/svg}text" and not transformed:
            try:
                x = float(node.get("x", "0").split()[0])
                y = float(node.get("y", "0").split()[0])
                left, top, width, height = values
                if not (left <= x <= left + width and top <= y <= top + height):
                    warnings.append(f"文本锚点超出视口 {''.join(node.itertext()).strip()}")
            except ValueError:
                pass
        for key, value in node.attrib.items():
            if key.split("}")[-1] == "href" and not value.startswith(("#", "data:")):
                warnings.append(f"外部资源依赖 {value}")
            if external_css(value):
                warnings.append("发现外部 CSS 资源依赖")
        if node.tag == "{http://www.w3.org/2000/svg}style" and external_css(node.text or ""):
            warnings.append("发现外部样式或字体依赖")
        for child in node:
            walk(child, transformed)
    walk(root)
    return list(dict.fromkeys(warnings))


if __name__ == "__main__":
    configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    parser.add_argument("--expect", action="append", default=[])
    args = parser.parse_args()
    try:
        issues = inspect_svg(args.svg, args.expect)
        print(json.dumps({"issues": issues, "visual_review": "须结合实际渲染确认字形、裁剪和遮挡"}, ensure_ascii=False, indent=2))
        raise SystemExit(1 if issues else 0)
    except (ValueError, OSError, ET.ParseError) as error:
        parser.exit(1, str(error) + "\n")
