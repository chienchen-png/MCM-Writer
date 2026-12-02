import json
import importlib.metadata
import os
import subprocess
import socket
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

PACKAGE = Path(__file__).resolve().parents[1] / "plugins/mcm-writer"
sys.path.insert(0, str(PACKAGE / "scripts"))
from workspace import initialize, load, save
from project_import import plan_import, apply_import
from project_health import command_check, summarize_mcp, summarize_plugins, inspect_environment


class OnboardingInstructions(unittest.TestCase):
    def test_setup_guidance_preserves_user_choices(self):
        skill = (PACKAGE / "skills/mcm-project/SKILL.md").read_text(encoding="utf8")
        reference = (PACKAGE / "references/项目部署与环境.md").read_text(encoding="utf8")
        readme = (PACKAGE.parents[1] / "README.md").read_text(encoding="utf8")
        for document in (skill, reference, readme):
            with self.subTest(document=document.splitlines()[0]):
                for choice in ("当前项目工作", "登记管理", "目标", "确认", "答复"):
                    self.assertIn(choice, document)
                for implicit_action in ("补齐缺项并创建项目", "接着创建或续接", "Python 缺失时先安装"):
                    self.assertNotIn(implicit_action, document)
        self.assertIn("提出问题后等待用户答复", skill)
        self.assertIn("用户不部署时，保留现有环境与结构", skill)
        self.assertIn("检查结束不自动进入部署", reference)
        self.assertIn("缺少前置工具时先问我", readme)


class ProjectImport(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "比赛 目录"
        state = load(self.root)
        initialize(self.root, state)
        save(self.root, state)
        self.source = self.base / "队员材料"
        self.source.mkdir()
        (self.source / "result.csv").write_text("t,T\n0,20\n", encoding="utf8")
        self.manifest = self.base / "import.json"

    def manifest_for(self, items):
        self.manifest.write_text(json.dumps({"version": 1, "items": items}), encoding="utf8")
        return self.manifest

    def test_preview_and_idempotent_copy_preserve_source_and_state(self):
        path = self.manifest_for([{"source": "队员材料", "destination": "编程计算结果/问题一"}])
        before = (self.root / ".mcm/project.json").read_bytes()
        plan = plan_import(self.root, path)
        output = self.root / "编程计算结果/问题一/result.csv"
        self.assertFalse(output.exists())
        self.assertEqual(plan["files"][0]["status"], "copy")
        applied = apply_import(self.root, plan)
        self.assertEqual(applied["files"][0]["status"], "copied")
        self.assertEqual(output.read_bytes(), (self.source / "result.csv").read_bytes())
        self.assertEqual((self.root / ".mcm/project.json").read_bytes(), before)
        again = apply_import(self.root, plan_import(self.root, path))
        self.assertEqual(again["files"][0]["status"], "identical")

    def test_conflict_refuses_entire_batch(self):
        (self.source / "second.csv").write_text("other", encoding="utf8")
        target = self.root / "编程计算结果/result.csv"
        target.write_text("team edited", encoding="utf8")
        path = self.manifest_for([{"source": "队员材料", "destination": "编程计算结果"}])
        with self.assertRaises(ValueError):
            apply_import(self.root, plan_import(self.root, path))
        self.assertEqual(target.read_text(encoding="utf8"), "team edited")
        self.assertFalse((self.root / "编程计算结果/second.csv").exists())

    def test_invalid_destinations_and_duplicate_mappings_are_rejected(self):
        for destination in ("../escape.csv", ".mcm/project.json", "编程计算结果/../../escape.csv"):
            with self.subTest(destination=destination), self.assertRaises(ValueError):
                plan_import(self.root, self.manifest_for([{"source": "队员材料/result.csv", "destination": destination}]))
        item = {"source": "队员材料/result.csv", "destination": "编程计算结果/result.csv"}
        with self.assertRaises(ValueError):
            plan_import(self.root, self.manifest_for([item, item]))

    def test_changed_source_and_late_conflict_do_not_overwrite(self):
        path = self.manifest_for([{"source": "队员材料/result.csv", "destination": "编程计算结果/result.csv"}])
        plan = plan_import(self.root, path)
        (self.source / "result.csv").write_text("changed", encoding="utf8")
        with self.assertRaises(ValueError):
            apply_import(self.root, plan)
        output = self.root / "编程计算结果/result.csv"
        self.assertFalse(output.exists())
        plan = plan_import(self.root, path)
        output.write_text("late edit", encoding="utf8")
        with self.assertRaises(ValueError):
            apply_import(self.root, plan)
        self.assertEqual(output.read_text(encoding="utf8"), "late edit")

    def test_cache_exclusions_and_source_containing_project(self):
        cache = self.source / ".codex"
        cache.mkdir()
        (cache / "auth.json").write_text("private", encoding="utf8")
        (cache / "config.toml").write_text("private", encoding="utf8")
        (self.source / ".env").write_text("TOKEN=private", encoding="utf8")
        plan = plan_import(self.root, self.manifest_for([{"source": "队员材料", "destination": "编程计算结果"}]))
        self.assertEqual(len(plan["files"]), 1)
        self.assertEqual(len(plan["excluded"]), 2)
        with self.assertRaises(ValueError):
            plan_import(self.root, self.manifest_for([{"source": "队员材料/.codex/config.toml", "destination": "编程计算结果/config.toml"}]))
        with self.assertRaises(ValueError):
            plan_import(self.root, self.manifest_for([{"source": ".", "destination": "编程计算结果"}]))

    def test_file_parent_collision_is_rejected_before_copy(self):
        items = [{"source": "队员材料/result.csv", "destination": "编程计算结果/item"},
                 {"source": "队员材料/result.csv", "destination": "编程计算结果/item/result.csv"}]
        with self.assertRaises(ValueError):
            plan_import(self.root, self.manifest_for(items))
        self.assertFalse((self.root / "编程计算结果/item").exists())

    def test_cli_preview_then_apply_and_environment_save(self):
        manifest = self.manifest_for([{"source": "队员材料/result.csv", "destination": "编程计算结果/result.csv"}])
        command = [sys.executable, str(PACKAGE / "scripts/workspace.py"), "import", str(self.root), "--manifest", str(manifest)]
        preview = subprocess.run(command, capture_output=True, encoding="utf8", check=True, env={**os.environ, "PYTHONUTF8": "1"})
        self.assertEqual(json.loads(preview.stdout)["mode"], "preview")
        self.assertFalse((self.root / "编程计算结果/result.csv").exists())
        applied = subprocess.run([*command, "--apply"], capture_output=True, encoding="utf8", check=True, env={**os.environ, "PYTHONUTF8": "1"})
        self.assertEqual(json.loads(applied.stdout)["mode"], "applied")
        import workspace
        with patch.object(sys, "argv", ["workspace.py", "doctor", str(self.root), "--save"]), patch("project_health.inspect_environment", return_value={"version": 1}), patch("builtins.print"):
            workspace.main()
        self.assertEqual(json.loads((self.root / ".mcm/environment.json").read_text(encoding="utf8")), {"version": 1})

    def test_source_symlink_and_atomic_publish_failure(self):
        link = self.source / "linked.csv"
        try:
            link.symlink_to(self.source / "result.csv")
        except OSError:
            link = None
        if link is not None:
            with self.assertRaises(ValueError):
                plan_import(self.root, self.manifest_for([{"source": "队员材料/linked.csv", "destination": "编程计算结果/result.csv"}]))
        manifest = self.manifest_for([{"source": "队员材料/result.csv", "destination": "编程计算结果/result.csv"}])
        with patch("project_import.os.link", side_effect=OSError("unsupported")), self.assertRaises(OSError):
            apply_import(self.root, plan_import(self.root, manifest))
        self.assertEqual(list((self.root / "编程计算结果").iterdir()), [])


class EnvironmentChecks(unittest.TestCase):
    def test_command_missing_and_timeout_are_distinct(self):
        with patch("project_health.shutil.which", return_value=None):
            self.assertEqual(command_check("missing")["status"], "missing")
        with patch("project_health.shutil.which", return_value="executable"), patch("project_health.run_capture", side_effect=subprocess.TimeoutExpired("executable", 1)):
            self.assertEqual(command_check("slow")["status"], "timeout")

    def test_mcp_inventory_is_redacted_and_not_claimed_connected(self):
        rows = [{"name": "papers", "enabled": True, "auth_status": "unsupported", "transport": {
            "type": "stdio", "command": "server", "args": ["secret"], "env": {"TOKEN": "secret"}}}]
        result = summarize_mcp(rows)
        self.assertEqual(result["servers"][0]["connection"], "not_tested")
        self.assertNotIn("secret", json.dumps(result))
        native = {"installed": [{"name": "mcm-writer", "installed": True, "enabled": True}], "available": []}
        self.assertEqual(summarize_plugins(native)["plugins"][0]["name"], "mcm-writer")
        self.assertEqual(result["servers"][0]["launcher"], "server")

    def test_plugin_inventory_reports_installed_entries_only(self):
        data = {"marketplaces": [], "plugins": [{"name": "mcm-writer", "installed": True, "enabled": True},
                                                {"name": "other", "installed": False, "description": "secret"}]}
        result = summarize_plugins(data)
        self.assertEqual([row["name"] for row in result["plugins"]], ["mcm-writer"])
        self.assertNotIn("secret", json.dumps(result))

    def test_failed_inventory_does_not_echo_credentials(self):
        from project_health import codex_inventory
        result = subprocess.CompletedProcess(["codex"], 1, "TOKEN=secret", "Authorization: secret")
        with patch("project_health.shutil.which", return_value="codex"), patch("project_health.run_capture", return_value=result):
            report = codex_inventory("mcp", Path.cwd())
        self.assertEqual(report["status"], "failed")
        self.assertNotIn("secret", json.dumps(report))

    def test_environment_report_is_read_only_without_save(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch("project_health.command_check", return_value={"status": "missing"}), patch("project_health.python_packages", return_value={}), patch("project_health.codex_inventory", return_value={"status": "missing"}), patch("project_health.font_check", return_value={"status": "missing"}):
                result = inspect_environment(root)
            self.assertIn("python", result)
            self.assertEqual(list(root.iterdir()), [])

    def test_disabled_mcp_never_starts_worker(self):
        from mcp_health import probe_server
        with patch("mcp_health.subprocess.run") as run:
            self.assertEqual(probe_server({"enabled": False}, Path.cwd())["connection"], "disabled")
        run.assert_not_called()

    def test_stdio_handshake_discovers_tools_without_executing_them(self):
        try:
            version = importlib.metadata.version("mcp")
        except importlib.metadata.PackageNotFoundError:
            self.skipTest("Optional MCP SDK")
        if not (2, 3) <= tuple(map(int, version.split(".")[:2])) < (3, 0):
            self.skipTest("Optional MCP SDK 2.3.x")
        from mcp_health import probe_server
        server = {"enabled": True, "transport": {"type": "stdio", "command": sys.executable,
                  "args": [str(Path(__file__).parent / "fixtures/mcp-health-server.py")]}}
        result = probe_server(server, PACKAGE)
        self.assertEqual(result["connection"], "connected", result)
        self.assertIn("fixture_ping", result["tools"])
        self.assertEqual(result["tool_calls"], 0)

    def test_timeout_stops_command_tree_including_inherited_pipes(self):
        from process_ops import run_capture
        code = "import subprocess,sys,time;subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)']);time.sleep(30)"
        started = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            run_capture([sys.executable, "-c", code], timeout=0.5)
        self.assertLess(time.monotonic()-started, 9)

    def test_streamable_http_handshake_uses_local_sdk_fixture(self):
        try:
            version = importlib.metadata.version("mcp")
        except importlib.metadata.PackageNotFoundError:
            self.skipTest("Optional MCP SDK")
        if not (2, 3) <= tuple(map(int, version.split(".")[:2])) < (3, 0):
            self.skipTest("Optional MCP SDK 2.3.x")
        from mcp_health import probe_server
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        fixture = Path(__file__).parent / "fixtures/mcp-health-server.py"
        server = subprocess.Popen([sys.executable, str(fixture), "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic()+10
            while True:
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                        break
                except OSError:
                    if time.monotonic() > deadline or server.poll() is not None:
                        self.fail("Local MCP fixture did not start")
                    time.sleep(0.1)
            result = probe_server({"enabled": True, "transport": {"type": "streamable_http", "url": f"http://127.0.0.1:{port}/mcp"}}, PACKAGE)
            self.assertEqual(result["connection"], "connected", result)
            self.assertEqual(result["tool_calls"], 0)
        finally:
            server.terminate()
            server.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
