"""Create or adopt a competition workspace and resolve its paper resources."""
import argparse
import json
import re
from pathlib import Path
from file_ops import atomic_write, file_lock
from process_ops import configure_stdio

ASSETS = Path(__file__).resolve().parents[1] / "assets"
DIRS = ("赛题原文", "建模思路", "编程计算结果", "论文草稿/分章节", "论文草稿/图表", "LaTeX正文", "提交材料", "项目资源")
STATE = ".mcm/project.json"


def parent_project(path):
    return next((p for p in [path, *path.parents] if (p / STATE).is_file()), None)


def known_layout(path):
    return sum((path / d).is_dir() for d in ("赛题原文", "建模思路", "编程计算结果", "LaTeX正文")) >= 2


def inside(root, key):
    if Path(key).is_absolute() or ".." in Path(key).parts:
        raise ValueError(f"需要不含 .. 的相对路径 {key}")
    target = (root / key).resolve()
    if not target.is_relative_to(root.resolve()) or target == root.resolve():
        raise ValueError(f"无效的相对路径 {key}")
    return target


def project_lock(root):
    return file_lock(inside(root, STATE))


def save(root, state):
    path = inside(root, STATE)
    body = (json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode("utf8")
    if not path.exists() or path.read_bytes() != body:
        atomic_write(path, body)


def load(root):
    state = root / STATE
    if not state.exists():
        return {"version": 1, "track": "", "questions": {}, "libraries": {}, "preferences": {}}
    result = json.loads(state.read_text(encoding="utf8"))
    if not isinstance(result, dict) or result.get("version") != 1:
        raise ValueError("项目状态版本不受支持")
    for key in ("questions", "libraries", "preferences"):
        if key in result and not isinstance(result[key], dict):
            raise ValueError(f"项目状态的 {key} 应为对象")
        result.setdefault(key, {})
    result.setdefault("track", "")
    return result


def resolve_resource(root, state, key, prefer_local=True):
    default = inside(ASSETS, key)
    local = inside(root, Path("项目资源") / key)
    if prefer_local and local.exists():
        return local
    parts = Path(key).parts
    kind = {"writing": "风格", "figures": "图库", "plots": "数据图", "latex": "LaTeX"}.get(parts[0])
    if kind in state["libraries"]:
        library = (root / state["libraries"][kind]).resolve()
        source = library if len(parts) == 1 else inside(library, Path(*parts[1:]))
        if source.exists():
            return source
    if not default.exists():
        raise ValueError(f"未找到资源 {key}")
    return default


def copy_missing(source, destination):
    if source.is_dir():
        files = [(file, destination / file.relative_to(source))
                 for file in source.rglob("*") if file.is_file()
                 and "__pycache__" not in file.parts and file.suffix != ".pyc"]
        for src, dest in files:
            inside(source, src.relative_to(source))
            inside(destination, dest.relative_to(destination))
    else:
        files = [(source, destination)]
    for _, dest in files:
        if dest.exists() and not dest.is_file():
            raise ValueError(f"资源目标与现有目录冲突 {dest}")
        parent = dest.parent
        while not parent.exists():
            parent = parent.parent
        if not parent.is_dir():
            raise ValueError(f"资源目标与现有文件冲突 {parent}")
    for src, dest in files:
        if not dest.exists():
            atomic_write(dest, src.read_bytes())


def discover(root):
    result = {}
    for folder, role, extensions in (
        ("建模思路", "model", {".md"}), ("编程计算结果", "results", {".md", ".py", ".xlsx", ".csv"}),
        ("论文草稿/分章节", "markdown", {".md"}), ("LaTeX正文", "latex", {".tex"}),
    ):
        for file in sorted((root / folder).rglob("*")):
            if file.suffix.lower() not in extensions or not file.is_file():
                continue
            rel = file.relative_to(root).as_posix()
            title = rel
            if role in ("markdown", "latex"):
                body = file.read_text(encoding="utf-8-sig", errors="replace")
                heading = re.search(r"^\s*#\s+(.+)|^\s*\\section\{([^}]+)\}", body, re.M)
                if heading:
                    title = heading.group(1) or heading.group(2)
            match = re.search(r"问题([一二三四五六七八九\d]+)|第([一二三四五六七八九\d]+)问|Q(\d+)", title, re.I)
            if match:
                number = next(group for group in match.groups() if group)
                if not number.isdigit() and len(number) != 1:
                    continue
                key = "Q" + (number if number.isdigit() else str("一二三四五六七八九".index(number) + 1))
                result.setdefault(key, {}).setdefault(role, []).append(rel)
    return result


def initialize(root, state):
    targets = [inside(root, key) for key in DIRS]
    if any(p.exists() and not p.is_dir() for p in targets):
        raise ValueError("目录名与已有文件冲突")
    texdir = inside(root, "LaTeX正文")
    scaffold = state.get("setup")
    if scaffold is None and (not texdir.exists() or not any(texdir.iterdir())):
        scaffold = {"template": "latex"}
        state["setup"] = scaffold
        save(root, state)
    for target in targets:
        target.mkdir(parents=True, exist_ok=True)
    if scaffold is not None:
        copy_missing(ASSETS / "latex", texdir)
        state.pop("setup", None)


def apply_action(args, root, state):
    if args.action == "init":
        initialize(root, state)
    elif args.action == "bind":
        if not args.question or not args.current or not re.fullmatch(r"Q[1-9]\d*", args.question):
            raise ValueError("请提供题号 Q1 等及 --current")
        target = inside(root, args.current)
        if not target.is_file() or target.suffix.lower() not in (".tex", ".md"):
            raise ValueError("正稿必须是已有 Markdown 或 TeX 文件")
        state["questions"].setdefault(args.question, {})["current"] = target.relative_to(root).as_posix()
    elif args.action == "library":
        if not args.kind or not args.source or not args.source.is_dir():
            raise ValueError("需要 --kind 与已有的本地资料目录 --source")
        location = args.source.resolve()
        state["libraries"][args.kind] = location.relative_to(root).as_posix() if location.is_relative_to(root) else str(location)
    elif args.action == "resource":
        destination = inside(root, Path("项目资源") / args.key)
        if destination.is_file():
            return destination
        source = resolve_resource(root, state, args.key, prefer_local=False)
        if source != destination:
            copy_missing(source, destination)
        return destination
    if args.track:
        state["track"] = args.track
    save(root, state)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "adopt", "status", "bind", "resource", "resolve", "library", "doctor", "import"))
    parser.add_argument("path", type=Path)
    parser.add_argument("question", nargs="?")
    parser.add_argument("--current")
    parser.add_argument("--track", choices=list("ABC"))
    parser.add_argument("--key")
    parser.add_argument("--kind", choices=("范文", "LaTeX", "风格", "图库", "数据图"))
    parser.add_argument("--source", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--apply", action="store_true", help="Copy the explicitly mapped files; import defaults to preview")
    parser.add_argument("--save", action="store_true", help="Save an environment report in the registered project")
    parser.add_argument("--tex-smoke", action="store_true", help="Compile the default template in a temporary directory")
    parser.add_argument("--probe-mcp", action="append", default=[], metavar="NAME", help="List a selected service for desktop client verification; never starts it")
    args = parser.parse_args()
    path = args.path.resolve()
    if args.action not in ("doctor", "status", "resolve") and path.is_relative_to(ASSETS.parent):
        raise ValueError("请在比赛目录操作，不能写入插件安装包")
    if args.action == "doctor":
        from project_health import inspect_environment
        result = inspect_environment(path, args.tex_smoke, args.probe_mcp)
        if args.save:
            root = parent_project(path)
            if root is None and (path / "数学建模" / STATE).is_file():
                root = path / "数学建模"
            if root is None or root.is_relative_to(ASSETS.parent):
                raise ValueError("环境报告只能保存到已登记的比赛目录")
            load(root)
            with project_lock(root):
                atomic_write(inside(root, ".mcm/environment.json"), (json.dumps(result, ensure_ascii=False, indent=2)+"\n").encode("utf8"))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.action == "adopt":
        if not path.is_dir():
            raise ValueError("请指定已有的赛题目录")
        root = path
    else:
        root = parent_project(path)
        if root is None and (path / "数学建模" / STATE).is_file():
            root = path / "数学建模"
        if root is None and args.action == "init":
            root = path if known_layout(path) or path.name == "数学建模" else path / "数学建模"
        if root is None and args.action == "status" and known_layout(path):
            root = path
        if root is None:
            raise ValueError("未找到已登记赛题，可按现有路径直接工作，或经用户确认后运行 init 或 adopt")
    if args.action not in ("status", "resolve") and root.is_relative_to(ASSETS.parent):
        raise ValueError("请在比赛目录操作，不能写入插件安装包")
    if args.action in ("resolve", "resource"):
        if not args.key:
            raise ValueError("请提供资源相对路径 --key")
        inside(ASSETS, args.key)
    if args.action == "import":
        if not args.manifest:
            raise ValueError("请提供 --manifest 资料来源与目标清单")
        from project_import import plan_import, apply_import
        result = plan_import(root, args.manifest)
        if args.apply:
            result = apply_import(root, result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.action in ("status", "resolve"):
        state = load(root)
        if args.action == "resolve":
            print(resolve_resource(root, state, args.key))
            return
    else:
        with project_lock(root):
            state = load(root)
            result = apply_action(args, root, state)
            if result is not None:
                print(result)
                return
    print(json.dumps({"root": str(root), **state, "candidates": discover(root)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    configure_stdio()
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
