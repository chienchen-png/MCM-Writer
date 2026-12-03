"""Check the public file boundary, byte inventory and current plugin entrypoints."""
import argparse
import ast
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", "local-resources", "dist", "__pycache__", ".venv"}
SKILLS = {"mcm-project", "mcm-model-review", "mcm-paper", "mcm-figures", "mcm-delivery"}
SECRETS = re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9_-]{30,}|AKIA[A-Z0-9]{16}")


def public_files(root):
    return sorted(path for path in root.rglob("*") if path.is_file()
                  and not any(part in EXCLUDED for part in path.relative_to(root).parts)
                  and path.suffix != ".pyc"
                  and not path.relative_to(root).as_posix().startswith("docs/research-previews/")
                  and path.relative_to(root).as_posix() != "docs/main-side.png")


def check(root):
    root = Path(root).resolve()
    package = root / "plugins/mcm-writer"
    files = public_files(root)
    errors = []
    for name in ("LICENSE", ".gitattributes", "README.md",
                 "plugins/mcm-writer/LICENSE", "plugins/mcm-writer/NOTICE.md"):
        if not (root / name).is_file():
            errors.append("Missing release file: " + name)
    if (root / ".gitattributes").is_file() and "* -text" not in (root / ".gitattributes").read_text(encoding="utf8"):
        errors.append("Git must preserve package bytes")
    hashes = {}
    for path in files:
        relative = path.relative_to(root)
        data = path.read_bytes()
        hashes.setdefault(hashlib.sha256(data).hexdigest(), []).append(relative.as_posix())
        if path.is_symlink():
            errors.append("Public symbolic link: " + str(relative))
        if any(part in {".mcm", ".codex", "node_modules"} or part == ".env" or part.startswith(".env.")
               or part in {"auth.json", "credentials.json", "id_rsa", "id_ed25519"} for part in relative.parts):
            errors.append("Private or generated file: " + str(relative))
        if path.suffix not in {".py", ".json", ".md", ".yml", ".yaml", ".txt", ".tex", ".drawio", ".svg"}:
            continue
        try:
            text = data.decode("utf-8-sig")
            if SECRETS.search(text):
                errors.append("Possible credential: " + str(relative))
            if path.suffix == ".py":
                ast.parse(text, filename=str(relative))
            elif path.suffix == ".json":
                json.loads(text)
        except (UnicodeError, ValueError, SyntaxError) as error:
            errors.append(f"Invalid source {relative}: {type(error).__name__}")
            continue
        archive = "source-guides" in relative.parts or ("research-examples" in relative.parts and path.name != "index.md")
        if path.suffix != ".md" or archive or "superpowers" in relative.parts:
            continue
        prose = re.sub(r"```[^\n]*\n[\s\S]*?```", "", text)
        for match in re.finditer(r'!?\[[^\]]*\]\(([^)]+)\)|(?:src|href)="([^"]+)"', prose):
            link = (match.group(1) or match.group(2)).split(' "')[0].strip("<>")
            if not link or link.startswith(("#", "https:", "http:", "data:", "mailto:")):
                continue
            target = (path.parent / unquote(link.split("#")[0])).resolve()
            if not target.is_relative_to(root) or not target.exists():
                errors.append(f"Missing or external local link {relative}: {link}")
    expected = json.loads((root / "docs/package-files.json").read_text(encoding="utf8"))
    actual = {path.relative_to(package).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in files if path.is_relative_to(package)}
    if expected != actual:
        errors.append("Package differs from reviewed SHA-256 inventory")
    manifest = json.loads((package / "mcm-writer.json").read_text(encoding="utf8"))
    if manifest.get("name") != "mcm-writer" or not re.fullmatch(r"\d+\.\d+\.\d+", manifest.get("version", "")):
        errors.append("Plugin name or release version is invalid")
    if manifest.get("client") != "desktop" or manifest.get("platform") not in {"codex", "workbuddy", "deepseek-harness"}:
        errors.append("Unknown desktop edition")
    if manifest.get("platform") == "codex":
        marketplace = json.loads((root / ".agents/plugins/marketplace.json").read_text(encoding="utf8"))
        plugin = json.loads((package / "plugin.json").read_text(encoding="utf8"))
        if marketplace.get("name") != "mcm-tools" or len(marketplace.get("plugins", [])) != 1:
            errors.append("Marketplace must expose the single mcm-writer plugin")
        elif marketplace["plugins"][0].get("source") != {"source": "local", "path": "./plugins/mcm-writer"}:
            errors.append("Marketplace does not point to the bundled plugin")
        if plugin.get("version") != manifest["version"] or plugin.get("extensions", {}).get("com.openai", {}).get("onboardingSkill") != "./skills/mcm-writer/SKILL.md":
            errors.append("Codex must start the unified entry at the current edition version")
        if {p.parent.name for p in (package / "skills").glob("*/SKILL.md")} != {"mcm-writer"}:
            errors.append("Codex must expose one unified skill")
    elif (package / "plugin.json").exists() or (root / ".agents/plugins/marketplace.json").exists():
        errors.append("Non-Codex desktop edition contains a Codex installation entry")
    if {path.parent.name for path in (package / "modules").glob("*/SKILL.md")} != SKILLS:
        errors.append("The five internal modules are incomplete")
    if not (package / "SKILL.md").is_file() or not (package / "references/协作路由.md").is_file():
        errors.append("Unified entry or handoff contract is missing")
    if (root / "LICENSE").read_bytes() != (package / "LICENSE").read_bytes():
        errors.append("Repository and plugin licenses differ")
    readme = (root / "README.md").read_text(encoding="utf8")
    if "chienchen-png/MCM-Writer-Prompt-Agent" in readme or "chienchen-png/MCM-Writer-Agent-CN" in readme:
        errors.append("README uses a retired installation URL")
    if "https://github.com/chienchen-png/MCM-Writer" not in readme:
        errors.append("README is missing the current repository URL")
    duplicates = [paths for paths in hashes.values() if len(paths) > 1]
    for paths in duplicates:
        legal = all(Path(path).name == "LICENSE" for path in paths)
        neutral = all("L5.2_时间线对照" in path and "/logic/" in path for path in paths)
        shared_case = (len(paths) == 2
                       and len({Path(path).name for path in paths}) == 1
                       and Path(paths[0]).stem in {"b_依赖_期限", "c_依赖_发行规模", "d_依赖_发行年份"}
                       and {Path(path).parent.as_posix() for path in paths} in (
                           {"plugins/mcm-writer/assets/research-examples/图5-4",
                            "plugins/mcm-writer/assets/research-examples/图5-4第二版"},
                           {"plugins/mcm-writer/assets/research-examples/previews/图5-4",
                            "plugins/mcm-writer/assets/research-examples/previews/图5-4第二版"}))
        if not legal and not neutral and not shared_case:
            errors.append("Unclassified duplicate: " + ", ".join(paths))
    return {"passed": not errors, "public_files": len(files), "package_files": len(actual),
            "version": manifest["version"], "duplicate_groups": duplicates, "errors": errors}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    report = check(args.root)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report["passed"] else 1)
