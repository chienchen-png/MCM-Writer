"""Install from an isolated local marketplace and exercise the cached plugin."""
import argparse
import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/mcm-writer/scripts"))
from process_ops import run_capture


def discover_skills(codex, env, directory):
    server = subprocess.Popen([codex, "app-server"], cwd=directory, env=env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              text=True, encoding="utf8")
    messages = queue.Queue()
    def receive():
        for line in server.stdout:
            messages.put(json.loads(line))
    reader = threading.Thread(target=receive, daemon=True)
    reader.start()
    def request(method, params, request_id):
        payload = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
        server.stdin.write(json.dumps(payload) + "\n")
        server.stdin.flush()
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            item = messages.get(timeout=max(0.01, deadline - time.monotonic()))
            if item.get("id") == request_id:
                if "error" in item:
                    raise RuntimeError(str(item["error"]))
                return item["result"]
        raise RuntimeError("等待 Codex 技能发现超时")
    try:
        request("initialize", {"clientInfo": {"name": "mcm-smoke", "version": "0.1.0"}}, 1)
        server.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "initialized"}) + "\n")
        server.stdin.flush()
        result = request("skills/list", {"cwds": [str(directory)], "forceReload": True}, 2)
        return sorted(skill["name"] for group in result["data"] for skill in group["skills"]
                      if "mcm-writer" in skill.get("path", ""))
    finally:
        server.stdin.close()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)
        reader.join(timeout=1)
        server.stdout.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compile", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--marketplace", help="Install from a GitHub owner/repository instead of the isolated local source")
    args = parser.parse_args()
    codex = shutil.which("codex")
    if not codex:
        raise SystemExit("找不到 Codex CLI")
    report = {"client": "", "install": False, "skills": [], "source_independent": False, "init": False,
              "adopt": False, "compose": False, "compile": "未运行", "desktop": "待客户端实测"}
    with tempfile.TemporaryDirectory(prefix="mcm-test-") as temp:
        stage = Path(temp)
        source = stage / "source"
        if not args.marketplace:
            source.mkdir()
            for name in (".agents", "plugins"):
                shutil.copytree(ROOT / name, source / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        env = {**os.environ, "CODEX_HOME": str(stage / "codex-home"),
               "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
        (stage / "codex-home").mkdir()
        def run(command, json_output=False):
            result = run_capture(list(map(str, command)), env=env, cwd=stage, timeout=180)
            if result.returncode:
                raise RuntimeError(result.stdout[-2000:] + result.stderr[-2000:])
            return json.loads(result.stdout) if json_output else result.stdout.strip()
        report["client"] = run([codex, "--version"])
        report["marketplace"] = args.marketplace or "isolated local source"
        run([codex, "plugin", "marketplace", "add", args.marketplace or source, "--json"], True)
        installed = run([codex, "plugin", "add", "mcm-writer@mcm-tools", "--json"], True)
        package = Path(installed["installedPath"])
        report["install"] = (package / "plugin.json").is_file()
        manifest = json.loads((package / "plugin.json").read_text(encoding="utf8"))
        expected = json.loads((ROOT / "docs/package-files.json").read_text(encoding="utf8"))
        for name, checksum in expected.items():
            path = package / name
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
                raise RuntimeError("安装包与已审发布文件不符 " + name)
        report["verified_package_files"] = len(expected)
        interface = manifest["extensions"]["com.openai"]["interface"]
        report["branding_packaged"] = all((package / interface[key]).is_file() for key in ("logo", "composerIcon")) and (package / "assets/branding/cover.png").is_file()
        if not report["branding_packaged"]:
            raise RuntimeError("缓存包中的封面或图标缺失")
        if not args.marketplace:
            source.rename(stage / "source-moved")
        report["skills"] = discover_skills(codex, env, stage)
        if len(report["skills"]) != 5:
            raise RuntimeError(f"Codex 实际发现的插件技能数量异常 {report['skills']}")
        script = package / "scripts/workspace.py"
        work = stage / "中文 工作区"
        data = run([sys.executable, script, "init", work, "--track", "A"], True)
        project = Path(data["root"])
        report["init"] = project == work / "数学建模"
        report["single_tex_template"] = ((project / "LaTeX正文/main.tex").read_bytes() ==
                                          (package / "assets/latex/main.tex").read_bytes() and
                                          not (package / "assets/competition/main.tex").exists())
        if not report["single_tex_template"]:
            raise RuntimeError("初始化未采用唯一默认 LaTeX 模板")
        report["source_independent"] = (project / "LaTeX正文/chapter/body.tex").is_file()
        environment_command = [sys.executable, script, "doctor", project, "--save"]
        if args.compile:
            environment_command.append("--tex-smoke")
        environment = run(environment_command, True)
        report["environment_checked"] = environment["python"]["status"] == "available"
        report["package_environment"] = environment["plugin_package"]
        if len(environment["plugin_package"]["skills"]) != 5 or not environment["plugin_package"]["default_template"]:
            raise RuntimeError("环境检查未发现缓存包中的五个技能与默认模板")
        report["environment_saved"] = (project / ".mcm/environment.json").is_file()
        report["environment_summary"] = {key: environment[key] for key in ("plugins", "mcp")}
        report["tex_environment"] = {"status": environment["latex"]["status"], "smoke": environment["latex"]["smoke"]}
        material = stage / "队员资料"
        material.mkdir()
        original = material / "results.csv"
        original.write_bytes(b"time,response\r\n0,3\r\n1,2\r\n")
        mapping = stage / "materials.json"
        mapping.write_text(json.dumps({"version": 1, "items": [{"source": "队员资料", "destination": "编程计算结果/导入"}]}), encoding="utf8")
        preview = run([sys.executable, script, "import", project, "--manifest", mapping], True)
        imported = project / "编程计算结果/导入/results.csv"
        report["import_preview_readonly"] = preview["mode"] == "preview" and not imported.exists()
        run([sys.executable, script, "import", project, "--manifest", mapping, "--apply"], True)
        report["material_imported"] = imported.read_bytes() == original.read_bytes()
        repeated = run([sys.executable, script, "import", project, "--manifest", mapping, "--apply"], True)
        report["import_idempotent"] = repeated["files"][0]["status"] == "identical"
        if not all(report[key] for key in ("environment_checked", "environment_saved", "import_preview_readonly", "material_imported", "import_idempotent")):
            raise RuntimeError("环境检查或资料导入未通过缓存包实测")
        for key in ("layouts/main-side.drawio", "latex", "writing/styles/A题.md"):
            run([sys.executable, script, "resource", project, "--key", key])
        old = stage / "已有赛题"
        (old / "建模思路").mkdir(parents=True)
        (old / "建模思路/第三问.md").write_text("# 第三问建模", encoding="utf8")
        adopted = run([sys.executable, script, "adopt", old], True)
        report["adopt"] = adopted["root"] == str(old) and "Q3" in adopted["candidates"]
        inputs = []
        for char in "abc":
            svg = stage / (char + ".svg")
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                           '<circle cx="50" cy="50" r="35" fill="#b8d7e3"/>'
                           '<text x="46" y="54">' + char + '</text></svg>', encoding="utf8")
            inputs.extend(["--panel", char, svg, "示例 " + char])
        figure = project / "论文草稿/图表/组图.drawio"
        run([sys.executable, package / "scripts/compose_figure.py", "--output", figure, *inputs])
        report["compose"] = figure.is_file()
        plot = package / "scripts/plot_data.py"
        report["plot_types"] = len(run([sys.executable, plot, "list"], True))
        report["logic_types"] = len(run([sys.executable, plot, "list", "--kind", "logic"], True))
        if report["plot_types"] != 35 or report["logic_types"] != 10:
            raise RuntimeError("缓存包中的数据图或逻辑图索引不完整")
        catalog = run([sys.executable, plot, "recommend", "--goal", "convergence", "--structure", "convergence", "--numeric", "2"], True)
        report["plot_selection"] = catalog[0]["id"] == "N4"
        csv = project / "编程计算结果/response.csv"
        csv.write_text("time,response\n0,3\n1,2\n2,1\n", encoding="utf8")
        specification = csv.with_suffix(".json")
        specification.write_text(json.dumps({"type": "N1", "data": {"path": "response.csv", "columns": {"x": "time", "y": "response"}},
                                              "options": {"preview": False}}), encoding="utf8")
        supplied = run([sys.executable, plot, "render", "--spec", specification, "--output", project / "论文草稿/图表/时序.svg"], True)
        report["formal_plot"] = supplied["mode"] == "formal" and len(supplied["provenance"]["inputs"]) == 1
        composite = csv.with_name("panels.json")
        panel = {"type": "N1", "data": {"path": "response.csv", "columns": {"x": "time", "y": "response"}},
                 "options": {"x_quantity": "time", "x_unit": "h"}}
        composite.write_text(json.dumps({"layout": "double", "panels": [panel, panel], "options": {"sharex": True, "preview": False}}), encoding="utf8")
        native = run([sys.executable, plot, "render", "--spec", composite, "--output", project / "论文草稿/图表/原生组图.svg"], True)
        report["native_compose"] = native["axes"] == 2
        seven = project / "论文草稿/图表/七面板.drawio"
        slots = []
        for char in "abcdefg":
            slots.extend(["--panel", char, stage / "a.svg", "面板 " + char])
        run([sys.executable, package / "scripts/compose_figure.py", "--layout", "main-grid", "--output", seven, *slots])
        report["seven_panel_compose"] = seven.is_file()
        if not all(report[key] for key in ("plot_selection", "formal_plot", "native_compose", "seven_panel_compose")):
            raise RuntimeError("缓存包绘图或组图实测失败")
        if args.compile:
            pdf = run([sys.executable, package / "scripts/build_tex.py", project / "LaTeX正文/main.tex"])
            if not Path(pdf).is_file():
                raise RuntimeError("编译未产生 PDF")
            aux = Path(pdf).with_suffix(".aux").read_text(encoding="utf8")
            if not all(label in aux for label in ("附录A", "附录B", "eq:example")):
                raise RuntimeError("附录或公式引用编号未按模板产生")
            log = Path(pdf).with_suffix(".log").read_text(encoding="utf8", errors="replace")
            pages = re.search(r"Output written on[\s\S]*?\((\d+) page", log)
            report["compiled_pages"] = int(pages.group(1)) if pages else None
            report["compile"] = "通过"
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf8")
    print(text)


if __name__ == "__main__":
    main()
