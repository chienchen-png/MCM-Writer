"""Build the plugin archive from the reviewed SHA-256 inventory."""
import argparse
import hashlib
import json
import os
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "plugins/mcm-writer"
INVENTORY = ROOT / "docs/package-files.json"


def inventory():
    return {p.relative_to(PACKAGE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(PACKAGE.rglob("*")) if p.is_file() and "__pycache__" not in p.parts
            and p.suffix != ".pyc"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-inventory", action="store_true",
                        help="维护者在人工审阅新增资源后刷新文件清单")
    args = parser.parse_args()
    files = inventory()
    if args.refresh_inventory:
        INVENTORY.write_text(json.dumps(files, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        return
    if files != json.loads(INVENTORY.read_text(encoding="utf8")):
        raise SystemExit("发布文件与已审清单不符，先审阅差异")
    payloads = {name: (PACKAGE / name).read_bytes() for name in files}
    if any(hashlib.sha256(data).hexdigest() != files[name] for name, data in payloads.items()):
        raise SystemExit("打包期间源文件发生变化，请重试")
    descriptor = PACKAGE / "mcm-writer.json"
    manifest = json.loads((descriptor if descriptor.is_file() else PACKAGE / "plugin.json").read_text(encoding="utf8"))
    version = manifest["version"]
    suffix = "-" + manifest["platform"] if "platform" in manifest else ""
    out = ROOT / "dist" / f"mcm-writer-{version}{suffix}.zip"
    out.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=out.parent, delete=False) as stream:
        tmp = Path(stream.name)
    try:
        with zipfile.ZipFile(tmp, "w") as arc:
            for name, data in payloads.items():
                info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                arc.writestr(info, data)
        with zipfile.ZipFile(tmp) as arc:
            if arc.testzip() or set(arc.namelist()) != set(files):
                raise SystemExit("归档校验失败")
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_suffix(".zip.sha256").write_text(f"{digest}  {out.name}\n", encoding="ascii")
    print(f"{len(files)} files, SHA-256 {digest}")


if __name__ == "__main__":
    main()
