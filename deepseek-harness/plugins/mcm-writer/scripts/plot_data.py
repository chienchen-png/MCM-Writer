"""List/select data plots or render explicit data and native multi-panel figures."""
import argparse
import hashlib
import io
import importlib.metadata
import json
import sys
import warnings
from pathlib import Path
from file_ops import atomic_write, file_lock
from process_ops import configure_stdio
from plot_catalog import PLOTS, load_catalog, recommend, get_type
from plot_inputs import read_spec

PACKAGE = Path(__file__).resolve().parents[1]


def render(spec, output, replace=False):
    if spec.get("mode", "formal") not in ("formal", "demo"):
        raise ValueError("mode must be formal or demo")
    if any(panel.get("mode") == "demo" for panel in spec.get("panels", [])):
        if spec.get("mode") == "formal":
            raise ValueError("A formal composite cannot contain demo panels")
        spec = {**spec, "mode": "demo"}
    output = Path(output).resolve()
    if output.suffix.lower() != ".svg":
        raise ValueError("Primary output must be an SVG file")
    if output.is_relative_to(PACKAGE):
        raise ValueError("Render into the project, not the installed plugin package")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from plot_panels import make_figure
    sys.path.insert(0, str(PACKAGE / "assets"))
    from mcmplot.style import fig_style
    targets = {"svg": output, "metadata": output.with_suffix(".metadata.json")}
    options = spec.get("options", {})
    if options.get("preview", True):
        targets["png"] = output.with_suffix(".png")
    if options.get("pdf", False):
        targets["pdf"] = output.with_suffix(".pdf")
    source_paths = {Path(record["path"]).resolve() for record in spec.get("provenance", {}).get("inputs", []) if "path" in record}
    source_paths.update(Path(panel["provenance"]["spec"]).resolve() for panel in spec.get("panels", []) if panel.get("provenance", {}).get("spec"))
    if spec.get("provenance", {}).get("spec"):
        source_paths.add(Path(spec["provenance"]["spec"]).resolve())
    if source_paths & set(targets.values()):
        raise ValueError("Output would overwrite a source input")
    with file_lock(output):
        if not replace and any(path.exists() for path in targets.values()):
            raise FileExistsError("Output already exists; use --replace for the requested update")
        buffers = {}
        before_figures = set(plt.get_fignums())
        try:
            with matplotlib.rc_context(), warnings.catch_warnings(record=True) as captured:
                warnings.simplefilter("always")
                if options.get("style", "team") == "science":
                    try:
                        import scienceplots
                    except ImportError as error:
                        raise ImportError("Optional SciencePlots style requires scienceplots; install requirements-style.txt") from error
                    plt.style.use(["science", "no-latex"])
                elif options.get("style", "team") != "team":
                    raise ValueError("style must be team or science")
                font = fig_style(fontsize=float(options.get("font_size", 9)))
                matplotlib.rcParams.update({"svg.fonttype": options.get("svg_fonts", "none"),
                                           "pdf.fonttype": 42, "mathtext.fontset": "stix", "figure.facecolor": "white"})
                fig = make_figure(spec)
                fig.canvas.draw()
                if spec.get("mode") == "demo":
                    fig.text(0.995, 0.002, "SYNTHETIC DEMO", ha="right", va="bottom", fontsize=6, color="#888888")
                for kind in ("svg", "png", "pdf"):
                    if kind in targets:
                        stream = io.BytesIO()
                        fig.savefig(stream, format=kind, dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.04,
                                    metadata={"Date": None} if kind == "svg" else None)
                        buffers[kind] = stream.getvalue()
                engines = {get_type(panel["type"], panel.get("project", spec.get("project")))["engine"] for panel in spec.get("panels", [])} if "panels" in spec else {get_type(spec["type"], spec.get("project"))["engine"]}
                methods = {}
                if engines & {"forest", "trend"}:
                    methods["intervals"] = "supplied bounds, no normal approximation"
                if engines & {"shap", "shap-layered", "shap-three", "shap-grid", "shap-heatmap", "dependence"}:
                    methods["shap"] = "supplied contributions; mean absolute ordering; per-feature min/max color"
                if engines & {"raincloud", "density"}:
                    methods["density"] = "Matplotlib violin KDE / SciPy gaussian_kde / counted hexbin, according to selected variant"
                if engines & {"fit", "diagnostics", "prediction-series"}:
                    methods["prediction"] = "RMSE, MAE, R2 computed from supplied pairs"
                if "pareto" in engines:
                    methods["pareto"] = "supplied membership, no frontier inference in formal mode"
                report = {"type": spec.get("type", "native-composite"), "layout": spec.get("layout"),
                          "mode": spec.get("mode", "formal"), "provenance": spec.get("provenance", {}),
                          "data_sha256": hashlib.sha256(json.dumps(spec.get("values", spec.get("panels")), ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf8")).hexdigest(),
                          "options": options, "font": font, "versions": {"matplotlib": matplotlib.__version__, "numpy": np.__version__},
                          "axes": len(fig.axes), "figure_size_inches": list(fig.get_size_inches()),
                          "warnings": sorted(set(str(warning.message) for warning in captured)),
                          "methods": methods}
                for dependency in ("scipy", "networkx", "statsmodels", "geopandas", "pyproj", "SciencePlots"):
                    try:
                        report["versions"][dependency] = importlib.metadata.version(dependency)
                    except importlib.metadata.PackageNotFoundError:
                        report["versions"][dependency] = None
                buffers["metadata"] = (json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode("utf8")
        finally:
            for figure_number in set(plt.get_fignums())-before_figures:
                plt.close(figure_number)
        for kind, path in targets.items():
            atomic_write(path, buffers[kind])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="Use the current project's catalog override")
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list")
    listing.add_argument("--include-ideas", action="store_true")
    listing.add_argument("--kind", choices=("data", "logic"), default="data")
    show = sub.add_parser("show")
    show.add_argument("id")
    selection = sub.add_parser("recommend")
    selection.add_argument("--goal", required=True)
    selection.add_argument("--structure")
    selection.add_argument("--numeric", type=int)
    selection.add_argument("--categorical", type=int)
    demo = sub.add_parser("demo")
    demo.add_argument("id")
    demo.add_argument("--output", required=True, type=Path)
    demo.add_argument("--seed", type=int, default=42)
    demo.add_argument("--style", choices=("team", "science"), default="team")
    demo.add_argument("--replace", action="store_true")
    formal = sub.add_parser("render")
    formal.add_argument("--spec", required=True, type=Path)
    formal.add_argument("--output", type=Path)
    formal.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    if args.command == "list":
        if args.kind == "logic":
            data = json.loads((PACKAGE / "assets/logic/catalog.json").read_text(encoding="utf8"))
        else:
            data = [item for item in load_catalog(args.project) if item["engine"] or args.include_ideas]
    elif args.command == "show":
        data = next((item for item in load_catalog(args.project) if item["id"] == args.id), None)
        if data is None:
            raise ValueError("Unknown ID " + args.id)
    elif args.command == "recommend":
        data = recommend(load_catalog(args.project), args.goal, args.structure, args.numeric, args.categorical)
    else:
        if args.command == "demo":
            from plot_demo import demo_spec
            spec = demo_spec(args.id, args.seed)
            spec["options"]["style"] = args.style
            output = args.output if args.output.suffix.lower() == ".svg" else args.output / ("demo-"+args.id+".svg")
        else:
            spec = read_spec(args.spec)
            output = args.output or spec.get("output")
            if not output:
                raise ValueError("Provide --output or output in the specification")
        data = render(spec, output, replace=args.replace)
        data["output"] = str(Path(output).resolve())
    if args.command in ("list", "recommend") and (args.command != "list" or args.kind == "data"):
        fields = ("id", "name", "goal", "structure", "min_numeric", "max_numeric", "engine", "verification", "parameterized_preview", "reasons", "requires_faceting")
        data = [{key: value for key, value in item.items() if key in fields} for item in data]
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    configure_stdio()
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, ImportError) as error:
        raise SystemExit(str(error))
