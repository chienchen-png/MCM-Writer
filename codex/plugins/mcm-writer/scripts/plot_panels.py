"""Native figure composition, diagnostics, attribution panels, and spatial plots."""
import json
import math
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from plot_catalog import get_type
from plot_draw import COLORS, draw, style_axis, shap_panel, color_norm
from plot_values import vector, labels, shap_data, prediction, prediction_metrics, field_data

LAYOUTS = {
    "double": [["a", "b"]], "triple": [["a", "b", "c"]],
    "main-side": [["a", "a", "b"], ["a", "a", "c"]],
    "grid-2x2": [["a", "b"], ["c", "d"]],
    "top-two-bottom": [["a", "b"], ["c", "c"]],
    "main-three": [["a", "a", "b"], ["a", "a", "c"], ["a", "a", "d"]],
    "vertical": [["a"], ["b"]],
    "grid-2x3": [["a", "b", "c"], ["d", "e", "f"]],
    "main-grid": [["a", "a", "b", "c"], ["a", "a", "d", "e"], ["a", "a", "f", "g"]],
}
NATIVE = {"diagnostics", "prediction-series", "dependence", "shap-heatmap", "shap-grid", "shap-three",
          "choropleth", "grid-map", "spatial-points", "map-pair"}


def size(options, default_height=110):
    width, height = float(options.get("width_mm", 180)), float(options.get("height_mm", default_height))
    if not 40 <= width <= 600 or not 30 <= height <= 600:
        raise ValueError("Figure width/height must be within 40..600 / 30..600 mm")
    return width/25.4, height/25.4


def tag(ax, letter, caption=""):
    ax.set_title(f"({letter}) {caption}".rstrip(), loc="left", fontsize=9, pad=8)


def shared_semantics(panels, axis):
    keys = (axis+"_quantity", axis+"_unit", axis+"scale") if axis != "color" else ("color_quantity", "color_unit", "color_scale")
    signatures = []
    for panel in panels:
        options = panel.get("options", {})
        if not options.get(keys[0]) or keys[1] not in options:
            raise ValueError(f"Shared {axis} requires explicit quantity and unit on every panel")
        signatures.append(tuple(options.get(key, "linear") for key in keys))
    if len(set(signatures)) != 1:
        raise ValueError(f"Shared {axis} panels differ in quantity, unit, or transform")


def composite(spec):
    options = spec.get("options", {})
    panels = spec["panels"]
    layout = spec.get("layout", "double")
    if layout not in LAYOUTS:
        raise ValueError("Unknown native layout " + layout)
    cells = list(dict.fromkeys(key for row in LAYOUTS[layout] for key in row))
    if len(cells) != len(panels):
        raise ValueError(f"Layout {layout} requires {len(cells)} panels")
    for axis, flag in (("x", "sharex"), ("y", "sharey"), ("color", "shared_color")):
        if options.get(flag):
            shared_semantics(panels, axis)
    engines = [get_type(panel["type"], panel.get("project", spec.get("project")))["engine"] for panel in panels]
    for panel in panels:
        if panel["type"] == "D5.4" and "event" not in {**options, **panel.get("options", {})}:
            raise ValueError("D5.4 requires options.event; use N1 for an unmarked time series")
    if any(engine in NATIVE or engine == "radial" for engine in engines):
        raise ValueError("Nested native/polar panels should be generated independently and assembled as SVGs")
    norm = None
    if options.get("shared_color"):
        if any(engine != "field" for engine in engines):
            raise ValueError("Shared color composition currently requires field panels")
        merged = np.concatenate([field_data(panel["values"])[2].ravel() for panel in panels])
        maps = {panel.get("options", {}).get("cmap", "RdBu_r") for panel in panels}
        if len(maps) != 1:
            raise ValueError("Shared color panels require identical colormaps")
        normalizations = [{key: panel.get("options", {}).get(key, options.get(key))
                           for key in ("vmin", "vmax", "center")} for panel in panels]
        if any(value != normalizations[0] for value in normalizations[1:]):
            raise ValueError("Shared color panels require identical explicit limits and center")
        norm = color_norm(merged, {**options, **panels[0].get("options", {})})
    fig, axes = plt.subplot_mosaic(LAYOUTS[layout], figsize=size(options), layout="constrained",
                                  sharex=bool(options.get("sharex")), sharey=bool(options.get("sharey")))
    artist = None
    for key, panel, engine in zip(cells, panels, engines):
        panel_options = {**options, **panel.get("options", {})}
        if norm:
            panel_options.update({"_norm": norm, "_shared_color": True})
        artist = draw(axes[key], engine, panel["values"], panel_options)
        tag(axes[key], key, panel.get("caption", ""))
    if norm:
        bar = fig.colorbar(artist, ax=list(axes.values()), fraction=0.035, pad=0.025)
        first = panels[0].get("options", {})
        bar.set_label(first.get("color_label", first["color_quantity"] + " / " + first["color_unit"]))
    return fig


def attribution(spec, engine):
    data, options = spec["values"], spec.get("options", {})
    values, features, names = shap_data(data)
    importance = np.mean(np.abs(values), axis=0)
    order = np.argsort(importance)[::-1]
    selected = order[:min(len(order), int(options.get("top_k", 6)))]
    if not len(selected):
        raise ValueError("top_k must select at least one feature")
    if engine == "shap-heatmap":
        fig, axes = plt.subplots(2, 1, figsize=size(options), layout="constrained", sharex=True,
                                 gridspec_kw={"height_ratios": [1, 3]})
        output = vector(data, "model_output", len(values))
        axes[0].plot(output, color=COLORS[1], linewidth=1)
        axes[0].set_ylabel("Model output")
        extent = max(float(np.abs(values).max()), 1e-12)
        image = axes[1].imshow(values[:, order].T, aspect="auto", cmap="RdBu_r", vmin=-extent, vmax=extent)
        axes[1].set_yticks(range(len(order)), np.asarray(names)[order])
        axes[1].set_xlabel("Observation (input order)")
        fig.colorbar(image, ax=list(axes), label="Contribution", fraction=0.04)
        for key, ax in zip("ab", axes):
            tag(ax, key)
        return fig
    if engine == "shap-three":
        fig, axes = plt.subplots(1, 3, figsize=size(options), layout="constrained",
                                 gridspec_kw={"width_ratios": [1, 1.6, 1.25]})
        draw(axes[0], "importance", {"value": importance, "labels": names}, {"xlabel": "Mean |contribution|"})
        shap_panel(axes[1], data, options)
        if importance.sum() <= 0:
            axes[2].text(0.5, 0.5, "All contributions are zero", ha="center", transform=axes[2].transAxes)
            axes[2].set_axis_off()
        else:
            draw(axes[2], "ring", {"value": importance, "labels": names}, {})
        for key, ax in zip("abc", axes):
            tag(ax, key)
        return fig
    columns = min(2, len(selected))
    rows = math.ceil(len(selected)/columns)
    fig = plt.figure(figsize=size(options, 140 if rows > 2 else 110), layout="constrained")
    if engine == "shap-grid":
        outer = fig.add_gridspec(1, 2, width_ratios=[1.25, 2])
        main = fig.add_subplot(outer[0, 0])
        shap_panel(main, data, options)
        tag(main, "a", "Global attribution")
        grid = outer[0, 1].subgridspec(rows, columns)
        offset = 1
    else:
        grid = fig.add_gridspec(rows, columns)
        offset = 0
    for index, col in enumerate(selected):
        ax = fig.add_subplot(grid[index//columns, index % columns])
        x, y = features[:, col], values[:, col]
        ax.scatter(x, y, c=COLORS[index % len(COLORS)], s=9, alpha=0.45, linewidths=0)
        if options.get("smooth", False):
            from statsmodels.nonparametric.smoothers_lowess import lowess
            fraction = float(options.get("smooth_fraction", 0.5))
            if not 0 < fraction <= 1:
                raise ValueError("smooth_fraction must lie in (0,1]")
            fitted = lowess(y, x, frac=fraction, return_sorted=True)
            ax.plot(fitted[:, 0], fitted[:, 1], color="#345B57", linewidth=1.6)
        ax.axhline(0, color="#999999", linestyle="--", linewidth=0.7)
        style_axis(ax, {"xlabel": names[col], "ylabel": "Contribution"})
        tag(ax, chr(97+index+offset))
    return fig


def diagnostics(spec, engine):
    data, options = spec["values"], spec.get("options", {})
    actual, predicted = prediction(data)
    residual = predicted-actual
    fig, axes = plt.subplots(2, 2, figsize=size(options, 125), layout="constrained")
    draw(axes[0, 0], "fit", data, {"xlabel": "Observed", "ylabel": "Predicted"})
    if engine == "prediction-series":
        x = vector(data, "x", len(actual)) if "x" in data else np.arange(len(actual))
        axes[0, 1].plot(x, actual, color=COLORS[0], label="Observed", linewidth=1)
        axes[0, 1].plot(x, predicted, color=COLORS[1], label="Predicted", linewidth=1)
        axes[0, 1].legend(frameon=False)
        style_axis(axes[0, 1], {"xlabel": options.get("sequence_label", "Observation (input order)"), "ylabel": options.get("value_label", "Value")})
    else:
        axes[0, 1].scatter(predicted, residual, color=COLORS[0], s=12, alpha=0.5)
        axes[0, 1].axhline(0, color="#999999", linestyle="--", linewidth=0.8)
        style_axis(axes[0, 1], {"xlabel": "Predicted", "ylabel": "Prediction - observed"})
    axes[1, 0].hist(residual, bins=options.get("bins", "auto"), color=COLORS[1], alpha=0.75, edgecolor="white")
    style_axis(axes[1, 0], {"xlabel": "Prediction - observed", "ylabel": "Count"})
    categories = np.asarray(labels(data, "group", len(actual)) if "group" in data else ["All"]*len(actual))
    group_names = list(dict.fromkeys(categories))
    values = [prediction_metrics(actual[categories == name], predicted[categories == name])["rmse"] for name in group_names]
    draw(axes[1, 1], "performance", {"value": values, "labels": group_names}, {"xlabel": "RMSE"})
    for letter, ax in zip("abcd", axes.ravel()):
        tag(ax, letter)
    return fig


def geo_frame(spec, value_key="value"):
    import geopandas as gpd
    data, options = spec["values"], spec.get("options", {})
    if spec.get("geojson"):
        geometry = json.loads(Path(spec["geojson"]).read_text(encoding="utf-8-sig"))
    else:
        geometry = data.get("geojson")
    if not isinstance(geometry, dict) or geometry.get("type") != "FeatureCollection":
        raise ValueError("Spatial polygon figure requires authorized GeoJSON FeatureCollection")
    if not geometry.get("features"):
        raise ValueError("GeoJSON features are empty")
    id_column = options.get("geo_id_column", "id")
    features = []
    for feature in geometry["features"]:
        properties = dict(feature.get("properties") or {})
        properties.setdefault(id_column, feature.get("id"))
        if properties[id_column] is None:
            raise ValueError("Each geographic feature requires an ID")
        properties[id_column] = str(properties[id_column])
        features.append({**feature, "properties": properties})
    frame = gpd.GeoDataFrame.from_features(features, crs=options.get("geo_crs", "EPSG:4326"))
    if frame[id_column].duplicated().any() or frame.geometry.is_empty.any() or not frame.geometry.is_valid.all():
        raise ValueError("Geographic IDs must be unique and geometries valid")
    values = vector(data, value_key)
    identifiers = labels(data, "geo_id", len(values), "Region")
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("Duplicate input geographic IDs")
    lookup = dict(zip(identifiers, values))
    if set(lookup) != set(frame[id_column]):
        raise ValueError("Data IDs and GeoJSON IDs differ; explicitly subset both upstream")
    frame["_plot_value"] = frame[id_column].map(lookup)
    return frame.to_crs(options.get("projection", "EPSG:3857"))


def spatial(spec, engine):
    data, options = spec["values"], spec.get("options", {})
    if engine == "map-pair":
        fig, axes = plt.subplot_mosaic([["a", "b"], ["c", "c"]], figsize=size(options, 140), layout="constrained")
        for key, column in (("a", "value"), ("b", "value_b")):
            frame = geo_frame(spec, column)
            frame.plot(column="_plot_value", ax=axes[key], cmap="Blues" if key == "a" else "OrRd", legend=True, edgecolor="#666666", linewidth=0.5)
            axes[key].set_axis_off()
            tag(axes[key], key)
        first, second = vector(data, "value"), vector(data, "value_b")
        if len(first) != len(second):
            raise ValueError("Paired geographic values have different lengths")
        axes["c"].scatter(first, second, color=COLORS[0], s=25)
        style_axis(axes["c"], {"xlabel": options.get("first_label", "Variable A"), "ylabel": options.get("second_label", "Variable B")})
        tag(axes["c"], "c")
        return fig
    fig, ax = plt.subplots(figsize=size(options), layout="constrained")
    if engine == "choropleth":
        frame = geo_frame(spec)
        frame.plot(column="_plot_value", ax=ax, cmap=options.get("cmap", "Blues"), legend=True,
                   edgecolor="#555555", linewidth=0.5, legend_kwds={"label": options.get("color_label", "Value"), "shrink": 0.75})
        ax.set_axis_off()
    elif engine == "grid-map":
        values = vector(data, "value")
        x, y = vector(data, "x", len(values)), vector(data, "y", len(values))
        names = labels(data, "labels", len(values), "Region")
        if len(set(zip(x, y))) != len(values):
            raise ValueError("Grid geographic cells overlap")
        norm = color_norm(values, options)
        cmap = plt.get_cmap(options.get("cmap", "Blues"))
        for xx, yy, name, value in zip(x, y, names, values):
            color = cmap(norm(value))
            ax.add_patch(Rectangle((xx-0.46, yy-0.46), 0.92, 0.92, facecolor=color, edgecolor="#777777", linewidth=0.6))
            ax.text(xx, yy, name, ha="center", va="center", fontsize=8,
                    color="white" if sum(color[:3])/3 < 0.5 else "#202020")
        ax.set_xlim(x.min()-0.7, x.max()+0.7)
        ax.set_ylim(y.min()-0.7, y.max()+0.7)
        ax.set_aspect("equal")
        ax.set_axis_off()
        from matplotlib.cm import ScalarMappable
        fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), ax=ax, label=options.get("color_label", "Value"), fraction=0.04)
    else:
        from pyproj import Transformer
        lon = vector(data, "longitude")
        lat = vector(data, "latitude", len(lon))
        target_projection = options.get("projection", "EPSG:3857")
        if np.any(np.abs(lon) > 180) or np.any(np.abs(lat) > 90):
            raise ValueError("Invalid longitude or latitude")
        if target_projection.upper() == "EPSG:3857" and np.any(np.abs(lat) >= 85):
            raise ValueError("Web Mercator points require longitude within ±180 and latitude within ±85 degrees")
        transformer = Transformer.from_crs("EPSG:4326", target_projection, always_xy=True)
        x, y = transformer.transform(lon, lat)
        if not np.isfinite(x).all() or not np.isfinite(y).all():
            raise ValueError("Projection produced non-finite coordinates")
        value = vector(data, "value", len(lon)) if "value" in data else np.ones(len(lon))
        artist = ax.scatter(x, y, c=value, cmap=options.get("cmap", "Blues"), s=15, alpha=0.7)
        fig.colorbar(artist, ax=ax, label=options.get("color_label", "Value"), fraction=0.04)
        ax.set_aspect("equal", adjustable="box")
        style_axis(ax, {"xlabel": "Projected x", "ylabel": "Projected y"})
        ax.ticklabel_format(axis="both", style="sci", scilimits=(-3, 3))
    return fig


def make_figure(spec):
    if "panels" in spec:
        return composite(spec)
    item = get_type(spec["type"], spec.get("project"))
    engine, options = item["engine"], spec.get("options", {})
    if item["id"] == "D5.4" and "event" not in options:
        raise ValueError("D5.4 requires options.event; use N1 for an unmarked time series")
    if engine in ("dependence", "shap-heatmap", "shap-grid", "shap-three"):
        return attribution(spec, engine)
    if engine in ("diagnostics", "prediction-series"):
        return diagnostics(spec, engine)
    if engine in ("choropleth", "grid-map", "spatial-points", "map-pair"):
        return spatial(spec, engine)
    fig = plt.figure(figsize=size(options), layout="constrained")
    ax = fig.add_subplot(111, projection="polar" if engine == "radial" else None)
    draw(ax, engine, spec["values"], options)
    return fig
