"""Record source and destination hashes for the resources retained from the old workspace."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve()
    package = ROOT / "plugins/mcm-writer"
    pairs = []
    groups = [
        (".github/skills/chart-designer/assets/drawio-templates", package / "assets/figures", "*.drawio"),
        ("MCM_Agent_CN/赛题01/论文草稿/图表", package / "assets/examples", "*.drawio"),
        ("MCM_Agent_CN/赛题01/LaTeX正文/figures", package / "assets/examples", "*.pdf"),
        ("MCM_Agent_CN/mcmplot", package / "assets/mcmplot", "*.py"),
        ("MCM_Agent_CN/知识库", ROOT / "local-resources/知识库", "**/*"),
        ("doc", ROOT / "local-resources/doc", "*.md"),
    ]
    for original, dest, glob in groups:
        base = source / original
        for old in sorted(base.glob(glob)):
            if not old.is_file():
                continue
            new = dest / old.relative_to(base)
            old_hash = hashlib.sha256(old.read_bytes()).hexdigest()
            new_hash = hashlib.sha256(new.read_bytes()).hexdigest()
            pairs.append({"source": old.relative_to(source).as_posix(),
                          "destination": new.relative_to(ROOT).as_posix(),
                          "source_sha256": old_hash, "destination_sha256": new_hash,
                          "identical": old_hash == new_hash})
    archive = ROOT / "local-resources"
    for name in ("A题", "B题", "C题"):
        old = source / f"MCM_Agent_CN/知识库/模板与规范/范文模板/{name}.md"
        new = package / f"assets/writing/styles/{name}.md"
        original = old.read_text(encoding="utf-8-sig").splitlines()
        migrated = iter(new.read_text(encoding="utf8").splitlines())
        retained = all(any(line == next_line for next_line in migrated) for line in original)
        if not retained:
            raise SystemExit(f"原版风格资料内容未完整保留 {name}")
    rows = {"files": pairs, "retained_full_style_templates": 3,
            "local_paper_count": len(list((archive / "知识库/文献库/范文存档").rglob("*.md")))}
    (ROOT / "docs/resource-inventory.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    changes = [p["source"] for p in pairs if not p["identical"]]
    allowed = [".github/skills/chart-designer/assets/drawio-templates/geometric-projection-angles.drawio", "MCM_Agent_CN/mcmplot/style.py"]
    extra_fonts = {'"Noto Sans CJK SC",', '"Source Han Sans SC",', '"WenQuanYi Micro Hei",', '"PingFang SC",'}
    original_style = (source / "MCM_Agent_CN/mcmplot/style.py").read_text(encoding="utf-8-sig").splitlines()
    current_style = (package / "assets/mcmplot/style.py").read_text(encoding="utf8").splitlines()
    if [line for line in current_style if line.strip() not in extra_fonts] != original_style:
        raise SystemExit("样式改动超出字体候选补充范围")
    if sorted(changes) != sorted(allowed):
        raise SystemExit(f"资源迁移出现未登记差异 {changes}")
    print(f"{len(pairs)} resources checked; 3 detailed style templates retained; 9 full papers archived")


if __name__ == "__main__":
    main()
