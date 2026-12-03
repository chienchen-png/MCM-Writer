import hashlib
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "plugins/mcm-writer"
ASSETS = PACKAGE / "assets"
sys.path.insert(0, str(PACKAGE / "scripts"))
from compose_figure import compose
from plot_catalog import load_catalog


class ExpandedResources(unittest.TestCase):
    def test_every_migrated_research_resource_is_preserved(self):
        records = json.loads((ROOT / "docs/research-resource-inventory.json").read_text(encoding="utf8"))
        for record in records:
            target = ROOT / record["target"]
            if record["scope"] == "local" and not target.exists():
                continue
            self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(), record["sha256"], str(target))

    def test_logic_color_and_gray_keep_matching_geometry(self):
        colors = sorted((ASSETS / "logic/color").glob("*.drawio"))
        self.assertEqual(len(colors), 12)
        for color in colors:
            gray = ASSETS / "logic/gray" / color.name
            def geometry(path):
                return {cell.get("id"): ET.tostring(cell.find("mxGeometry"))
                        for cell in ET.parse(path).iter("mxCell") if cell.find("mxGeometry") is not None}
            self.assertEqual(geometry(color), geometry(gray), color.name)

    def test_all_nine_layouts_have_nonoverlapping_slots_and_captions(self):
        layouts = sorted((ASSETS / "layouts").glob("*.drawio"))
        self.assertEqual(len(layouts), 9)
        for path in layouts:
            tree = ET.parse(path)
            boxes = []
            for cell in tree.iter("mxCell"):
                if not cell.get("id", "").startswith(("panel-", "caption-")):
                    continue
                node = cell.find("mxGeometry")
                box = tuple(float(node.get(key, 0)) for key in ("x", "y", "width", "height"))
                for x, y, width, height in boxes:
                    left, top, w, h = box
                    self.assertFalse(left < x+width and x < left+w and top < y+height and y < top+h, path.name)
                boxes.append(box)

    def test_seven_panel_assembly_and_targeted_caption_update(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.svg"
            source.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"><path d="M 0 0 L 200 100"/></svg>', encoding="utf8")
            before_source = source.read_bytes()
            output = root / "figure.drawio"
            compose(output, "main-grid", [(letter, source, "Panel "+letter) for letter in "abcdefg"])
            def cells():
                return {cell.get("id"): ET.tostring(cell) for cell in ET.parse(output).iter("mxCell")}
            before = cells()
            compose(output, "main-grid", [("g", source, "Updated")])
            after = cells()
            self.assertEqual([key for key in before if before[key] != after[key]], ["caption-g"])
            self.assertEqual(source.read_bytes(), before_source)

    def test_project_catalog_override_and_role_aware_recommendation(self):
        from workspace import initialize, load, save
        from plot_catalog import recommend
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            state = load(root)
            initialize(root, state)
            save(root, state)
            path = root / "项目资源/plots/catalog.json"
            path.parent.mkdir(parents=True)
            raincloud = next(item for item in load_catalog() if item["id"] == "D1.6")
            path.write_text(json.dumps([{**raincloud, "name": "Team custom raincloud"}]), encoding="utf8")
            self.assertEqual(load_catalog(root)[0]["name"], "Team custom raincloud")
            choices = recommend(load_catalog(root), "distribution", "observations", 1, 2)
            self.assertTrue(choices[0]["requires_faceting"])


if __name__ == "__main__":
    unittest.main()
