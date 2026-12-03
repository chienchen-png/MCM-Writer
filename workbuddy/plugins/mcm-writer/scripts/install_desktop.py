"""Preview or install the complete desktop skill suite into a selected project."""
import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from file_ops import atomic_write, file_lock
from process_ops import configure_stdio

PACKAGE = Path(__file__).resolve().parents[1]
RECEIPT = ".mcm-writer-install.json"
START = "<!-- mcm-writer:start -->"
END = "<!-- mcm-writer:end -->"
TARGETS = {"workbuddy": (".codebuddy", "CODEBUDDY.md"), "deepseek-harness": (".agents", "AGENTS.md")}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_path(root, relative):
    key = Path(relative)
    if key.is_absolute() or ".." in key.parts or not key.parts:
        raise ValueError("Invalid installation path")
    target = root / key
    for path in (target, *target.parents):
        if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
            raise ValueError("Installation cannot traverse links or junctions")
        if path == root:
            break
        if path != target and path.exists() and not path.is_dir():
            raise ValueError("Installation parent is not a directory")
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError("Installation escaped the selected directory")
    return target


def instruction_block(platform, prefix):
    return (f"{START}\n## MCM Writer\n\n"
            f"数学建模论文任务先读取 `{prefix}/skills/mcm-writer/SKILL.md`，由统一入口按需读取五个内部模块。\n"
            "保持当前正稿、来源文件、符号与结果一致；单点修改只处理指定范围。\n"
            "首次使用先只读检查，提出问题后等待用户答复，再按选择安装依赖、登记或新建比赛目录。\n"
            f"当前使用 {platform} 桌面端，不要求其他智能体客户端或 CLI。\n{END}\n")


def remove_stage(path, parent):
    path = Path(path)
    if (path.parent.resolve() != parent.resolve() or not path.name.startswith(".mcm-writer-")
            or path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())):
        raise ValueError("Unsafe staging directory")
    if path.exists():
        shutil.rmtree(path)


def install_suite(source, project, apply=False):
    source = Path(source).resolve(strict=True)
    raw_project = Path(project).absolute()
    if raw_project.is_symlink() or (hasattr(raw_project, "is_junction") and raw_project.is_junction()):
        raise ValueError("Project root cannot be a link")
    project = raw_project.resolve(strict=True)
    if not project.is_dir() or project.is_relative_to(source) or source.is_relative_to(project):
        raise ValueError("Choose a separate existing competition workspace")
    edition = json.loads((source / "mcm-writer.json").read_text(encoding="utf8"))
    platform = edition.get("platform")
    if platform not in TARGETS:
        raise ValueError("This installer is for WorkBuddy or DeepSeek Harness desktop suites")
    if edition.get("name") != "mcm-writer" or not (source / "SKILL.md").is_file():
        raise ValueError("Incomplete MCM Writer suite")
    if platform == "deepseek-harness":
        git_root = next((p for p in (project, *project.parents) if (p / ".git").exists()), project)
        if git_root != project:
            raise ValueError("DeepSeek discovers project skills at the Git root; select " + str(git_root))
        if (project / ".dsh/skills/mcm-writer").exists() or (project / ".dsh/skills/mcm-writer.md").exists():
            raise ValueError("A higher-priority .dsh skill already uses mcm-writer")
    prefix, instructions_name = TARGETS[platform]
    target = checked_path(project, f"{prefix}/skills/mcm-writer")
    instructions = checked_path(project, instructions_name)
    payload = {}
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        if "__pycache__" in relative.parts or path.suffix == ".pyc" or relative.name == RECEIPT:
            continue
        checked_path(source, relative)
        if path.is_file():
            payload[relative.as_posix()] = path.read_bytes()
    if target.exists() and not target.is_dir():
        raise ValueError("Installation target is not a directory")
    if target.exists():
        for path in target.rglob("*"):
            checked_path(target, path.relative_to(target))
    receipt = checked_path(target, RECEIPT)
    previous = {}
    if target.exists() and any(target.iterdir()):
        if not receipt.is_file():
            raise ValueError("Existing unmanaged installation; choose another workspace or resolve it manually")
        previous = json.loads(receipt.read_text(encoding="utf8"))
        if previous.get("name") != "mcm-writer" or previous.get("platform") != platform or not isinstance(previous.get("files"), dict):
            raise ValueError("Invalid or incompatible installation receipt")
    old_files = previous.get("files", {})
    for name in old_files:
        checked_path(target, name)
    changes = []
    for name in sorted(set(payload) | set(old_files)):
        destination = checked_path(target, name)
        current = destination.read_bytes() if destination.is_file() else None
        if destination.exists() and not destination.is_file():
            raise ValueError("Installation file conflicts with a directory: " + name)
        if name in old_files and current is not None and digest(current) != old_files[name]:
            raise ValueError("Installed file has user changes: " + name)
        if name not in old_files and current is not None and current != payload.get(name):
            raise ValueError("Unmanaged file conflicts with installation: " + name)
        if name not in payload:
            if current is not None:
                changes.append({"path": name, "action": "remove"})
        elif current != payload[name]:
            changes.append({"path": name, "action": "write"})
    original = instructions.read_bytes() if instructions.is_file() else b""
    if instructions.exists() and not instructions.is_file():
        raise ValueError("Project instructions are not a file")
    text = original.decode("utf-8-sig")
    block = instruction_block(platform, prefix)
    if START in text or END in text:
        matches = list(re.finditer(re.escape(START) + r"[\s\S]*?" + re.escape(END) + r"\n?", text))
        if len(matches) != 1 or text.count(START) != 1 or text.count(END) != 1:
            raise ValueError("Malformed MCM Writer instruction markers")
        match = matches[0]
        if match.group() != previous.get("instructions_block", block):
            raise ValueError("MCM Writer instruction block has user changes")
        updated = text[:match.start()] + block + text[match.end():]
    else:
        if previous.get("instructions_block"):
            raise ValueError("Managed instruction block was removed; confirm a manual resolution")
        updated = text + ("\n" if text and not text.endswith("\n") else "") + ("\n" if text else "") + block
    instruction_data = (b"\xef\xbb\xbf" if original.startswith(b"\xef\xbb\xbf") else b"") + updated.encode("utf8")
    manifest = {"name": "mcm-writer", "platform": platform, "version": edition["version"],
                "files": {name: digest(data) for name, data in payload.items()}, "instructions_block": block}
    receipt_data = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf8")
    receipt_changed = not receipt.is_file() or receipt.read_bytes() != receipt_data
    changed = len(changes) + int(instruction_data != original) + int(receipt_changed)
    report = {"mode": "apply" if apply else "preview", "platform": platform, "project": str(project),
              "installed_root": str(target), "instructions": str(instructions), "files": changes,
              "instructions_changed": instruction_data != original, "changed": changed,
              "desktop_loading": "not_tested", "competition_initialized": False,
              "source_sha256": digest(json.dumps(manifest["files"], sort_keys=True).encode("utf8")),
              "instructions_before_sha256": digest(original)}
    if not apply:
        return report
    lock = project / f"{prefix}/mcm-writer-install.lock"
    with file_lock(lock):
        fresh = install_suite(source, project)
        if fresh != {**report, "mode": "preview"}:
            raise ValueError("Installation inputs changed; preview again")
        if not changed:
            return report
        target.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=".mcm-writer-stage-", dir=target.parent))
        backup = Path(tempfile.mkdtemp(prefix=".mcm-writer-backup-", dir=target.parent))
        backup.rmdir()
        installed = False
        committed = False
        try:
            if target.exists():
                shutil.copytree(target, staging, dirs_exist_ok=True)
            for row in changes:
                destination = checked_path(staging, row["path"])
                if row["action"] == "remove":
                    destination.unlink()
                else:
                    atomic_write(destination, payload[row["path"]])
            atomic_write(staging / RECEIPT, receipt_data)
            if target.exists():
                os.replace(target, backup)
            try:
                os.replace(staging, target)
                installed = True
                if instruction_data != original:
                    atomic_write(instructions, instruction_data)
                committed = True
            except BaseException:
                if installed:
                    os.replace(target, staging)
                if backup.exists():
                    os.replace(backup, target)
                raise
        finally:
            remove_stage(staging, target.parent)
            if committed:
                remove_stage(backup, target.parent)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="Apply only after the user approves the preview")
    args = parser.parse_args()
    print(json.dumps(install_suite(PACKAGE, args.project, args.apply), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    configure_stdio()
    main()
