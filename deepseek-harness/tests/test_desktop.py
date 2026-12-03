import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "plugins/mcm-writer"
sys.path.insert(0, str(PACKAGE / "scripts"))


class DesktopArchitecture(unittest.TestCase):
    def test_single_entry_routes_to_all_five_modules(self):
        entry = (PACKAGE / "SKILL.md").read_text(encoding="utf8")
        routing = (PACKAGE / "references/协作路由.md").read_text(encoding="utf8")
        for name in ("mcm-project", "mcm-model-review", "mcm-paper", "mcm-figures", "mcm-delivery"):
            self.assertTrue((PACKAGE / "modules" / name / "SKILL.md").is_file())
            self.assertIn(name, routing)
            self.assertIn("协作路由.md", (PACKAGE / "modules" / name / "SKILL.md").read_text(encoding="utf8"))
        for expected in ("协作路由.md", "当前正稿", "确认", "任务"):
            self.assertIn(expected, entry)
        edition = json.loads((PACKAGE / "mcm-writer.json").read_text(encoding="utf8"))
        if edition["platform"] == "codex":
            self.assertEqual([p.parent.name for p in (PACKAGE / "skills").glob("*/SKILL.md")], ["mcm-writer"])

    def test_desktop_checks_never_require_agent_cli(self):
        from project_health import inspect_environment
        with tempfile.TemporaryDirectory() as temp:
            with patch("project_health.command_check", return_value={"status": "missing"}) as command, \
                 patch("project_health.python_packages", return_value={}), \
                 patch("project_health.font_check", return_value={"status": "missing"}), \
                 patch("project_health.tex_check", return_value={"status": "missing"}), \
                 patch("project_health.drawio_check", return_value={}):
                result = inspect_environment(Path(temp), probes=["papers"])
            self.assertFalse(any(call.args[0] in {"codex", "codebuddy", "dsh"} for call in command.call_args_list))
            self.assertEqual(result["desktop_client"]["status"], "client_check_required")
            self.assertEqual(result["mcp"]["probes"][0]["connection"], "client_check_required")
            self.assertEqual(list(Path(temp).iterdir()), [])


class SuiteInstallation(unittest.TestCase):
    def setUp(self):
        from install_desktop import install_suite
        self.install = install_suite
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "suite"
        self.source.mkdir()
        (self.source / "SKILL.md").write_text("---\nname: mcm-writer\ndescription: test\n---\nSuite", encoding="utf8")
        (self.source / "mcm-writer.json").write_text(json.dumps({"name": "mcm-writer", "version": "0.2.0", "platform": "workbuddy"}), encoding="utf8")
        (self.source / "assets").mkdir()
        (self.source / "assets/图.svg").write_bytes(b"<svg/>")
        self.project = self.base / "中文 项目"
        self.project.mkdir()

    def test_preview_is_read_only_and_apply_is_self_contained(self):
        before = list(self.project.iterdir())
        plan = self.install(self.source, self.project)
        self.assertEqual(plan["mode"], "preview")
        self.assertEqual(list(self.project.iterdir()), before)
        result = self.install(self.source, self.project, apply=True)
        target = Path(result["installed_root"])
        self.assertEqual(target, (self.project / ".codebuddy/skills/mcm-writer").resolve())
        self.assertEqual((target / "assets/图.svg").read_bytes(), b"<svg/>")
        self.assertIn("mcm-writer/SKILL.md", (self.project / "CODEBUDDY.md").read_text(encoding="utf8"))
        self.assertFalse((self.project / ".mcm").exists())
        self.assertEqual(self.install(self.source, self.project, apply=True)["changed"], 0)

    def test_existing_instructions_are_preserved_and_new_files_need_consent(self):
        original = "# Team\nKeep the existing rules.\n"
        instructions = self.project / "CODEBUDDY.md"
        instructions.write_text(original, encoding="utf8")
        self.install(self.source, self.project, apply=True)
        self.assertTrue(instructions.read_text(encoding="utf8").startswith(original))
        self.assertEqual(instructions.read_text(encoding="utf8").count("<!-- mcm-writer:start -->"), 1)
        (self.source / "new.txt").write_text("new", encoding="utf8")
        self.install(self.source, self.project)
        self.assertFalse((self.project / ".codebuddy/skills/mcm-writer/new.txt").exists())

    def test_edited_installation_blocks_the_whole_update(self):
        result = self.install(self.source, self.project, apply=True)
        target = Path(result["installed_root"])
        (target / "assets/图.svg").write_text("team edit", encoding="utf8")
        (self.source / "new.txt").write_text("new", encoding="utf8")
        with self.assertRaises(ValueError):
            self.install(self.source, self.project, apply=True)
        self.assertFalse((target / "new.txt").exists())
        self.assertEqual((target / "assets/图.svg").read_text(encoding="utf8"), "team edit")

    def test_unmanaged_target_and_modified_instruction_block_are_rejected(self):
        target = self.project / ".codebuddy/skills/mcm-writer"
        target.mkdir(parents=True)
        (target / "notes.txt").write_text("existing", encoding="utf8")
        with self.assertRaises(ValueError):
            self.install(self.source, self.project, apply=True)
        other = self.base / "other"
        other.mkdir()
        self.install(self.source, other, apply=True)
        (other / "CODEBUDDY.md").write_text("<!-- mcm-writer:start -->\nuser edit\n<!-- mcm-writer:end -->\n", encoding="utf8")
        with self.assertRaises(ValueError):
            self.install(self.source, other, apply=True)

    def test_deepseek_uses_agents_and_requires_actual_git_root(self):
        metadata = self.source / "mcm-writer.json"
        metadata.write_text(json.dumps({"name": "mcm-writer", "version": "0.2.0", "platform": "deepseek-harness"}), encoding="utf8")
        (self.project / ".git").mkdir()
        subdir = self.project / "subdir"
        subdir.mkdir()
        with self.assertRaises(ValueError):
            self.install(self.source, subdir, apply=True)
        result = self.install(self.source, self.project, apply=True)
        self.assertTrue((self.project / ".agents/skills/mcm-writer/SKILL.md").is_file())
        self.assertTrue((self.project / "AGENTS.md").is_file())
        self.assertEqual(result["platform"], "deepseek-harness")

    def test_symlink_escape_is_rejected(self):
        outside = self.base / "outside"
        outside.mkdir()
        try:
            (self.project / ".codebuddy").symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("Symlink creation unavailable")
        with self.assertRaises(ValueError):
            self.install(self.source, self.project, apply=True)
        self.assertEqual(list(outside.iterdir()), [])

    def test_parent_file_conflict_does_not_create_partial_installation(self):
        (self.project / ".codebuddy").write_text("existing", encoding="utf8")
        with self.assertRaises(ValueError):
            self.install(self.source, self.project, apply=True)
        self.assertEqual([p.name for p in self.project.iterdir()], [".codebuddy"])

    def test_failed_instruction_write_restores_previous_installation(self):
        from install_desktop import atomic_write
        result = self.install(self.source, self.project, apply=True)
        target = Path(result["installed_root"])
        rules = self.project / "CODEBUDDY.md"
        rules.unlink()
        receipt = target / ".mcm-writer-install.json"
        data = json.loads(receipt.read_text(encoding="utf8"))
        data.pop("instructions_block")
        receipt.write_text(json.dumps(data), encoding="utf8")
        before = receipt.read_bytes()
        (self.source / "new.txt").write_text("new", encoding="utf8")
        def write(path, content):
            if path.resolve() == rules.resolve():
                raise OSError("fixture disk failure")
            return atomic_write(path, content)
        with patch("install_desktop.atomic_write", side_effect=write), self.assertRaises(OSError):
            self.install(self.source, self.project, apply=True)
        self.assertEqual(receipt.read_bytes(), before)
        self.assertFalse((target / "new.txt").exists())
        self.assertFalse(rules.exists())

    def test_update_removes_only_owned_obsolete_files_and_preserves_extra_files(self):
        result = self.install(self.source, self.project, apply=True)
        target = Path(result["installed_root"])
        (target / "team.txt").write_text("keep", encoding="utf8")
        (self.source / "assets/图.svg").unlink()
        self.install(self.source, self.project, apply=True)
        self.assertFalse((target / "assets/图.svg").exists())
        self.assertEqual((target / "team.txt").read_text(encoding="utf8"), "keep")


if __name__ == "__main__":
    unittest.main()
