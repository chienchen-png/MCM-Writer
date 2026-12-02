"""Discover figure recipes without importing plotting dependencies."""
import json
from pathlib import Path

PLOTS = Path(__file__).resolve().parents[1] / "assets/plots"


def load_catalog(project=None):
    path = PLOTS / "catalog.json"
    if project:
        from workspace import load, resolve_resource
        root = Path(project).resolve()
        path = resolve_resource(root, load(root), "plots/catalog.json")
    return json.loads(path.read_text(encoding="utf8"))


def get_type(ident, project=None):
    item = next((item for item in load_catalog(project) if item["id"] == ident), None)
    if item is None:
        raise ValueError(f"Unknown figure type {ident}; use list")
    if not item["engine"]:
        raise ValueError(f"{ident} is an indexed idea, not an executable template")
    return item


def recommend(items, goal, structure=None, numeric=None, categorical=None):
    aliases = {"分布": "distribution", "关系": "relationship", "相关": "correlation",
               "效应": "effects", "筛查": "screening", "时间": "time", "预测": "prediction",
               "归因": "attribution", "构成": "composition", "空间": "spatial",
               "时空": "spatiotemporal", "收敛": "convergence", "灵敏度": "sensitivity",
               "优化": "optimization", "性能": "performance", "剖面": "profiles"}
    goal = aliases.get(goal, goal)
    result = []
    for item in items:
        if not item["engine"] or item["goal"] != goal:
            continue
        if structure is not None and item["structure"] != structure:
            continue
        if numeric is not None and numeric < item["min_numeric"]:
            continue
        if numeric is not None and item["max_numeric"] is not None and numeric > item["max_numeric"]:
            continue
        reasons = ["goal=" + goal, "requires=" + item["structure"]]
        if numeric is not None:
            reasons.append(f"numeric variables={numeric}")
        if categorical is not None:
            reasons.append(f"grouping variables={categorical}")
        facet = categorical is not None and categorical > 1 and item["structure"] in ("observations", "time-series", "prediction")
        if facet:
            reasons.append("Multiple grouping dimensions: use explicit native facets/panels or select a comparison level")
        result.append({**item, "reasons": reasons, "requires_faceting": facet})
    return sorted(result, key=lambda item: (item["priority"] != "高", item["id"]))
