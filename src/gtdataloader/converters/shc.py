"""Reconstruct all SHC B-splines from all oversampled sites; preserve source data."""

from datetime import datetime, timezone
import math, re
import numpy as np
from gtdataloader.bspline import basis_matrix, evaluate_spline
from gtdataloader.errors import DriverDataError, RequestError
from gtdataloader.shc_types import clamped_knots, FIT_ATOL_NT

EPOCH = datetime(2000, 1, 1, tzinfo=timezone.utc)


def reconstruct_shc(parsed, version, component):
    if version not in {"7.18", "8.5"} or component not in {"core", "static"}:
        raise RequestError("Unknown CHAOS version/component")
    major, minor = map(int, version.split("."))
    arrays = {
        "release": np.array([major, minor], dtype="<i2"),
        "component": np.array(0 if component == "core" else 1, dtype="u1"),
        "block_count": np.array(len(parsed["blocks"]), dtype="<i2"),
    }
    residuals = []
    for i, block in enumerate(parsed["blocks"]):
        _, _, _, order, step = map(int, block["parameters"])
        times = (block["times"] - 2000.0) * 365.25
        knots = clamped_knots(times, order, step)
        if order == 1:
            coefficients = block["samples"].copy()
        else:
            matrix = basis_matrix(knots, order, times)
            coefficients, _, rank, _ = np.linalg.lstsq(matrix, block["samples"], rcond=None)
            if rank != coefficients.shape[0]:
                raise DriverDataError("SHC spline reconstruction is rank deficient")
        error = float(
            np.max(abs(evaluate_spline(knots, coefficients, order, times) - block["samples"]))
        )
        if error > FIT_ATOL_NT:
            raise DriverDataError(
                "SHC samples do not describe the declared spline within profile tolerance"
            )
        residuals.append(error)
        for key, value in {**block, "knots": knots, "spline_coefficients": coefficients}.items():
            arrays[f"b{i}_{key}"] = value
    return arrays, residuals


def chaos_time(at):
    if isinstance(at, (float, int)) and not isinstance(at, bool):
        if not math.isfinite(at):
            raise RequestError("Nonfinite CHAOS decimal year")
        return (float(at) - 2000.0) * 365.25, None
    if isinstance(at, str) and re.fullmatch(r"[0-9]{4}(?:\.[0-9]+)?", at):
        return (float(at) - 2000.0) * 365.25, None
    try:
        stamp = datetime.fromisoformat(at.replace("Z", "+00:00")) if isinstance(at, str) else at
        if not isinstance(stamp, datetime):
            raise ValueError("Expected timestamp")
        stamp = (
            stamp.replace(tzinfo=timezone.utc)
            if stamp.tzinfo is None
            else stamp.astimezone(timezone.utc)
        )
        return (stamp - EPOCH).total_seconds() / 86400.0, stamp.isoformat().replace("+00:00", "Z")
    except (ValueError, TypeError, OverflowError) as exc:
        raise RequestError(
            "CHAOS at must be UTC datetime or source decimal year (365.25 days/year)"
        ) from exc


def shc_coefficients_at(arrays, at):
    time, stamp = chaos_time(at)
    parts = []
    for i in range(int(arrays["block_count"])):
        b = {
            key.removeprefix(f"b{i}_"): value
            for key, value in arrays.items()
            if key.startswith(f"b{i}_")
        }
        order = int(b["parameters"][3])
        if order == 1 and len(b["times"]) == 1:
            values = b["spline_coefficients"][0].copy()
        else:
            values = evaluate_spline(
                b["knots"], b["spline_coefficients"], order, np.array([time], dtype="<f8")
            )[0]
        parts.append({**{k: b[k] for k in ["n", "m", "kind", "presence"]}, "coefficients": values})
    result = {key: np.concatenate([part[key] for part in parts]) for key in parts[0]}
    indices = np.lexsort((result["kind"], result["m"], result["n"]))
    return {key: value[indices] for key, value in result.items()}, time, stamp
