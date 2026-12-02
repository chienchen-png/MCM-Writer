"""Read-only environment checks for the project skill; optional probes are explicit."""
import importlib.metadata
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from process_ops import run_capture

PACKAGE = Path(__file__).resolve().parents[1]
DEPENDENCIES = {
    "figures": {"numpy": "1.24", "matplotlib": "3.7", "scipy": "1.10", "networkx": "3.1", "statsmodels": "0.14"},
    "spatial": {"geopandas": "0.14", "pyproj": "3.5"},
    "style": {"SciencePlots": "2.0"}, "mcp": {"mcp": "2.3"},
}


def command_check(name, args=None, cwd=None, timeout=10):
    executable = shutil.which(name)
    if not executable:
        return {"status": "missing"}
    try:
        result = run_capture([executable, *(args or ["--version"])], cwd=cwd, timeout=timeout,
                             env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
        if result.returncode:
            return {"status": "failed", "exit_code": result.returncode}
        lines = (result.stdout or result.stderr).strip().splitlines()
        return {"status": "available", "path": executable, "version": lines[0][:180] if lines else ""}
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    except OSError:
        return {"status": "failed"}


def python_packages():
    result = {}
    for group, packages in DEPENDENCIES.items():
        rows = []
        for name, minimum in packages.items():
            module = "scienceplots" if name == "SciencePlots" else name
            row = {"name": name, "minimum": minimum, "status": "missing"}
            try:
                version = importlib.metadata.version(name)
                row["version"] = version
                if importlib.util.find_spec(module):
                    numbers = re.match(r"(\d+)\.(\d+)", version)
                    good = numbers and tuple(map(int, numbers.groups())) >= tuple(map(int, minimum.split(".")[:2]))
                    if name == "mcp" and numbers and int(numbers.group(1)) >= 3:
                        good = False
                    row["status"] = "installed" if good else "upgrade_required"
            except (importlib.metadata.PackageNotFoundError, ImportError, ValueError):
                pass
            rows.append(row)
        result[group] = rows
    return result


def summarize_mcp(data):
    if not isinstance(data, list):
        raise ValueError("Unexpected MCP inventory format")
    rows = []
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("Unexpected MCP entry")
        transport = item.get("transport") or {}
        if not isinstance(transport, dict):
            transport = {}
        row = {"name": item.get("name", "unknown"), "enabled": item.get("enabled", True),
               "transport": transport.get("type", "unknown"), "auth_status": item.get("auth_status", "unknown"),
               "connection": "not_tested" if item.get("enabled", True) else "disabled"}
        if transport.get("command"):
            row["launcher"] = Path(transport["command"]).name
            row["launcher_available"] = bool(shutil.which(transport["command"]))
        rows.append(row)
    return {"status": "configured" if rows else "not_configured", "servers": rows}


def summarize_plugins(data):
    if isinstance(data, dict):
        if isinstance(data.get("installed"), list):
            candidates = data["installed"]
        elif "plugins" in data:
            candidates = data["plugins"]
        elif isinstance(data.get("marketplaces"), list):
            candidates = [item for market in data["marketplaces"] for item in market.get("plugins", [])]
        else:
            raise ValueError("Unexpected plugin inventory format")
    else:
        candidates = data
    if not isinstance(candidates, list):
        raise ValueError("Unexpected plugin inventory format")
    rows = []
    for item in candidates:
        if not isinstance(item, dict):
            raise ValueError("Unexpected plugin entry")
        installed = item.get("installed", item.get("installedPath") or item.get("installPath"))
        if installed:
            rows.append({"name": item.get("name", item.get("pluginId", "unknown")),
                         "enabled": item.get("enabled", None), "version": item.get("version", None)})
    return {"status": "checked", "plugins": rows}


def codex_inventory(kind, directory, probes=()):
    executable = shutil.which("codex")
    if not executable:
        return {"status": "missing"}
    try:
        result = run_capture([executable, kind, "list", "--json"], cwd=directory, timeout=20)
        if result.returncode:
            return {"status": "failed", "exit_code": result.returncode}
        raw = json.loads(result.stdout)
        report = summarize_mcp(raw) if kind == "mcp" else summarize_plugins(raw)
        if kind == "mcp" and probes:
            from mcp_health import probe_server
            by_name = {entry["name"]: entry for entry in raw}
            for name in probes:
                record = next((row for row in report["servers"] if row["name"] == name), None)
                if record is None:
                    report.setdefault("probes", []).append({"name": name, "connection": "not_configured"})
                else:
                    record.update(probe_server(by_name[name], directory))
        return report
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    except (OSError, ValueError, TypeError):
        return {"status": "failed", "reason": "inventory_unavailable_or_unsupported_format"}


def font_check():
    probe = "import json;from matplotlib.font_manager import fontManager;print(json.dumps(sorted({f.name for f in fontManager.ttflist if any(n in f.name for n in ('YaHei','SimHei','CJK','Han Sans','WenQuanYi','PingFang'))})))"
    try:
        result = run_capture([sys.executable, "-c", probe], timeout=20,
                                env={**os.environ, "MPLBACKEND": "Agg", "PYTHONUTF8": "1"})
        fonts = json.loads(result.stdout) if not result.returncode else []
        return {"status": "available" if fonts else "missing", "families": fonts}
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    except (OSError, ValueError):
        return {"status": "failed"}


def tex_check(directory, smoke):
    result = command_check("xelatex", cwd=directory)
    if result["status"] != "available":
        return {**result, "smoke": "not_tested"}
    finder = shutil.which("kpsewhich") or shutil.which("kpsewhich", path=str(Path(result["path"]).parent))
    result["resources"] = {}
    for filename in ("ctexart.cls", "fontspec.sty", "tikz.sty", "FandolSong-Regular.otf"):
        if not finder:
            status = "not_checked"
        else:
            try:
                run = run_capture([finder, filename], timeout=10)
                status = "available" if run.returncode == 0 and run.stdout.strip() else "missing"
            except (OSError, subprocess.TimeoutExpired):
                status = "failed"
        result["resources"][filename] = status
    result["smoke"] = "not_tested"
    if smoke:
        from build_tex import compile_paper
        try:
            with tempfile.TemporaryDirectory() as temp:
                work = Path(temp)
                shutil.copytree(PACKAGE / "assets/latex", work / "paper")
                pdf = compile_paper(work / "paper/main.tex", result["path"])
                result["smoke"] = "passed" if Path(pdf).is_file() else "failed"
        except (OSError, ValueError, subprocess.TimeoutExpired):
            result["smoke"] = "failed"
    return result


def drawio_check():
    executable = shutil.which("drawio")
    if not executable and os.name == "nt":
        for base in (os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
            if base:
                for suffix in ("draw.io/draw.io.exe", "Programs/draw.io/draw.io.exe"):
                    candidate = Path(base) / suffix
                    if candidate.is_file():
                        executable = str(candidate)
    return {"desktop": "found" if executable else "not_found", "path": executable,
            "web_editor": "https://app.diagrams.net", "rendering": "not_tested"}


def inspect_environment(directory, tex_smoke=False, probes=()):
    directory = Path(directory).resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("Environment check requires an existing directory")
    manifest = json.loads((PACKAGE / "plugin.json").read_text(encoding="utf8"))
    return {"version": 1, "checked_at": datetime.now(timezone.utc).isoformat(), "platform": platform.system(),
            "plugin_package": {"name": manifest["name"], "version": manifest["version"],
                               "skills": sorted(path.parent.name for path in (PACKAGE / "skills").glob("*/SKILL.md")),
                               "default_template": (PACKAGE / "assets/latex/main.tex").is_file()},
            "python": {"status": "available" if sys.version_info >= (3, 9) else "upgrade_required",
                       "version": platform.python_version(), "executable": sys.executable,
                       "virtual_environment": sys.prefix != sys.base_prefix},
            "pip": command_check(sys.executable, ["-m", "pip", "--version"]),
            "git": command_check("git"), "codex": command_check("codex"),
            "packages": python_packages(), "chinese_fonts": font_check(),
            "latex": tex_check(directory, tex_smoke), "drawio": drawio_check(),
            "plugins": codex_inventory("plugin", directory), "mcp": codex_inventory("mcp", directory, probes),
            "actions": {"installed_dependencies": False, "changed_configuration": False, "queried_literature": False}}
