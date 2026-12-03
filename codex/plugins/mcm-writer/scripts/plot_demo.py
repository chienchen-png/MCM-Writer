"""Explicit synthetic examples for exercising data interfaces, never analysis results."""
import numpy as np
from plot_catalog import get_type


def demo_spec(ident, seed=42, count=320):
    item = get_type(ident)
    engine = item["engine"]
    rng = np.random.default_rng(seed)
    n, p = max(16, count), 5
    names = [f"Feature {i+1}" for i in range(p)]
    x = np.linspace(0, 10, n)
    actual = 1 + 0.7*x + np.sin(x)
    predicted = actual + rng.normal(0, 0.45, n)
    features = rng.normal(size=(n, p))
    shap = features * np.array([0.8, -0.5, 0.35, 0.25, -0.15]) + rng.normal(0, 0.12, (n, p))
    options = {"width_mm": 180, "height_mm": 110}
    if engine == "raincloud":
        values = {"value": np.concatenate([rng.normal(i*0.5, 0.6+i*0.1, n) for i in range(3)]),
                  "group": np.repeat(["Group A", "Group B", "Group C"], n)}
        options.update({"ylabel": "Value"})
    elif engine == "density":
        values = {"x": features[:, 0], "y": 0.5*features[:, 0] + rng.normal(0, 0.7, n)}
        options.update({"xlabel": "Variable A", "ylabel": "Variable B", "color_label": "Count"})
    elif engine in ("correlation", "correlation-links"):
        corr = np.corrcoef(features, rowvar=False)
        values = {"matrix": corr, "labels": names}
        if engine == "correlation-links":
            values["links"] = [{"source": names[i], "target": "Target A" if i % 2 else "Target B", "weight": 0.2+0.1*i} for i in range(p)]
    elif engine == "lollipop":
        values = {"value": [-0.6, -0.2, 0.1, 0.45, 0.7], "labels": names}
        options["xlabel"] = "Correlation"
    elif engine == "forest":
        estimates = np.array([-0.6, -0.35, 0.1, 0.3, 0.65])
        values = {"estimate": estimates, "lower": estimates-0.2, "upper": estimates+0.25, "labels": names}
        options.update({"xlabel": "Effect (supplied intervals)", "interval_kind": "synthetic demonstration intervals"})
    elif engine == "volcano":
        effect = rng.normal(0, 0.7, n)
        values = {"effect": effect, "p": np.clip(np.exp(-np.abs(effect)*4) * rng.uniform(0.05, 1, n), 1e-8, 1)}
        options["xlabel"] = "Effect"
        options.update({"effect_threshold": 0.5, "p_threshold": 0.05, "p_kind": "raw"})
    elif engine in ("trend", "profiles", "convergence"):
        first = np.exp(-x/5)
        second = np.exp(-x/3)
        if engine == "convergence":
            x = np.array([0.5, 0.25, 0.125, 0.0625, 0.03125])
            first, second = 0.8*x*x, 0.5*x
        values = {"x": np.tile(x, 2), "y": np.concatenate([first, second]),
                  "group": np.repeat(["Case A", "Case B"], len(x))}
        if engine == "trend":
            values.update({"lower": values["y"]-0.04, "upper": values["y"]+0.04})
        options.update({"xlabel": "Step size" if engine == "convergence" else "Time / h",
                        "ylabel": "Error" if engine == "convergence" else "Response"})
        if ident == "N5":
            values["x"] = np.tile(np.linspace(-20, 20, len(x)), 2)
            values["y"] = np.concatenate([np.linspace(0.96, 1.04, len(x)), np.linspace(1.2, 0.8, len(x))])
            values.pop("lower", None)
            values.pop("upper", None)
            options["xlabel"] = "Parameter change / %"
            options["ylabel"] = "Normalized response"
        if ident == "N3":
            radius = np.linspace(0, 1, len(x))
            values.update({"x": np.tile(radius, 2), "y": np.concatenate([1-0.25*radius**2, 0.6-0.3*radius**2])})
            options.update({"xlabel": "Normalized position", "ylabel": "Response"})
    elif engine in ("shap", "shap-layered", "shap-heatmap", "shap-grid", "shap-three", "dependence"):
        values = {"shap_values": shap, "feature_values": features, "labels": names,
                  "model_output": 3+shap.sum(axis=1)}
        options["xlabel"] = "Contribution"
        if engine == "shap-grid":
            options["height_mm"] = 145
        if engine == "shap-three":
            options["width_mm"] = 240
    elif engine in ("importance", "sensitivity", "performance", "radial", "ring"):
        values = {"value": [0.8, 0.65, 0.4, 0.3, 0.15], "labels": names}
        options["xlabel"] = "Value"
        if ident == "N6":
            values["value"] = [-0.85, -0.35, 0.08, 0.15, 0.4]
            options["xlabel"] = "Normalized sensitivity"
        if ident == "N7":
            values.update({"value": [1.5, 2.2, 0.85, 3.1, 1.2], "labels": [f"Method {i+1}" for i in range(p)]})
            options["xlabel"] = "Runtime / s"
    elif engine == "decomposition":
        values = {"main": [0.5, 0.35, 0.3, 0.2, 0.1], "interaction": [0.2, 0.15, 0.1, 0.12, 0.04], "labels": names}
        options["xlabel"] = "Contribution"
    elif engine in ("interaction", "network"):
        a = rng.uniform(0, 0.8, (p, p))
        values = {"matrix": (a+a.T)/2, "labels": names}
        options["edge_threshold"] = 0.4
    elif engine in ("fit", "diagnostics", "prediction-series"):
        values = {"actual": actual, "predicted": predicted, "x": x, "group": ["Training" if i < n//2 else "Test" for i in range(n)]}
        options.update({"xlabel": "Observed", "ylabel": "Predicted"})
    elif engine == "field":
        space = np.linspace(0, 2, 28)
        time = np.linspace(0, 12, 40)
        zz = np.exp(-time[None, :]/6) * (1 - 0.2*(space[:, None]/2)**2)
        values = {"x": time, "y": space, "z": zz}
        options.update({"xlabel": "Time / h", "ylabel": "Position / cm", "color_label": "Normalized response"})
    elif engine == "pareto":
        xx = rng.uniform(0.5, 5, n)
        yy = 5/xx + rng.uniform(0, 1, n)
        flags = [not np.any((xx <= xx[i]) & (yy <= yy[i]) & ((xx < xx[i]) | (yy < yy[i]))) for i in range(n)]
        values = {"x": xx, "y": yy, "is_pareto": flags}
        options.update({"xlabel": "Objective A", "ylabel": "Objective B"})
    elif engine in ("choropleth", "map-pair", "grid-map"):
        polygons = []
        ids = [str(i) for i in range(6)]
        for i in range(6):
            xx, yy = i % 3, i // 3
            polygons.append({"type": "Feature", "properties": {"id": str(i)}, "geometry": {
                "type": "Polygon", "coordinates": [[[xx, yy], [xx+0.9, yy], [xx+0.9, yy+0.9], [xx, yy+0.9], [xx, yy]]]}})
        values = {"geo_id": ids, "value": [2, 4, 3, 6, 5, 8], "value_b": [4, 3, 5, 8, 6, 9],
                  "geojson": {"type": "FeatureCollection", "features": polygons},
                  "x": [i % 3 for i in range(6)], "y": [i // 3 for i in range(6)], "labels": ["R"+i for i in ids]}
    elif engine == "spatial-points":
        values = {"longitude": rng.uniform(10, 11, n), "latitude": rng.uniform(45, 46, n), "value": rng.uniform(0, 1, n)}
    else:
        raise ValueError("No synthetic fixture for " + engine)

    def plain(value):
        if isinstance(value, np.ndarray):
            return value.tolist()
        if isinstance(value, dict):
            return {key: plain(item) for key, item in value.items()}
        return value

    factor = 1 + 0.01 * (seed % 13)
    for key in ("estimate", "lower", "upper", "value", "value_b", "main", "interaction", "y"):
        if key in values and (engine != "grid-map" or key in ("value", "value_b")):
            values[key] = np.asarray(values[key]) * factor
    if ident == "D5.4":
        options["event"] = 5
    return {"type": ident, "mode": "demo", "values": plain(values), "options": options,
            "provenance": {"kind": "synthetic demonstration", "seed": seed, "inputs": []}}
