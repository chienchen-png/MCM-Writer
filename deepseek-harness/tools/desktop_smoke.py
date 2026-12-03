"""Exercise a desktop suite in isolation without installing an agent CLI or client."""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "plugins/mcm-writer"
sys.path.insert(0, str(PACKAGE / "scripts"))
from install_desktop import install_suite
from process_ops import configure_stdio, run_capture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compile", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    edition = json.loads((PACKAGE / "mcm-writer.json").read_text(encoding="utf8"))
    expected = json.loads((ROOT / "docs/package-files.json").read_text(encoding="utf8"))
    report = {"version": edition["version"], "platform": edition["platform"], "desktop_session": "not_tested"}
    with tempfile.TemporaryDirectory(prefix="mcm-desktop-") as temp:
        base = Path(temp)
        source = base / "source"
        shutil.copytree(PACKAGE, source, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        project = base / "中文 工作区"
        project.mkdir()
        if edition["platform"] == "codex":
            cached = base / "isolated-package"
            source.rename(cached)
            report["installation"] = "package_only_not_desktop_install"
        else:
            preview = install_suite(source, project)
            if list(project.iterdir()):
                raise RuntimeError("Preview wrote to the workspace")
            installed = install_suite(source, project, apply=True)
            cached = Path(installed["installed_root"])
            report["installation"] = "project_suite_applied"
            report["preview_read_only"] = preview["mode"] == "preview"
            report["repeat_changed"] = install_suite(source, project, apply=True)["changed"]
            source.rename(base / "source-moved")
        for name, checksum in expected.items():
            if hashlib.sha256((cached / name).read_bytes()).hexdigest() != checksum:
                raise RuntimeError("Cached resource differs: " + name)
        report["verified_files"] = len(expected)
        report["entry"] = (cached / "SKILL.md").is_file()
        report["modules"] = sorted(p.parent.name for p in (cached / "modules").glob("*/SKILL.md"))
        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        def run(script, *arguments, structured=True):
            result = run_capture([sys.executable, str(cached / "scripts" / script), *map(str, arguments)],
                                 cwd=project, env=env, timeout=180)
            if result.returncode:
                raise RuntimeError(result.stderr[-1500:])
            return json.loads(result.stdout) if structured else result.stdout
        health = run("workspace.py", "doctor", project)
        report["cli_required"] = health["desktop_client"]["cli_required"]
        report["check_did_not_register_project"] = not (project / ".mcm").exists()
        initialized = run("workspace.py", "init", project, "--track", "A")
        competition = Path(initialized["root"])
        report["single_template"] = (competition / "LaTeX正文/main.tex").read_bytes() == (cached / "assets/latex/main.tex").read_bytes()
        inputs = []
        for char in "abc":
            path = base / (char + ".svg")
            path.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle cx="50" cy="50" r="30"/></svg>', encoding="utf8")
            inputs.extend(["--panel", char, path, "Panel " + char])
        figure = competition / "论文草稿/图表/smoke.drawio"
        run("compose_figure.py", "--layout", "main-side", "--output", figure, *inputs, structured=False)
        report["composition"] = figure.is_file()
        if args.compile:
            run("build_tex.py", competition / "LaTeX正文/main.tex", structured=False)
            report["compile"] = (competition / "LaTeX正文/main.pdf").is_file()
    if not report["entry"] or len(report["modules"]) != 5 or report["cli_required"]:
        raise RuntimeError("Incomplete or CLI-dependent suite")
    body = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(body, encoding="utf8")
    print(body)


if __name__ == "__main__":
    configure_stdio()
    main()
