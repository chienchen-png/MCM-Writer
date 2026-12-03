"""Render every parameterized plot and build progressive-disclosure figure indexes."""
import argparse
import ast
import json
import shutil
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "plugins/mcm-writer"
ASSETS = PACKAGE / "assets"
sys.path.insert(0, str(PACKAGE / "scripts"))
from plot_catalog import PLOTS, load_catalog
from plot_demo import demo_spec
from plot_data import render
from plot_inputs import read_spec

CONTRACTS = {
    "raincloud": "value[n], optional group[n]",
    "density": "x[n], y[n]",
    "correlation": "matrix[p,p] symmetric in [-1,1], labels[p]",
    "correlation-links": "matrix[p,p], labels[p], optional links[{source,target,weight}]",
    "lollipop": "value[p], labels[p]",
    "forest": "estimate[p], lower[p], upper[p], labels[p]; required options.interval_kind",
    "volcano": "effect[n], p[n] in (0,1]; required options.effect_threshold, p_threshold, p_kind; adjusted p also requires adjustment_method",
    "trend": "x[n], y[n], optional group[n], lower[n], upper[n]; D5.4 requires options.event",
    "profiles": "x[n], y[n], group[n]",
    "convergence": "positive x[n], positive y[n], optional group[n]",
    "importance": "value[p], labels[p]",
    "sensitivity": "value[p], labels[p]",
    "performance": "value[p], labels[p]",
    "shap": "shap_values[n,p], feature_values[n,p], labels[p]",
    "shap-layered": "shap_values[n,p], feature_values[n,p], labels[p]",
    "shap-grid": "shap_values[n,p], feature_values[n,p], labels[p]",
    "shap-three": "shap_values[n,p], feature_values[n,p], labels[p]",
    "dependence": "shap_values[n,p], feature_values[n,p], labels[p]; LOWESS optional",
    "shap-heatmap": "shap_values[n,p], feature_values[n,p], model_output[n], labels[p]",
    "decomposition": "main[p], interaction[p], labels[p]",
    "interaction": "matrix[p,p] symmetric, labels[p]",
    "network": "matrix[p,p] symmetric, labels[p]; declare edge_threshold",
    "fit": "actual[n], predicted[n]",
    "diagnostics": "actual[n], predicted[n], optional group[n]",
    "prediction-series": "actual[n], predicted[n], optional x[n], group[n]",
    "radial": "nonnegative value[p] with positive total, labels[p]",
    "ring": "nonnegative value[p], labels[p], optional color[p]; shares explicitly normalized",
    "field": "monotonic x[nx], monotonic y[ny], z[ny,nx]",
    "pareto": "x[n], y[n], optional provided is_pareto[n]",
    "choropleth": "geo_id[p], value[p], authorized GeoJSON via geojson path or values.geojson",
    "map-pair": "geo_id[p], value[p], value_b[p], authorized GeoJSON",
    "grid-map": "x[p], y[p], value[p], labels[p]; supplied geographic grid positions",
    "spatial-points": "longitude[n], latitude[n], optional value[n], explicit projection",
}


def sheet(files, output, columns=4):
    from matplotlib.font_manager import FontProperties, findfont, fontManager
    candidates = ("Microsoft YaHei", "Noto Sans CJK SC", "Source Han Sans SC", "WenQuanYi Micro Hei", "DejaVu Sans")
    available = {entry.name for entry in fontManager.ttflist}
    selected = next(name for name in candidates if name in available)
    font = ImageFont.truetype(findfont(FontProperties(family=selected)), 13)
    width, height = 390, 280
    image = Image.new("RGB", (columns*width, ((len(files)+columns-1)//columns)*height), "#EDF0F1")
    draw = ImageDraw.Draw(image)
    for index, (label, path) in enumerate(files):
        left, top = (index % columns)*width, (index//columns)*height
        with Image.open(path) as source:
            thumb = ImageOps.contain(source.convert("RGB"), (width-18, height-38))
            image.paste(thumb, (left+(width-thumb.width)//2, top+8))
        remaining = label
        for line in range(2):
            fitted = remaining
            while fitted and draw.textlength(fitted, font=font) > width-20:
                fitted = fitted[:-1]
            draw.text((left+10, top+height-31+line*15), fitted, fill="#333333", font=font)
            remaining = remaining[len(fitted):]
            if not remaining:
                break
    image.save(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-inputs", action="store_true")
    parser.add_argument("--indexes-only", action="store_true", help="Refresh indexes from existing generated assets and validation metadata")
    args = parser.parse_args()
    items = load_catalog()
    generated, examples = PLOTS / "generated", PLOTS / "examples"
    generated.mkdir(exist_ok=True)
    examples.mkdir(exist_ok=True)
    checks = []
    pictures = []
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        for item in items:
            if not item["engine"]:
                continue
            ident = item["id"]
            if args.indexes_only:
                report = json.loads((generated / (ident+".metadata.json")).read_text(encoding="utf8"))
                checks.append({"id": ident, "demo": True, "formal_input_fixtures": item["verification"]["formal_input_fixtures"], "warnings": report["warnings"]})
                pictures.append((ident+" "+item["engine"], generated / (ident+".png")))
                continue
            spec = demo_spec(ident)
            output = stage / (ident+".svg")
            report = render(spec, output)
            for suffix in (".svg", ".png", ".metadata.json"):
                shutil.copy2(output.with_suffix(suffix), generated / (ident+suffix))
            example = {key: value for key, value in spec.items() if key != "provenance"}
            (examples / (ident+".json")).write_text(json.dumps(example, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
            item["parameterized_preview"] = "generated/"+ident+".png"
            item["example"] = "examples/"+ident+".json"
            item["input_contract"] = CONTRACTS[item["engine"]]
            item["implementation"] = "parameterized renderer; original recipe preserved independently"
            verified = []
            if args.verify_inputs:
                for seed, count in ((7, 32), (11, 49)):
                    supplied = demo_spec(ident, seed, count)
                    supplied["options"]["preview"] = False
                    testfile = stage / "external-input.json"
                    testfile.write_text(json.dumps({key: value for key, value in supplied.items() if key not in ("mode", "provenance")}), encoding="utf8")
                    outcome = render(read_spec(testfile), stage / f"{ident}-formal-{seed}.svg")
                    verified.append(outcome["data_sha256"])
                if len(set(verified)) != 2:
                    raise ValueError("External fixtures did not differ for " + ident)
            item["verification"] = {"demo": "passed", "formal_input_fixtures": len(verified)}
            checks.append({"id": ident, "demo": True, "formal_input_fixtures": len(verified), "warnings": report["warnings"]})
            pictures.append((ident+" "+item["engine"], generated / (ident+".png")))
            print(ident, flush=True)
        for path in (PLOTS / "recipes").glob("*.py"):
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=path.name)
    (PLOTS / "catalog.json").write_text(json.dumps(items, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    sheet(pictures, PLOTS / "overview.png")
    lines = ["# 数据分析图库", "", "35 类参数化入口，含 8 类数值建模图。来源索引的 30 个待复现条目保留为思路参考，不作为可执行模板。", "",
             "先按论证目标、变量类型与数量、数据结构检索；再用下表输入合同核对字段。参数化预览由本版实际运行生成并标记合成演示，原配方与来源预览独立保留。两者不保证所有装饰与变体相同。", "",
             "[选型规则](../../references/数据图选型.md) · [输入与字段](schemas/input-contract.md) · [组图](../../references/科研组图.md)", "",
             "![参数化图型运行总览](overview.png)", "", "| ID | 图型 | 目标 / 数据结构 | 数值变量数 | 参数化示例 | 原配方与变体 |", "|---|---|---|---|---|---|"]
    for item in items:
        if not item["engine"]:
            continue
        variable_count = str(item["min_numeric"]) if item["min_numeric"] == item["max_numeric"] else str(item["min_numeric"])+"+"
        links = ([f"[源码]({item['recipe']})"] if item.get("recipe") else []) + [f"[来源预览{i+1}]({path})" for i, path in enumerate(item["previews"])]
        lines.append(f"| {item['id']} | {item['name']} | {item['goal']} / {item['structure']} | {variable_count} | [预览]({item['parameterized_preview']}) · [配置]({item['example']}) | {' · '.join(links)} |")
    lines += ["", "## 保留的待扩展图型", "", "以下仅为选型思路。它们尚无本版生成入口。", "", "| ID | 图型 | 所需数据 |", "|---|---|---|"]
    for item in items:
        if not item["engine"]:
            lines.append(f"| {item['id']} | {item['name']} | {item['data_requirements']} |")
    (PLOTS / "gallery.md").write_text("\n".join(lines)+"\n", encoding="utf8")
    logic = json.loads((ASSETS / "logic/catalog.json").read_text(encoding="utf8"))
    lines = ["# 逻辑图母版", "", "10 类逻辑骨架，12 份彩色母版及 12 份同构灰度母版。先读骨架与适用关系，再选择具体变体。", "", "![母版实际渲染](overview.png)", "",
             "| ID | 图型与骨架 | 可编辑变体 |", "|---|---|---|"]
    for item in logic:
        links = []
        for mode in ("color", "gray"):
            for index, path in enumerate(item[mode]):
                relative = Path(path).relative_to("logic").as_posix()
                preview = f"previews/{mode}/{Path(path).stem}.png"
                links.append(f"[{mode}-{index+1}]({relative})" + (f" [预览]({preview})" if (ASSETS / "logic" / preview).is_file() else ""))
        lines.append(f"| {item['id']} | {item['name']}。{item['skeleton']} | {' · '.join(links)} |")
    (ASSETS / "logic/gallery.md").write_text("\n".join(lines)+"\n", encoding="utf8")
    case_root = ASSETS / "research-examples"
    lines = ["# 科研论文案例", "", "保留来源论文的成图与绘制/拼装源码，作为构图与论述参考。源码可能需要原研究结果表；可迁移的数据入口见数据图库。此目录不含原始研究样本或模型缓存。", "", "![来源成图实际预览](overview.png)", ""]
    for folder in sorted(case_root.iterdir()):
        if not folder.is_dir() or folder.name == "previews":
            continue
        lines += ["## "+folder.name, ""]
        for path in sorted(folder.iterdir()):
            if path.is_file():
                lines.append(f"- [{path.name}]({folder.name}/{path.name})")
                preview = case_root / "previews" / folder.name / (path.stem+".png")
                if preview.is_file():
                    lines.append(f"  [实际预览]({preview.relative_to(case_root).as_posix()})")
        lines.append("")
    (case_root / "index.md").write_text("\n".join(lines)+"\n", encoding="utf8")
    report = {"parameterized_types": len(checks), "formal_input_renders": sum(row["formal_input_fixtures"] for row in checks),
              "legacy_python_sources": len(list((PLOTS / "recipes").glob("*.py"))),
              "logic_color_masters": sum(len(item["color"]) for item in logic),
              "logic_gray_masters": sum(len(item["gray"]) for item in logic), "checks": checks}
    (ROOT / "docs/数据图库验收.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
