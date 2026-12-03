import hashlib
import json
import os
import subprocess
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import time
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1] / "plugins/mcm-writer"
sys.path.insert(0, str(PACKAGE / "scripts"))
from compose_figure import compose
from workspace import discover
from inspect_svg import inspect_svg
from build_tex import log_issues
from check_revision import check_revision


def run(*args, success=True):
    result = subprocess.run([sys.executable, str(PACKAGE / "scripts/workspace.py"), *map(str, args)],
                            env={**os.environ, "PYTHONIOENCODING": "utf-8"}, capture_output=True, encoding="utf8")
    if success and result.returncode:
        raise AssertionError(result.stderr)
    if not success and not result.returncode:
        raise AssertionError("expected failure")
    return result.stdout.strip()


class Workflows(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve() / "含 空格"
        self.base.mkdir()

    def test_init_resume_and_custom_resources(self):
        root = Path(json.loads(run("init", self.base, "--track", "A"))["root"])
        main = root / "LaTeX正文/main.tex"
        self.assertEqual(main.read_bytes(), (PACKAGE / "assets/latex/main.tex").read_bytes())
        self.assertFalse((root / "LaTeX正文/cumcmthesis.cls").exists())
        main.write_text("队员自定义模板", encoding="utf8")
        run("init", root / "建模思路")
        self.assertEqual(main.read_text(encoding="utf8"), "队员自定义模板")
        key = "writing/A题.md"
        copy = Path(run("resource", root, "--key", key))
        copy.write_text("队伍约定", encoding="utf8")
        run("resource", root, "--key", key)
        self.assertEqual(copy.read_text(encoding="utf8"), "队伍约定")
        run("resource", root, "--key", "../plugin.json", success=False)
        run("library", root, "--kind", "范文", "--source", self.base)
        self.assertEqual(json.loads(run("status", root))["libraries"]["范文"], str(self.base))

    def test_adopt_and_ambiguous_chapters(self):
        docs = self.base / "论文草稿/分章节"
        docs.mkdir(parents=True)
        names = ["候选甲.md", "候选乙.md"]
        for name in names:
            (docs / name).write_text("# 问题三模型的建立与求解\n手加冒号：", encoding="utf8")
        run("adopt", self.base)
        result = discover(self.base)
        self.assertEqual(len(result["Q3"]["markdown"]), 2)
        self.assertFalse((self.base / "数学建模").exists())
        current = result["Q3"]["markdown"][0]
        run("bind", self.base, "Q3", "--current", current)
        self.assertEqual(json.loads(run("status", docs))["questions"]["Q3"]["current"], current)
        self.assertEqual((docs / names[0]).read_text(encoding="utf8").splitlines()[-1], "手加冒号：")
        run("bind", self.base, "Q3", "--current", "../other.tex", success=False)

    def test_adopt_does_not_register_unselected_neighbor_libraries(self):
        knowledge = self.base.parent / "知识库"
        (knowledge / "文献库/范文存档").mkdir(parents=True)
        (knowledge / "模板与规范/范文模板").mkdir(parents=True)
        (self.base / "LaTeX正文").mkdir()
        result = json.loads(run("adopt", self.base))
        self.assertEqual(result["libraries"], {})
        run("library", self.base, "--kind", "范文", "--source", knowledge / "文献库/范文存档")
        self.assertIn("范文", json.loads(run("status", self.base))["libraries"])

    def test_cli_json_uses_utf8_on_non_chinese_windows(self):
        result = subprocess.run([sys.executable, str(PACKAGE / "scripts/workspace.py"), "init", str(self.base)],
                                env={**os.environ, "PYTHONUTF8": "0", "PYTHONIOENCODING": "cp1252"},
                                capture_output=True, encoding="utf8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["root"], str(self.base / "数学建模"))

    def test_workspace_rejects_mutations_inside_installed_package(self):
        from workspace import main
        package = self.base / "installed-plugin"
        assets = package / "assets"
        assets.mkdir(parents=True)
        cases = (("init", package), ("adopt", assets),
                 ("library", assets, "--kind", "范文", "--source", self.base))
        with patch("workspace.ASSETS", assets):
            for args in cases:
                with self.subTest(action=args[0]), patch.object(sys, "argv", ["workspace.py", *map(str, args)]):
                    with self.assertRaisesRegex(ValueError, "安装包"):
                        main()
        self.assertEqual(list(package.iterdir()), [assets])
        self.assertEqual(list(assets.iterdir()), [])

    def test_explicit_nested_adoption_and_directory_resources(self):
        parent = Path(json.loads(run("init", self.base))["root"])
        child = parent / "另一个赛题"
        child.mkdir()
        self.assertEqual(json.loads(run("adopt", child))["root"], str(child))
        self.assertTrue((child / ".mcm/project.json").is_file())
        resource = Path(run("resource", parent, "--key", "latex"))
        self.assertTrue((resource / "main.tex").is_file())
        self.assertTrue((resource / "chapter/body.tex").is_file())
        (resource / "main.tex").write_text("队员的主文件", encoding="utf8")
        (resource / "chapter/body.tex").unlink()
        run("resource", parent, "--key", "latex")
        self.assertTrue((resource / "chapter/body.tex").is_file())
        self.assertEqual((resource / "main.tex").read_text(encoding="utf8"), "队员的主文件")
        run("resource", parent, "--key", "mcmplot")
        library = self.base / "自己的风格"
        library.mkdir()
        (library / "A题.md").write_text("队伍的长模板", encoding="utf8")
        run("library", parent, "--kind", "风格", "--source", library)
        self.assertEqual(Path(run("resolve", parent, "--key", "writing/A题.md")).read_text(encoding="utf8"), "队伍的长模板")
        self.assertFalse((parent / "项目资源/writing/A题.md").exists())

    def test_bind_preserves_metadata_and_concurrent_registrations(self):
        root = Path(json.loads(run("init", self.base))["root"])
        state = root / ".mcm/project.json"
        data = json.loads(state.read_text(encoding="utf8"))
        data["questions"]["Q1"] = {"model": "建模思路/第一问.md"}
        state.write_text(json.dumps(data), encoding="utf8")
        run("bind", root, "Q1", "--current", "LaTeX正文/main.tex")
        command = [sys.executable, str(PACKAGE / "scripts/workspace.py"), "bind", str(root)]
        workers = [subprocess.Popen([*command, "Q"+str(n), "--current", "LaTeX正文/main.tex"],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE) for n in (2, 3)]
        for worker in workers:
            _, error = worker.communicate(timeout=15)
            self.assertEqual(worker.returncode, 0, error)
        final = json.loads(state.read_text(encoding="utf8"))
        self.assertEqual(final["questions"]["Q1"]["model"], "建模思路/第一问.md")
        self.assertTrue({"Q1", "Q2", "Q3"} <= final["questions"].keys())

    def test_retry_interrupted_setup_and_future_state(self):
        root = self.base / "数学建模"
        (root / ".mcm").mkdir(parents=True)
        state = {"version": 1, "setup": {"class_file": ""}}
        state_file = root / ".mcm/project.json"
        state_file.write_text(json.dumps(state), encoding="utf8")
        main = root / "LaTeX正文/main.tex"
        main.parent.mkdir()
        main.write_text("已经编辑的主文档", encoding="utf8")
        run("init", root)
        self.assertEqual(main.read_text(encoding="utf8"), "已经编辑的主文档")
        self.assertTrue((main.parent / "chapter/body.tex").is_file())
        self.assertNotIn("setup", json.loads(state_file.read_text(encoding="utf8")))
        state_file.write_text('{"version": 999}', encoding="utf8")
        original = state_file.read_bytes()
        run("init", root, success=False)
        self.assertEqual(state_file.read_bytes(), original)

    def test_three_panels_and_targeted_update(self):
        src = self.base / "原件.svg"
        src.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 8"><circle cx="4" cy="4" r="3"/></svg>', encoding="utf8")
        digest = hashlib.sha256(src.read_bytes()).digest()
        output = self.base / "成图.drawio"
        compose(output, "main-side", [(letter, src, "原短标题") for letter in "abc"])
        def cells():
            return {e.get("id"): ET.tostring(e) for e in ET.parse(output).iter("mxCell")}
        before = cells()
        compose(output, "main-side", [("c", src, "新标题")])
        after = cells()
        self.assertEqual([k for k in before if before[k] != after[k]], ["caption-c"])
        self.assertEqual(digest, hashlib.sha256(src.read_bytes()).digest())
        original = output.read_bytes()
        src.write_text('<svg viewBox="0 0 10 0"/>', encoding="utf8")
        with self.assertRaises(ValueError):
            compose(output, "main-side", [("c", src, "bad")])
        self.assertEqual(output.read_bytes(), original)
        self.assertEqual(len(list(self.base.iterdir())), 2)

    def test_concurrent_panel_updates_keep_both_edits(self):
        src = self.base / "data.svg"
        src.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"/>', encoding="utf8")
        output = self.base / "figure.drawio"
        compose(output, "main-side", [(char, src, "original") for char in "abc"])
        parse = ET.parse
        def delayed_parse(path):
            tree = parse(path)
            if Path(path) == output:
                time.sleep(0.2)
            return tree
        with patch("compose_figure.ET.parse", side_effect=delayed_parse), ThreadPoolExecutor() as pool:
            futures = [pool.submit(compose, output, "main-side", [(char, src, "updated-"+char)]) for char in "ab"]
            for result in futures:
                result.result(timeout=10)
        cells = {cell.get("id"): cell for cell in ET.parse(output).iter("mxCell")}
        self.assertIn("updated-a", cells["caption-a"].get("value"))
        self.assertIn("updated-b", cells["caption-b"].get("value"))
        self.assertIn("original", cells["caption-c"].get("value"))

    def test_gallery_links_and_skills(self):
        import re
        root = PACKAGE / "assets"
        for ref in re.findall(r"\]\(([^)]+)\)", (root / "gallery.md").read_text(encoding="utf8")):
            self.assertTrue((root / ref).is_file(), ref)
        self.assertEqual(len(list((root / "figures").glob("*.drawio"))), 16)
        self.assertEqual(len(list((root / "examples").glob("*.drawio"))), 12)
        self.assertEqual(len(list((PACKAGE / "modules").glob("*/SKILL.md"))), 5)
        self.assertTrue((PACKAGE / "SKILL.md").is_file())
        for path in (root / "figures").glob("*.drawio"):
            self.assertTrue((root / "previews" / path.with_suffix(".png").name).is_file())
            self.assertGreater(len(list(ET.parse(path).iter("mxCell"))), 2)

    def test_single_tex_template_and_packaged_branding(self):
        self.assertFalse((PACKAGE / "assets/competition/main.tex").exists())
        interface = {"composerIcon": "./assets/branding/icon.png", "logo": "./assets/branding/icon.png"}
        if (PACKAGE / "plugin.json").is_file():
            interface = json.loads((PACKAGE / "plugin.json").read_text(encoding="utf8"))["extensions"]["com.openai"]["interface"]
        for key in ("composerIcon", "logo"):
            asset = PACKAGE / interface[key]
            data = asset.read_bytes()
            self.assertLessEqual(len(data), 5 * 1024 * 1024)
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            width, height = struct.unpack(">II", data[16:24])
            self.assertEqual(width, height)
            self.assertTrue(48 <= width <= 4096)
        cover = PACKAGE / "assets/branding/cover.png"
        width, height = struct.unpack(">II", cover.read_bytes()[16:24])
        self.assertAlmostEqual(width / height, 16 / 9, delta=0.01)

    def test_nonoverlapping_panels_and_project_layout_override(self):
        root = Path(json.loads(run("init", self.base))["root"])
        template = Path(run("resource", root, "--key", "layouts/main-side.drawio"))
        tree = ET.parse(template)
        boxes = []
        for node in tree.iter("mxGeometry"):
            box = tuple(float(node.get(key, 0)) for key in ("x", "y", "width", "height"))
            for x, y, width, height in boxes:
                left, top, w, h = box
                self.assertFalse(left < x+width and x < left+w and top < y+height and y < top+h)
            boxes.append(box)
        tree.find(".//mxCell[@id='panel-a']/mxGeometry").set("width", "500")
        tree.write(template, encoding="utf-8")
        src = self.base / "square.svg"
        src.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"/>', encoding="utf8")
        output = root / "论文草稿/图表/组合.drawio"
        compose(output, "main-side", [(char, src, "短标题") for char in "abc"])
        self.assertEqual(ET.parse(output).find(".//mxCell[@id='panel-a']/mxGeometry").get("width"), "500")

    def test_svg_failures_and_revision_boundary(self):
        path = self.base / "axis.svg"
        path.write_text(r'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"><text x="20" y="130">t/h</text><text>\frac{1}{2}</text></svg>', encoding="utf8")
        issues = inspect_svg(path, ["kg/kg"])
        self.assertTrue(any("锚点" in s for s in issues))
        self.assertTrue(any("预期标注" in s for s in issues))
        self.assertTrue(any("TeX" in s for s in issues))
        path.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><style>circle{fill:url(\'#myfill\')}</style></svg>', encoding="utf8")
        self.assertFalse(inspect_svg(path))
        before = (Path(__file__).parent / "fixtures/precise-edit.tex").read_text(encoding="utf8")
        old = before.splitlines()
        ranges = [(n+1, n+1) for n, line in enumerate(old) if line.startswith("原句")]
        after = before.replace("原句甲。由于函数连续，因此只穿过零点一次。", "事件函数单调下降，只发生一次向下过零。").replace("原句乙。模型采用所有点小于等于阈值作为终止条件。", "根据定义确定临界时刻。")
        self.assertFalse(check_revision(before, after, ranges))
        bad = after.replace("51.0911", "50.0").replace("手动添加的冒号：", "手动添加的冒号")
        self.assertGreaterEqual(len(check_revision(before, bad, ranges)), 3)
        self.assertTrue(log_issues("Please (re)run Biber"))
        self.assertTrue(log_issues("LaTeX Warning: Rerun to get cross-references right."))
        self.assertTrue(log_issues("LaTeX Warning: There were multiply-defined labels."))


if __name__ == "__main__":
    unittest.main()
