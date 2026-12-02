"""Read explicit figure inputs and retain their origin; never synthesize missing data."""
import csv
import hashlib
import json
from pathlib import Path


def read_data(path, columns=None):
    path = Path(path).resolve(strict=True)
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            if not fields or any(not name for name in fields) or len(set(fields)) != len(fields):
                raise ValueError("CSV requires unique nonempty column names")
            rows = list(reader)
            if any(None in row or any(value is None for value in row.values()) for row in rows):
                raise ValueError("CSV row width differs from header")
        data = {name: [row[name] for row in rows] for name in fields}
    elif path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    elif path.suffix.lower() == ".npz":
        import numpy as np
        with np.load(path, allow_pickle=False) as arrays:
            data = {name: arrays[name].tolist() for name in arrays.files}
    else:
        raise ValueError("Data must be CSV, JSON, or NPZ (pickle disabled)")
    if not isinstance(data, dict) or not data:
        raise ValueError("Data requires a nonempty object of columns/arrays")
    if columns is not None:
        if not isinstance(columns, dict) or not columns:
            raise ValueError("columns requires an object mapping canonical names to input columns")
        missing = [source for source in columns.values() if source not in data]
        if missing:
            raise ValueError("Missing input columns: " + ", ".join(missing))
        data = {name: data[source] for name, source in columns.items()}
    record = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    return data, record


def read_spec(path):
    path = Path(path).resolve(strict=True)
    result = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(result, dict):
        raise ValueError("Figure specification must be an object")
    from workspace import parent_project
    project = parent_project(path.parent)

    def prepare(spec):
        if not isinstance(spec, dict):
            raise ValueError("Each panel must be an object")
        prepared = dict(spec)
        if project:
            prepared["project"] = str(project)
        inputs = []
        if "data" in spec:
            source = spec["data"]
            if not isinstance(source, dict) or not source.get("path"):
                raise ValueError("data.path is required")
            if "values" in spec:
                raise ValueError("Use either data.path or values, not both")
            values, record = read_data(path.parent / source["path"], source.get("columns"))
            prepared["values"] = values
            inputs.append(record)
        if "panels" in spec:
            if not isinstance(spec["panels"], list) or not spec["panels"]:
                raise ValueError("panels must be a nonempty list")
            prepared["panels"] = [prepare(panel) for panel in spec["panels"]]
            inputs.extend(record for panel in prepared["panels"] for record in panel["provenance"]["inputs"])
        elif not isinstance(prepared.get("values"), dict) or not prepared["values"]:
            raise ValueError("Formal rendering requires data.path or explicit values")
        if not isinstance(prepared.get("options", {}), dict):
            raise ValueError("options must be an object")
        prepared["provenance"] = {"spec": str(path), "spec_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "inputs": inputs}
        if prepared.get("output"):
            prepared["output"] = str((path.parent / prepared["output"]).resolve())
        if prepared.get("geojson"):
            geo = (path.parent / prepared["geojson"]).resolve(strict=True)
            prepared["geojson"] = str(geo)
            inputs.append({"path": str(geo), "sha256": hashlib.sha256(geo.read_bytes()).hexdigest()})
        return prepared

    result = prepare(result)
    if any(panel.get("mode") == "demo" for panel in result.get("panels", [])):
        if result.get("mode") == "formal":
            raise ValueError("A formal composite cannot contain demo panels")
        result["mode"] = "demo"
    result["mode"] = result.get("mode", "formal")
    if result["mode"] not in ("formal", "demo"):
        raise ValueError("mode must be formal or demo")
    return result
