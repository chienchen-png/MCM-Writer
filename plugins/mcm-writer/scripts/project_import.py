"""Preview and copy explicitly mapped project materials without replacing files."""
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from file_ops import atomic_write
from workspace import DIRS, inside, project_lock

PACKAGE = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", ".codex", ".codebuddy", ".dsh", ".agents", ".mcm", ".venv", "venv", "node_modules", "__pycache__", ".env", "auth.json", "credentials.json", "id_rsa", "id_ed25519"}
DESTINATIONS = {Path(name).parts[0] for name in DIRS}


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def excluded(path):
    return any(part.lower() in EXCLUDED or part.lower().startswith(".env.") or part.lower().endswith(".pyc") for part in path.parts)


def destination_path(root, relative):
    key = Path(relative)
    if not key.parts or key.parts[0] not in DESTINATIONS:
        raise ValueError("Destination must be within a managed project directory")
    target = inside(root, key)
    for path in (root / key, *(root / key).parents):
        if path == root:
            break
        if path.is_symlink():
            raise ValueError("Destination contains a symbolic link")
    if excluded(key):
        raise ValueError("Configuration, credentials and caches are excluded")
    return target


def plan_import(root, manifest):
    root, manifest = Path(root).resolve(), Path(manifest).resolve(strict=True)
    if root.is_relative_to(PACKAGE):
        raise ValueError("Import into a competition, not the installed plugin")
    payload = json.loads(manifest.read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict) or payload.get("version") != 1 or not isinstance(payload.get("items"), list) or not payload["items"]:
        raise ValueError("Manifest requires version=1 and a nonempty items list")
    files, omissions, targets = [], [], set()
    for entry in payload["items"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("source"), str) or not entry["source"] or not isinstance(entry.get("destination"), str):
            raise ValueError("Each item requires source and destination paths")
        source = manifest.parent / entry["source"]
        if source.is_symlink() or any(path.is_symlink() for path in source.parents):
            raise ValueError("Source contains a symbolic link")
        source = source.resolve(strict=True)
        target = destination_path(root, entry["destination"])
        if source.is_dir() and (root.is_relative_to(source) or target.is_relative_to(source)):
            raise ValueError("Source directory contains the project or destination")
        if excluded(source):
            raise ValueError("Explicit source is a configuration, credential or cache")
        candidates = sorted(source.rglob("*")) if source.is_dir() else [source]
        if not source.is_dir() and not source.is_file():
            raise ValueError("Source must be a regular file or directory")
        for file in candidates:
            relative = file.relative_to(source) if source.is_dir() else Path(file.name)
            if excluded(relative):
                if not any(parent in omissions for parent in (str(source / ancestor) for ancestor in relative.parents if ancestor != Path("."))):
                    omissions.append(str(file))
                continue
            if file.is_symlink():
                raise ValueError("Source tree contains a symbolic link")
            if not file.is_file():
                continue
            dest = target / relative if source.is_dir() else target
            dest = destination_path(root, dest.relative_to(root))
            key = os.path.normcase(str(dest))
            if key in targets:
                raise ValueError("Two inputs map to the same destination")
            targets.add(key)
            if dest == file:
                raise ValueError("Source and destination are the same file")
            parent = dest.parent
            while parent != root:
                if parent.exists() and not parent.is_dir():
                    raise ValueError("Destination parent is an existing file")
                parent = parent.parent
            checksum = digest(file)
            status = "copy"
            if dest.exists():
                status = "identical" if dest.is_file() and digest(dest) == checksum else "conflict"
            files.append({"source": str(file), "destination": dest.relative_to(root).as_posix(),
                          "sha256": checksum, "size": file.stat().st_size, "status": status})
    if not files:
        raise ValueError("No importable files in the requested mapping")
    for target in targets:
        if any(os.path.normcase(str(parent)) in targets for parent in Path(target).parents):
            raise ValueError("A mapped file is also the parent of another destination")
    return {"version": 1, "project": str(root), "manifest": str(manifest), "manifest_sha256": digest(manifest),
            "mode": "preview", "files": files, "excluded": omissions}


def copy_verified(source, target, checksum):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        temporary = Path(stream.name)
        current = hashlib.sha256()
        try:
            with source.open("rb") as original:
                for chunk in iter(lambda: original.read(1024*1024), b""):
                    current.update(chunk)
                    stream.write(chunk)
            if current.hexdigest() != checksum:
                raise ValueError("Source changed during copying")
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        # Linking a complete sibling file publishes it atomically without replacing a late edit.
        os.link(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def apply_import(root, plan):
    root = Path(root).resolve()
    if root.is_relative_to(PACKAGE) or plan.get("project") != str(root):
        raise ValueError("Import plan does not match this competition")
    with project_lock(root):
        if digest(Path(plan["manifest"])) != plan["manifest_sha256"]:
            raise ValueError("Manifest changed; preview again")
        for row in plan["files"]:
            source = Path(row["source"])
            target = destination_path(root, row["destination"])
            if source.is_symlink() or digest(source) != row["sha256"]:
                raise ValueError("Source changed; preview again")
            if row["status"] == "conflict" or (target.exists() and (not target.is_file() or digest(target) != row["sha256"])):
                raise ValueError("Conflicting destination; no files imported")
        result = {**plan, "mode": "applied", "completed_at": datetime.now(timezone.utc).isoformat(), "files": []}
        for row in plan["files"]:
            target = destination_path(root, row["destination"])
            status = "identical"
            if not target.exists():
                copy_verified(Path(row["source"]), target, row["sha256"])
                status = "copied"
            result["files"].append({**row, "status": status})
        atomic_write(inside(root, ".mcm/imports.json"), (json.dumps(result, ensure_ascii=False, indent=2)+"\n").encode("utf8"))
        return result
