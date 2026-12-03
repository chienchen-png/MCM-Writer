"""Preserve research figure sources and build a machine-readable gallery."""
import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "plugins/mcm-writer/assets"

ENGINES = {
    "D1.6": ("raincloud", "distribution", "observations", 1, 1),
    "D2.4": ("density", "relationship", "observations", 2, 2),
    "D3.1": ("correlation-links", "correlation", "correlation", 2, None),
    "D3.4": ("correlation", "correlation", "correlation", 2, None),
    "D3.5": ("lollipop", "correlation", "correlation-summary", 2, None),
    "D4.1": ("forest", "effects", "intervals", 1, None),
    "D4.3": ("volcano", "screening", "effect-p", 2, 2),
    "D5.4": ("trend", "time", "time-series", 2, None),
    "D6.1": ("shap", "attribution", "shap", 2, None),
    "D6.2": ("importance", "ranking", "importance", 1, None),
    "D6.3": ("shap-heatmap", "attribution", "shap", 2, None),
    "D6.4": ("decomposition", "composition", "decomposition", 2, None),
    "D6.5": ("interaction", "interaction", "interaction", 2, None),
    "D6.6": ("network", "interaction", "interaction", 2, None),
    "D6.7": ("diagnostics", "prediction", "prediction", 2, None),
    "D6.11": ("dependence", "attribution", "shap", 2, None),
    "D6.12": ("radial", "composition", "composition", 1, None),
    "D6.13": ("shap-layered", "attribution", "shap", 2, None),
    "D6.14": ("prediction-series", "prediction", "prediction", 2, None),
    "D6.15": ("fit", "prediction", "prediction", 2, None),
    "D6.16": ("ring", "composition", "composition", 1, None),
    "D8.7": ("shap-grid", "attribution", "shap", 2, None),
    "D8.8": ("shap-three", "attribution", "shap", 2, None),
    "D8.12": ("map-pair", "spatial", "geographic", 2, None),
    "D9.1": ("choropleth", "spatial", "geographic", 1, None),
    "D9.2": ("grid-map", "spatial", "grid-geographic", 1, None),
    "D9.3": ("spatial-points", "spatial", "coordinates", 2, None),
}
NUMERICAL = [
    ("N1", "时序响应与区间带", "trend", "time", "time-series", 2, None),
    ("N2", "时空热图与等值线", "field", "spatiotemporal", "field", 3, 3),
    ("N3", "多时刻剖面对比", "profiles", "profiles", "profiles", 2, None),
    ("N4", "网格收敛与误差阶", "convergence", "convergence", "convergence", 2, None),
    ("N5", "参数扰动响应", "trend", "sensitivity", "perturbation", 2, None),
    ("N6", "灵敏度排序", "sensitivity", "sensitivity", "sensitivity", 1, None),
    ("N7", "算法性能对比", "performance", "performance", "performance", 1, None),
    ("N8", "多目标权衡与已知 Pareto 前沿", "pareto", "optimization", "objectives", 2, 2),
]


def markdown_rows(path, prefix):
    rows = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("| " + prefix):
            rows.append([cell.strip() for cell in next(csv.reader([line], delimiter="|"))][1:-1])
    return rows


def migrate(source):
    refs = source / ".github/skills/research-figures/references"
    plots = ASSETS / "plots"
    records = []

    def copy(src, dest, local=False):
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and dest.read_bytes() != src.read_bytes():
            raise ValueError(f"迁移目标已有不同内容 {dest}")
        shutil.copy2(src, dest)
        records.append({"source": src.relative_to(source).as_posix(),
                        "target": dest.relative_to(ROOT).as_posix(),
                        "scope": "local" if local else "package",
                        "sha256": hashlib.sha256(src.read_bytes()).hexdigest()})

    for path in sorted((refs / "templates/data").glob("*.py")):
        copy(path, plots / "recipes" / path.name)
    for path in sorted((refs / "templates/data/output").iterdir()):
        if path.suffix in (".png", ".svg") and ".probe." not in path.name:
            copy(path, plots / ("previews" if path.suffix == ".png" else "reference-svg") / path.name)
    for name in ("logic", "logic_gray"):
        for path in sorted((refs / "templates" / name).glob("*.drawio")):
            copy(path, ASSETS / "logic" / ("color" if name == "logic" else "gray") / path.name)
    for path in sorted(refs.glob("*.md")):
        copy(path, plots / "source-guides" / path.name)
    tools = source / ".github/tools"
    for name in ("build_logic_templates.py", "drawio_fingerprint.py", "validate_drawio.py", "preview_logic.py"):
        if (tools / name).is_file():
            copy(tools / name, ASSETS / "logic/source-tools" / name)
    cases = source / "论文附件/03_绘图代码与源文件"
    for path in sorted(cases.rglob("*")):
        if path.is_file() and path.suffix.lower() in (".py", ".svg", ".drawio", ".md", ".txt"):
            copy(path, ASSETS / "research-examples" / path.relative_to(cases))
        elif path.is_file() and path.suffix.lower() in (".npz", ".npy", ".csv", ".jsonl"):
            copy(path, ROOT / "local-resources/research-figure-inputs" / path.relative_to(cases), local=True)
    drafts = source / "选题_绿债溢价分解DML/3_论文撰写/绘图文件"
    framework = drafts / "3-1/图3-1_理论框架.drawio"
    if framework.is_file():
        copy(framework, ASSETS / "research-examples/图3-1" / framework.name)
    heatmap = drafts / "5-4/图5-4第二版"
    for path in sorted(heatmap.glob("*")):
        if path.is_file() and path.suffix.lower() in (".py", ".svg", ".drawio"):
            copy(path, ASSETS / "research-examples/图5-4第二版" / path.name)
    for path in sorted((refs / "templates/data/_geo").iterdir()):
        if path.is_file():
            copy(path, ROOT / "local-resources/research-geodata" / path.name, local=True)
    for path in (refs / "templates/data/output").glob("*.probe.*"):
        copy(path, ROOT / "local-resources/research-probes" / path.name, local=True)

    catalog = []
    for row in markdown_rows(refs / "index-data.md", "D"):
        ident, name, scene, purpose, features, requirements, priority, recipe, status = row
        backend = ENGINES.get(ident)
        catalog.append({"id": ident, "name": name, "family": ident.split(".")[0],
                        "scene": scene, "purpose": purpose, "features": features,
                        "data_requirements": requirements, "priority": priority,
                        "source_status": status, "engine": backend[0] if backend else None,
                        "goal": backend[1] if backend else "idea", "structure": backend[2] if backend else "unspecified",
                        "min_numeric": backend[3] if backend else None, "max_numeric": backend[4] if backend else None,
                        "recipe": "recipes/" + recipe if (plots / "recipes" / recipe).is_file() else None,
                        "previews": [p.relative_to(plots).as_posix() for p in sorted((plots / "previews").glob(ident + "_*.png"))],
                        "verification": "pending"})
    for ident, name, engine, goal, structure, minimum, maximum in NUMERICAL:
        catalog.append({"id": ident, "name": name, "family": "N", "scene": "数学建模数值结果",
                        "purpose": name, "features": "参数化输入与统一物理尺寸", "data_requirements": structure,
                        "priority": "高", "source_status": "本版新增", "engine": engine,
                        "goal": goal, "structure": structure, "min_numeric": minimum, "max_numeric": maximum,
                        "recipe": None, "previews": [], "verification": "pending"})
    plots.mkdir(parents=True, exist_ok=True)
    (plots / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    logic = []
    for row in markdown_rows(refs / "index-logic.md", "L"):
        ident, name, skeleton, scene, variant, requirements, priority, _, status = row
        logic.append({"id": ident, "name": name, "skeleton": skeleton, "scene": scene,
                      "data_requirements": requirements, "priority": priority, "source_status": status,
                      "color": [p.relative_to(ASSETS).as_posix() for p in sorted((ASSETS / "logic/color").glob(ident + "_*.drawio"))],
                      "gray": [p.relative_to(ASSETS).as_posix() for p in sorted((ASSETS / "logic/gray").glob(ident + "_*.drawio"))]})
    (ASSETS / "logic/catalog.json").write_text(json.dumps(logic, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    (ROOT / "docs/research-resource-inventory.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(json.dumps({"source_files": len(records), "data_types": len(catalog), "engines": sum(bool(i["engine"]) for i in catalog),
                      "logic_types": len(logic)}, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    migrate(parser.parse_args().source.resolve())
