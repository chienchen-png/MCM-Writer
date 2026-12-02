import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_release import check, public_files, SECRETS


class ReleaseChecks(unittest.TestCase):
    def test_public_repository_passes_release_gate(self):
        report = check(ROOT)
        self.assertTrue(report["passed"], report["errors"])

    def test_local_archives_and_duplicate_previews_are_not_published(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("local-resources/paper.md", "docs/research-previews/figure.png",
                         "docs/main-side.png", "dist/plugin.zip", "README.md"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"fixture")
            self.assertEqual([path.relative_to(root).as_posix() for path in public_files(root)], ["README.md"])

    def test_credential_detection_uses_no_real_secrets(self):
        self.assertIsNotNone(SECRETS.search("ghp_" + "x"*36))
        self.assertIsNone(SECRETS.search("TOKEN_FROM_ENVIRONMENT"))

    @unittest.skipUnless(shutil.which("git"), "Git round-trip requires git")
    def test_git_round_trip_preserves_crlf_bytes_and_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, checkout = root / "source", root / "checkout"
            source.mkdir()
            def git(*args, cwd=source):
                return subprocess.run(["git", *map(str, args)], cwd=cwd, capture_output=True, check=True)
            git("init")
            git("config", "core.autocrlf", "true")
            shutil.copyfile(ROOT / ".gitattributes", source / ".gitattributes")
            raw = b"first\r\nsecond\r\n"
            (source / "fixture.txt").write_bytes(raw)
            git("add", ".")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "fixture")
            git("clone", source, checkout, cwd=root)
            self.assertEqual((checkout / "fixture.txt").read_bytes(), raw)
            self.assertEqual(hashlib.sha256(raw).hexdigest(), hashlib.sha256((checkout / "fixture.txt").read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
