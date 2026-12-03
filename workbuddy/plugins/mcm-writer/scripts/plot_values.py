"""Validate scientific figure arrays before plotting."""
import numpy as np


def vector(data, key, length=None, missing=False):
    if key not in data:
        raise ValueError(f"Missing numeric field {key}")
    raw = data[key]
    if missing:
        raw = [np.nan if value is None or value == "" else value for value in raw]
    try:
        values = np.asarray(raw, dtype=float)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{key} requires numeric values") from error
    if values.ndim != 1 or not values.size or (length is not None and len(values) != length):
        raise ValueError(f"{key} requires a nonempty vector of length {length or 'n'}")
    if np.isinf(values).any() or (not missing and not np.isfinite(values).all()) or not np.isfinite(values).any():
        raise ValueError(f"{key} contains invalid or entirely missing values")
    return values


def matrix(data, key, shape=None):
    if key not in data:
        raise ValueError(f"Missing matrix {key}")
    try:
        values = np.asarray(data[key], dtype=float)
    except (ValueError, TypeError) as error:
        raise ValueError(f"{key} requires a rectangular numeric matrix") from error
    if values.ndim != 2 or not values.size or not np.isfinite(values).all():
        raise ValueError(f"{key} requires a nonempty finite matrix")
    if shape is not None and values.shape != shape:
        raise ValueError(f"{key} requires shape {shape}, received {values.shape}")
    return values


def labels(data, key, length, prefix="Feature"):
    result = data.get(key, [f"{prefix} {i+1}" for i in range(length)])
    if not isinstance(result, (list, tuple, np.ndarray)) or len(result) != length:
        raise ValueError(f"{key} requires {length} labels")
    if any(value is None or not str(value).strip() for value in result):
        raise ValueError(f"{key} contains empty labels")
    return [str(value) for value in result]


def groups(data, length):
    return np.asarray(labels(data, "group", length, "Group") if "group" in data else ["All"] * length)


def shap_data(data):
    values = matrix(data, "shap_values")
    features = matrix(data, "feature_values", values.shape)
    names = labels(data, "labels", values.shape[1])
    return values, features, names


def prediction(data):
    actual = vector(data, "actual")
    predicted = vector(data, "predicted", len(actual))
    return actual, predicted


def prediction_metrics(actual, predicted):
    residual = predicted - actual
    total = float(np.sum((actual - np.mean(actual)) ** 2))
    return {"rmse": float(np.sqrt(np.mean(residual ** 2))),
            "mae": float(np.mean(np.abs(residual))),
            "r2": None if total == 0 else float(1 - np.sum(residual ** 2) / total)}


def field_data(data):
    x, y = vector(data, "x"), vector(data, "y")
    for name, values in (("x", x), ("y", y)):
        delta = np.diff(values)
        if len(values) < 2 or not (np.all(delta > 0) or np.all(delta < 0)):
            raise ValueError(f"Field coordinate {name} must be strictly monotonic with at least two points")
    z = matrix(data, "z", (len(y), len(x)))
    return x, y, z
