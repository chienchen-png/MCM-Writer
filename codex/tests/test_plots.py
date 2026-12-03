import json
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1] / "plugins/mcm-writer"
sys.path.insert(0, str(PACKAGE / "scripts"))
from plot_catalog import load_catalog, recommend
from plot_inputs import read_spec


class PlotContracts(unittest.TestCase):
    def test_catalog_preserves_ready_recipes_and_ideas_separately(self):
        items = load_catalog()
        self.assertEqual(len(items), 65)
        self.assertEqual(sum(bool(item["engine"]) for item in items), 35)
        self.assertEqual(len({item["id"] for item in items}), len(items))
        for item in items:
            for path in item.get("previews", []) + ([item["recipe"]] if item.get("recipe") else []):
                self.assertTrue((PACKAGE / "assets/plots" / path).is_file(), path)

    def test_selection_respects_statistical_meaning(self):
        items = load_catalog()
        results = recommend(items, goal="distribution", structure="observations", numeric=1, categorical=1)
        self.assertEqual(results[0]["id"], "D1.6")
        self.assertNotIn("D4.3", [item["id"] for item in results])
        results = recommend(items, goal="screening", structure="effect-p", numeric=2)
        self.assertIn("D4.3", [item["id"] for item in results])
        results = recommend(items, goal="convergence", structure="convergence", numeric=2)
        self.assertEqual(results[0]["id"], "N4")

    def test_missing_input_never_becomes_demo(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "plot.json"
            path.write_text(json.dumps({"type": "D1.6", "data": {"path": "missing.csv"}}), encoding="utf8")
            with self.assertRaises(FileNotFoundError):
                read_spec(path)

    def test_csv_mapping_and_provenance_are_relative_to_spec(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "observations.csv").write_text("t,v\n0,2\n1,3\n", encoding="utf8")
            path = root / "plot.json"
            path.write_text(json.dumps({"type": "N1", "data": {"path": "observations.csv", "columns": {"x": "t", "y": "v"}}}), encoding="utf8")
            spec = read_spec(path)
            self.assertEqual(spec["values"]["x"], ["0", "1"])
            self.assertEqual(spec["values"]["y"], ["2", "3"])
            self.assertEqual(len(spec["provenance"]["inputs"][0]["sha256"]), 64)

    def test_csv_and_npz_reject_ambiguous_or_pickled_inputs(self):
        from plot_inputs import read_data
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            csv = root / "input.csv"
            for text in ("x,x\n1,2\n", "x,y\n1,2,3\n"):
                csv.write_text(text, encoding="utf8")
                with self.assertRaises(ValueError):
                    read_data(csv)
            csv.write_text("x,y\n1,2\n", encoding="utf8")
            with self.assertRaises(ValueError):
                read_data(csv, {"value": "absent"})
            if importlib.util.find_spec("numpy"):
                import numpy as np
                path = root / "objects.npz"
                np.savez(path, value=np.array([{"unsafe": 1}], dtype=object))
                with self.assertRaises(ValueError):
                    read_data(path)


@unittest.skipUnless(importlib.util.find_spec("matplotlib") and importlib.util.find_spec("scipy"), "Optional plotting dependencies")
class PlotRendering(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_all_nonspatial_types_accept_two_external_input_sets(self):
        from plot_demo import demo_spec
        from plot_data import render
        from inspect_svg import inspect_svg
        for item in load_catalog():
            if not item["engine"] or item["goal"] == "spatial":
                continue
            digests = []
            for seed, count in ((7, 32), (11, 49)):
                with self.subTest(type=item["id"], seed=seed):
                    spec = demo_spec(item["id"], seed, count)
                    spec["options"]["preview"] = False
                    path = self.root / "input.json"
                    path.write_text(json.dumps({key: value for key, value in spec.items() if key not in ("mode", "provenance")}), encoding="utf8")
                    supplied = read_spec(path)
                    output = self.root / f"{item['id']}-{seed}.svg"
                    report = render(supplied, output)
                    digests.append(report["data_sha256"])
                    self.assertEqual(report["mode"], "formal")
                    self.assertGreater(output.stat().st_size, 2000)
                    self.assertFalse(inspect_svg(output), item["id"])
                    self.assertFalse(report["warnings"], report["warnings"])
            self.assertEqual(len(set(digests)), 2, item["id"])

    @unittest.skipUnless(importlib.util.find_spec("geopandas") and importlib.util.find_spec("pyproj"), "Optional spatial dependencies")
    def test_spatial_types_with_authorized_synthetic_geometry(self):
        from plot_demo import demo_spec
        from plot_data import render
        for item in load_catalog():
            if item["engine"] and item["goal"] == "spatial":
                for seed, count in ((7, 24), (11, 41)):
                    spec = demo_spec(item["id"], seed, count)
                    spec["options"]["preview"] = False
                    path = self.root / "geo-input.json"
                    path.write_text(json.dumps({key: value for key, value in spec.items() if key not in ("mode", "provenance")}), encoding="utf8")
                    report = render(read_spec(path), self.root / (item["id"]+str(seed)+".svg"))
                    self.assertEqual(report["mode"], "formal")

    def test_invalid_scientific_values_preserve_previous_output(self):
        from plot_demo import demo_spec
        from plot_data import render
        output = self.root / "original.svg"
        good = demo_spec("D4.3")
        render(good, output)
        before = output.read_bytes()
        for bad_values in ({"effect": [1], "p": [0]}, {"effect": [1], "p": [1.1]}, {"effect": [float("inf")], "p": [0.1]}):
            with self.assertRaises(ValueError):
                render({**good, "values": bad_values}, output, replace=True)
            self.assertEqual(output.read_bytes(), before)
        with self.assertRaises(FileExistsError):
            render(good, output)

    def test_native_shared_color_validates_semantics(self):
        from plot_demo import demo_spec
        from plot_data import render
        first, second = demo_spec("N2"), demo_spec("N2")
        for panel in (first, second):
            panel.pop("mode", None)
            panel["options"].update({"color_quantity": "temperature", "color_unit": "K"})
        spec = {"mode": "formal", "layout": "double", "panels": [first, second], "options": {"shared_color": True, "preview": False}}
        output = self.root / "shared.svg"
        report = render(spec, output)
        self.assertEqual(report["axes"], 3)
        before = output.read_bytes()
        second["options"]["color_unit"] = "kg/kg"
        with self.assertRaises(ValueError):
            render(spec, output, replace=True)
        self.assertEqual(output.read_bytes(), before)

    def test_demo_identity_is_preserved_inside_composites(self):
        from plot_demo import demo_spec
        from plot_data import render
        panels = [demo_spec("N1"), demo_spec("N1")]
        spec = {"layout": "double", "panels": panels, "options": {"preview": False}}
        output = self.root / "composite.svg"
        report = render(spec, output)
        self.assertEqual(report["mode"], "demo")
        self.assertIn("SYNTHETIC DEMO", output.read_text(encoding="utf8"))
        with self.assertRaises(ValueError):
            render({**spec, "mode": "formal"}, output, replace=True)

    def test_statistics_contract_and_dimensions_are_checked(self):
        from plot_demo import demo_spec
        from plot_data import render
        forest = demo_spec("D4.1")
        forest["options"].pop("interval_kind")
        volcano = demo_spec("D4.3")
        volcano["options"].pop("p_kind")
        field = demo_spec("N2")
        field["values"]["z"] = [[1, 2]]
        for index, spec in enumerate((forest, volcano, field)):
            with self.subTest(case=index), self.assertRaises(ValueError):
                render(spec, self.root / f"invalid-{index}.svg")

    def test_metrics_match_known_pairs_and_invalid_arrays_fail(self):
        import numpy as np
        from plot_values import prediction_metrics, vector, shap_data
        metrics = prediction_metrics(np.array([1., 2., 3.]), np.array([1., 2., 4.]))
        self.assertAlmostEqual(metrics["rmse"], np.sqrt(1/3))
        self.assertAlmostEqual(metrics["mae"], 1/3)
        self.assertAlmostEqual(metrics["r2"], 0.5)
        self.assertIsNone(prediction_metrics(np.ones(3), np.ones(3))["r2"])
        for values in ([], [float("nan")], [float("inf")], [[1, 2]]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                vector({"value": values}, "value")
        with self.assertRaises(ValueError):
            shap_data({"shap_values": [[1, 2]], "feature_values": [[1]], "labels": ["A", "B"]})


if __name__ == "__main__":
    unittest.main()
