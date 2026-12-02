"""Axes-level rendering for the indexed scientific data structures."""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize, TwoSlopeNorm, LogNorm
from matplotlib.patches import FancyArrowPatch, Rectangle
from plot_values import vector, matrix, labels, groups, shap_data, prediction, prediction_metrics, field_data

COLORS = ["#527D92", "#B56552", "#548A78", "#9B855B", "#7F7796", "#5A9399"]


def style_axis(ax, options):
    ax.set_xlabel(options.get("xlabel", ""))
    ax.set_ylabel(options.get("ylabel", ""))
    for side in ("top", "right"):
        if side in ax.spines:
            ax.spines[side].set_visible(False)
    ax.tick_params(direction="out", length=3, width=0.7)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#E6E6E6", linewidth=0.5)
    for name, setter in (("xlim", ax.set_xlim), ("ylim", ax.set_ylim)):
        if name in options:
            setter(*options[name])
    for name, setter in (("xscale", ax.set_xscale), ("yscale", ax.set_yscale)):
        if name in options:
            setter(options[name])


def legend_once(ax):
    handles, names = ax.get_legend_handles_labels()
    if names:
        unique = dict(zip(names, handles))
        ax.legend(unique.values(), unique.keys(), loc="best", frameon=False)


def color_norm(values, options):
    low = float(options.get("vmin", np.min(values)))
    high = float(options.get("vmax", np.max(values)))
    if not np.isfinite([low, high]).all():
        raise ValueError("Color limits must be finite")
    if options.get("color_scale", "linear") not in ("linear", "log"):
        raise ValueError("color_scale must be linear or log")
    if low > high:
        raise ValueError("vmin exceeds vmax")
    if low == high:
        high = low + max(1.0, abs(low) * 0.01)
    if options.get("color_scale") == "log":
        if np.min(values) <= 0 or low <= 0:
            raise ValueError("Log color requires strictly positive values")
        return LogNorm(low, high)
    if "center" in options:
        center = float(options["center"])
        if not np.isfinite(center) or not low < center < high:
            raise ValueError("Diverging color center must lie strictly between limits")
        return TwoSlopeNorm(center, low, high)
    return Normalize(low, high)


def add_colorbar(ax, mappable, options):
    if not options.get("_shared_color"):
        bar = ax.figure.colorbar(mappable, ax=ax, fraction=0.045, pad=0.035)
        bar.set_label(options.get("color_label", options.get("color_unit", "Value")))


def raincloud(ax, data, options):
    values = vector(data, "value")
    categories = groups(data, len(values))
    names = list(dict.fromkeys(categories))
    rng = np.random.default_rng(options.get("jitter_seed", 42))
    for index, name in enumerate(names):
        values_i = values[categories == name]
        color = COLORS[index % len(COLORS)]
        if len(values_i) > 1 and np.ptp(values_i) > 0:
            parts = ax.violinplot([values_i], positions=[index + 0.25], widths=0.5,
                                  showextrema=False, bw_method=options.get("bandwidth"))
            for body in parts["bodies"]:
                body.get_paths()[0].vertices[:, 0] = np.maximum(body.get_paths()[0].vertices[:, 0], index + 0.25)
                body.set_facecolor(color)
                body.set_edgecolor(color)
                body.set_alpha(0.4)
        ax.boxplot([values_i], positions=[index-0.2], widths=0.16, showfliers=False,
                   patch_artist=True, boxprops={"facecolor": "#ECECEC", "edgecolor": "#555555"},
                   medianprops={"color": color, "linewidth": 1.5})
        ax.scatter(index + rng.uniform(-0.07, 0.07, len(values_i)), values_i,
                   color=color, s=8, alpha=0.55, linewidths=0)
    ax.set_xticks(range(len(names)), names)
    ax.set_xlim(-0.55, len(names)-0.35)
    return None


def density(ax, data, options):
    x, y = vector(data, "x"), vector(data, "y")
    if len(x) != len(y):
        raise ValueError("x and y length mismatch")
    if options.get("variant", "hexbin") == "kde":
        from scipy.stats import gaussian_kde
        if len(x) < 3 or np.linalg.matrix_rank(np.cov([x, y])) < 2:
            raise ValueError("2-D KDE requires at least three non-collinear observations")
        kde = gaussian_kde(np.vstack([x, y]), bw_method=options.get("bandwidth"))
        xx, yy = np.meshgrid(np.linspace(x.min(), x.max(), 70), np.linspace(y.min(), y.max(), 70))
        zz = kde(np.vstack([xx.ravel(), yy.ravel()])).reshape(xx.shape)
        artist = ax.contourf(xx, yy, zz, levels=8, cmap=options.get("cmap", "Blues"))
    else:
        artist = ax.hexbin(x, y, gridsize=options.get("gridsize", 24), mincnt=1,
                           cmap=options.get("cmap", "Blues"))
    add_colorbar(ax, artist, options)
    return artist


def correlation(ax, data, options, links=False):
    values = matrix(data, "matrix")
    n = len(values)
    if values.shape != (n, n) or not np.allclose(values, values.T, atol=1e-8) or np.max(np.abs(values)) > 1+1e-8:
        raise ValueError("Correlation matrix must be square, symmetric, and lie in [-1, 1]")
    names = labels(data, "labels", n)
    display = np.ma.masked_where(np.triu(np.ones_like(values), 1).astype(bool), values)
    artist = ax.imshow(display, cmap=options.get("cmap", "RdBu"), vmin=-1, vmax=1)
    ax.set_xticks(range(n), names, rotation=45, ha="right")
    ax.set_yticks(range(n), names)
    ax.grid(False)
    if n <= 12:
        for row in range(n):
            for col in range(row+1):
                ax.text(col, row, f"{values[row, col]:.2f}", ha="center", va="center",
                        fontsize=7, color="white" if abs(values[row, col]) > 0.65 else "#282828")
    if links:
        edges = data.get("links", [])
        if not isinstance(edges, list):
            raise ValueError("links must be a list of source/target/weight records")
        targets = list(dict.fromkeys(str(edge["target"]) for edge in edges))
        for edge in edges:
            source = edge["source"]
            source = names.index(source) if isinstance(source, str) else int(source)
            if not 0 <= source < n:
                raise ValueError("Link source is outside matrix")
            target = targets.index(str(edge["target"]))
            y = (target+0.5) * n / max(1, len(targets))-0.5
            weight = float(edge["weight"])
            if not np.isfinite(weight):
                raise ValueError("Link weight must be finite")
            ax.add_patch(FancyArrowPatch((source, source), (n+1, y), arrowstyle="-",
                                         connectionstyle="arc3,rad=-0.12", linewidth=0.6+min(abs(weight), 3)*2,
                                         color=COLORS[target % len(COLORS)], zorder=3))
        for target, name in enumerate(targets):
            y = (target+0.5)*n/max(1, len(targets))-0.5
            ax.scatter(n+1, y, color=COLORS[target % len(COLORS)], s=28, zorder=4)
            ax.text(n+1.2, y, name, va="center", fontsize=8)
        ax.set_xlim(-0.5, n+max(2, options.get("link_label_space", 3)))
    add_colorbar(ax, artist, {**options, "color_label": "Correlation"})
    return artist


def forest(ax, data, options):
    if not options.get("interval_kind"):
        raise ValueError("Forest plot requires options.interval_kind (CI/SE/range and level)")
    estimates = vector(data, "estimate")
    low = vector(data, "lower", len(estimates))
    high = vector(data, "upper", len(estimates))
    if np.any(low > high):
        raise ValueError("Interval lower bound exceeds upper bound")
    names = labels(data, "labels", len(estimates), "Estimate")
    y = np.arange(len(estimates))[::-1]
    ax.axvline(options.get("reference", 0), color="#969696", linewidth=0.8, linestyle="--")
    ax.hlines(y, low, high, color=COLORS[0], linewidth=1.6)
    ax.scatter(estimates, y, color=COLORS[1], s=22, zorder=3)
    ax.scatter(np.concatenate([low, high]), np.tile(y, 2), marker="|", color=COLORS[0], s=35)
    ax.set_yticks(y, names)
    ax.margins(x=0.15, y=0.15)


def volcano(ax, data, options):
    effect = vector(data, "effect")
    p = vector(data, "p", len(effect))
    if np.any(p <= 0) or np.any(p > 1):
        raise ValueError("p must be in (0,1]; declare a precision floor upstream for zero p values")
    if not {"effect_threshold", "p_threshold", "p_kind"} <= set(options):
        raise ValueError("Volcano requires explicit effect_threshold, p_threshold, and p_kind")
    if options["p_kind"] not in ("raw", "adjusted") or options["p_kind"] == "adjusted" and not options.get("adjustment_method"):
        raise ValueError("Declare raw/adjusted p values and the adjustment method when applicable")
    effect_limit, p_limit = float(options["effect_threshold"]), float(options["p_threshold"])
    if effect_limit <= 0 or not 0 < p_limit < 1:
        raise ValueError("Invalid volcano thresholds")
    significance = -np.log10(p)
    colors = np.where((p < p_limit) & (effect < -effect_limit), COLORS[0],
                      np.where((p < p_limit) & (effect > effect_limit), COLORS[1], "#C9C9C9"))
    ax.scatter(effect, significance, c=colors, s=14, alpha=0.7, linewidths=0)
    ax.axhline(-np.log10(p_limit), color="#888888", linewidth=0.8, linestyle="--")
    for x in [-effect_limit, effect_limit]:
        ax.axvline(x, color="#888888", linewidth=0.8, linestyle="--")
    if not options.get("ylabel"):
        ax.set_ylabel(r"$-\log_{10}(p)$")
    for spine in ax.spines.values():
        spine.set_visible(True)


def trend(ax, data, options):
    x = vector(data, "x")
    y = vector(data, "y", len(x), missing=True)
    category = groups(data, len(x))
    names = list(dict.fromkeys(category))
    if ("lower" in data) != ("upper" in data):
        raise ValueError("Both lower and upper interval fields are required")
    lower = vector(data, "lower", len(x), missing=True) if "lower" in data else None
    upper = vector(data, "upper", len(x), missing=True) if "upper" in data else None
    if lower is not None and np.any(lower > upper):
        raise ValueError("Interval lower bound exceeds upper bound")
    for index, name in enumerate(names):
        take = category == name
        order = np.argsort(x[take], kind="stable")
        xx, yy = x[take][order], y[take][order]
        color = COLORS[index % len(COLORS)]
        ax.plot(xx, yy, label=name, color=color, linewidth=1.5,
                marker="o" if options.get("markers") else None, markersize=3)
        if lower is not None:
            ax.fill_between(xx, lower[take][order], upper[take][order], color=color, alpha=0.16)
    if "event" in options:
        ax.axvline(options["event"], color="#777777", linestyle=(0, (5, 3)), linewidth=0.9)
    if len(names) > 1:
        legend_once(ax)


def lollipop(ax, data, options):
    values = vector(data, "value")
    names = labels(data, "labels", len(values))
    order = np.argsort(values)
    ax.hlines(np.arange(len(values)), 0, values[order], color="#AEBCC2", linewidth=2)
    ax.scatter(values[order], np.arange(len(values)), color=COLORS[0], s=24, zorder=3)
    ax.set_yticks(np.arange(len(values)), np.asarray(names)[order])
    ax.axvline(0, color="#999999", linewidth=0.7)


def importance(ax, data, options):
    values = vector(data, "value")
    names = labels(data, "labels", len(values))
    order = np.argsort(values)
    ax.barh(np.arange(len(values)), values[order], color=[COLORS[0] if v >= 0 else COLORS[1] for v in values[order]], height=0.65)
    ax.set_yticks(np.arange(len(values)), np.asarray(names)[order])
    ax.axvline(0, color="#999999", linewidth=0.7)


def shap_panel(ax, data, options, layered=False):
    from scipy.stats import gaussian_kde
    values, features, names = shap_data(data)
    order = np.argsort(np.mean(np.abs(values), axis=0))
    rng = np.random.default_rng(options.get("jitter_seed", 42))
    for row, col in enumerate(order):
        v, f = values[:, col], features[:, col]
        color = (f - f.min()) / (np.ptp(f) or 1)
        if len(v) > 2 and np.ptp(v) > 0:
            density_values = gaussian_kde(v)(v)
            jitter = rng.uniform(-1, 1, len(v)) * 0.32 * density_values / density_values.max()
        else:
            jitter = rng.uniform(-0.06, 0.06, len(v))
        artist = ax.scatter(v, row+jitter, c=color, cmap=options.get("cmap", "RdBu_r"), vmin=0, vmax=1,
                            s=7, alpha=0.65, linewidths=0, rasterized=len(v)*len(order) > 20000)
    ax.set_yticks(range(len(order)), np.asarray(names)[order])
    ax.axvline(0, color="#A0A0A0", linestyle="--", linewidth=0.8)
    add_colorbar(ax, artist, {**options, "color_label": "Relative feature value"})
    if layered:
        top = ax.twiny()
        top.barh(np.arange(len(order)), np.mean(np.abs(values), axis=0)[order], color="#D8D8D8", alpha=0.5, height=0.6)
        top.set_xlabel("Mean |contribution|")
        top.set_zorder(ax.get_zorder()-1)
        ax.patch.set_visible(False)
    return artist


def decomposition(ax, data, options):
    main = vector(data, "main")
    interaction = vector(data, "interaction", len(main))
    names = labels(data, "labels", len(main))
    positions = np.arange(len(main))
    ax.barh(positions, main, color=COLORS[0], label="Main")
    ax.barh(positions, interaction, left=main, color=COLORS[1], label="Interaction")
    ax.set_yticks(positions, names)
    legend_once(ax)


def interaction(ax, data, options, network=False):
    values = matrix(data, "matrix")
    if values.shape[0] != values.shape[1] or not np.allclose(values, values.T):
        raise ValueError("Interaction matrix must be square and symmetric")
    names = labels(data, "labels", len(values))
    if network:
        import networkx as nx
        graph = nx.Graph()
        graph.add_nodes_from(range(len(values)))
        threshold = options.get("edge_threshold", 0)
        for i in range(len(values)):
            for j in range(i):
                if abs(values[i, j]) > threshold:
                    graph.add_edge(i, j, weight=abs(values[i, j]))
        positions = nx.circular_layout(graph)
        nx.draw_networkx_nodes(graph, positions, ax=ax, node_color=COLORS[0], node_size=260, alpha=0.85)
        nx.draw_networkx_edges(graph, positions, ax=ax, width=[0.5+2*graph[u][v]["weight"] for u, v in graph.edges], edge_color="#9DAEB3", alpha=0.7)
        nx.draw_networkx_labels(graph, positions, labels=dict(enumerate(names)), ax=ax, font_size=8)
        ax.set_axis_off()
        ax.margins(0.2)
        return None
    artist = ax.imshow(values, cmap=options.get("cmap", "YlGnBu"), norm=color_norm(values, options))
    ax.set_xticks(range(len(values)), names, rotation=45, ha="right")
    ax.set_yticks(range(len(values)), names)
    ax.grid(False)
    add_colorbar(ax, artist, options)
    return artist


def fit(ax, data, options):
    actual, predicted = prediction(data)
    error = np.abs(predicted-actual)
    artist = ax.scatter(actual, predicted, c=error, cmap=options.get("cmap", "YlGnBu"), s=13, alpha=0.75, linewidths=0)
    low, high = min(actual.min(), predicted.min()), max(actual.max(), predicted.max())
    margin = max((high-low)*0.07, 0.01)
    low, high = low-margin, high+margin
    ax.plot([low, high], [low, high], color=COLORS[1], linewidth=1, linestyle="--")
    ax.set_xlim(low, high)
    ax.set_ylim(low, high)
    ax.set_aspect("equal", adjustable="box")
    metrics = prediction_metrics(actual, predicted)
    r2 = "n/a" if metrics["r2"] is None else f"{metrics['r2']:.3f}"
    ax.text(0.03, 0.97, f"RMSE = {metrics['rmse']:.3g}\nMAE = {metrics['mae']:.3g}\nR² = {r2}",
            va="top", transform=ax.transAxes, fontsize=8,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.85})
    add_colorbar(ax, artist, {**options, "color_label": "Absolute error"})
    return artist


def composition(ax, data, options, radial=False):
    values = vector(data, "value")
    if np.any(values < 0) or values.sum() <= 0:
        raise ValueError("Composition requires nonnegative values with positive sum")
    names = labels(data, "labels", len(values), "Category")
    if radial:
        angles = np.linspace(0, 2*np.pi, len(values), endpoint=False)
        ax.bar(angles, values, width=2*np.pi/len(values)*0.85, color=[COLORS[i % len(COLORS)] for i in range(len(values))])
        ax.set_xticks(angles, names)
    else:
        colors = [COLORS[i % len(COLORS)] for i in range(len(values))]
        if "color" in data:
            from matplotlib.cm import ScalarMappable
            color = vector(data, "color", len(values))
            norm = color_norm(color, options)
            cmap = plt.get_cmap(options.get("cmap", "Blues"))
            colors = cmap(norm(color))
            add_colorbar(ax, ScalarMappable(norm=norm, cmap=cmap), options)
        ax.pie(values, labels=names, autopct="%1.1f%%", startangle=90,
               colors=colors, textprops={"fontsize": 8},
               wedgeprops={"width": 0.4, "edgecolor": "white", "linewidth": 1.2})
        ax.set_aspect("equal")
        ax.grid(False)


def draw(ax, engine, data, options):
    style_axis(ax, options)
    artist = None
    if engine == "raincloud":
        artist = raincloud(ax, data, options)
    elif engine == "density":
        artist = density(ax, data, options)
    elif engine in ("correlation", "correlation-links"):
        artist = correlation(ax, data, options, engine == "correlation-links")
    elif engine == "forest":
        forest(ax, data, options)
    elif engine == "volcano":
        volcano(ax, data, options)
    elif engine in ("trend", "profiles", "convergence"):
        trend(ax, data, options)
        if engine == "convergence":
            if np.any(vector(data, "x") <= 0) or np.any(vector(data, "y") <= 0):
                raise ValueError("Convergence log axes require positive step and error")
            ax.set_xscale("log")
            ax.set_yscale("log")
    elif engine == "lollipop":
        lollipop(ax, data, options)
    elif engine in ("importance", "sensitivity", "performance"):
        importance(ax, data, options)
    elif engine in ("shap", "shap-layered"):
        artist = shap_panel(ax, data, options, engine == "shap-layered")
    elif engine == "decomposition":
        decomposition(ax, data, options)
    elif engine in ("interaction", "network"):
        artist = interaction(ax, data, options, engine == "network")
    elif engine == "fit":
        artist = fit(ax, data, options)
    elif engine in ("radial", "ring"):
        composition(ax, data, options, engine == "radial")
    elif engine == "field":
        x, y, z = field_data(data)
        norm = options.get("_norm") or color_norm(z, options)
        artist = ax.pcolormesh(x, y, z, shading="auto", cmap=options.get("cmap", "RdBu_r"), norm=norm, rasterized=options.get("rasterized", False))
        if options.get("contours"):
            ax.contour(x, y, z, levels=options["contours"], colors="#555555", linewidths=0.6)
        add_colorbar(ax, artist, options)
    elif engine == "pareto":
        x, y = vector(data, "x"), vector(data, "y")
        if len(x) != len(y):
            raise ValueError("Objective vector length mismatch")
        ax.scatter(x, y, color=COLORS[0], s=20, alpha=0.6, label="Candidates")
        if "is_pareto" in data:
            flags = np.asarray(data["is_pareto"])
            if flags.shape != x.shape or not np.isin(flags, [True, False, 0, 1]).all():
                raise ValueError("is_pareto requires one boolean per observation")
            flags = flags.astype(bool)
            take = np.argsort(x[flags])
            ax.plot(x[flags][take], y[flags][take], "o-", color=COLORS[1], markersize=4, label="Provided Pareto front")
        legend_once(ax)
    else:
        raise ValueError(f"{engine} requires a native multi-panel or spatial renderer")
    return artist
