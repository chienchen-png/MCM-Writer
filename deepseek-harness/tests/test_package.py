import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PackageRelease(unittest.TestCase):
    def test_archive_is_reproducible_and_rejects_unreviewed_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "tools").mkdir()
            (root / "docs").mkdir()
            pkg = root / "plugins/mcm-writer"
            pkg.mkdir(parents=True)
            shutil.copyfile(ROOT / "tools/package.py", root / "tools/package.py")
            (pkg / "plugin.json").write_text(json.dumps({"name": "mcm-writer", "version": "0.1.0"}), encoding="utf8")
            command = [sys.executable, str(root / "tools/package.py")]
            def run(*args):
                return subprocess.run([*command, *args], capture_output=True)
            self.assertEqual(run("--refresh-inventory").returncode, 0)
            self.assertEqual(run().returncode, 0)
            output = root / "dist/mcm-writer-0.1.0.zip"
            original = output.read_bytes()
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(archive.namelist(), ["plugin.json"])
            self.assertEqual(run().returncode, 0)
            self.assertEqual(output.read_bytes(), original)
            (pkg / "unreviewed.md").write_text("新增尚未登记的材料", encoding="utf8")
            self.assertNotEqual(run().returncode, 0)
            self.assertEqual(output.read_bytes(), original)
            self.assertIn(hashlib.sha256(original).hexdigest(), output.with_suffix(".zip.sha256").read_text())


if __name__ == "__main__":
    unittest.main()
