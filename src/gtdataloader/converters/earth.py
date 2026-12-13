"""NumPy-only scientific conversion; never infer missing coefficients or UTC."""

from datetime import datetime, timezone
import math, re
import numpy as np
from gtdataloader.bspline import basis_matrix, evaluate_spline
from gtdataloader.earth_profiles import indices, selected_slice, knots_for
from gtdataloader.errors import DriverDataError, RequestError


def convert_earth(parsed, p):
    times, raw = parsed["times"], parsed["values"]
    selected = raw[:, selected_slice(p)]
    knots = knots_for(p, times)
    if p["id"] == 3:
        coefficients = selected.copy()
        error = 0.0
    elif p["order"] == 1:
        coefficients = selected[:1].copy()
        error = float(np.max(abs(selected - coefficients)))
    else:
        matrix = basis_matrix(knots, p["order"], times)
        coefficients, _, rank, _ = np.linalg.lstsq(matrix, selected, rcond=None)
        if rank != coefficients.shape[0]:
            raise DriverDataError("Earth spline reconstruction is rank deficient")
        error = float(np.max(abs(matrix @ coefficients - selected)))
    if error > p["fit_atol"]:
        raise DriverDataError(
            "Earth spline does not reproduce all source samples within the fixed profile tolerance"
        )
    n, m, k = indices(p)
    return (
        dict(
            profile=np.array(p["id"], dtype="<i2"),
            source_header=np.array(p["header"], dtype="<i4"),
            source_times=times,
            source_values=raw,
            n=n,
            m=m,
            kind=k,
            presence=np.ones(len(n), dtype="?"),
            knots=knots,
            coefficients=coefficients,
        ),
        error,
    )


def source_year(at, p):
    if type(at) in {float, int}:
        try:
            value = float(at)
            stamp = None
        except OverflowError as exc:
            raise RequestError("Source year is too large") from exc
    elif isinstance(at, str) and re.fullmatch(r"[0-9]{4}(?:\.[0-9]+)?", at):
        value = float(at)
        stamp = None
    else:
        if p["time"] == "source_decimal_year_only":
            raise RequestError(
                "This author source requires an explicit decimal year; UTC conversion is not established"
            )
        try:
            date = datetime.fromisoformat(at.replace("Z", "+00:00")) if isinstance(at, str) else at
            if not isinstance(date, datetime):
                raise ValueError("timestamp")
            date = (
                date.replace(tzinfo=timezone.utc)
                if date.tzinfo is None
                else date.astimezone(timezone.utc)
            )
            seconds = (date - datetime(2000, 1, 1, tzinfo=timezone.utc)).total_seconds()
            if (
                p["closed"] is not None
                and not (p["closed"][0] - 2000) * 365.25 * 86400
                <= seconds
                <= (p["closed"][1] - 2000) * 365.25 * 86400
            ):
                raise DriverDataError("UTC outside closed scientific validity")
            value = 2000 + seconds / 86400 / 365.25
            stamp = date.isoformat().replace("+00:00", "Z")
        except DriverDataError:
            raise
        except (ValueError, TypeError, OverflowError) as exc:
            raise RequestError("Expected source decimal year or supported UTC timestamp") from exc
    if not math.isfinite(value) or not 1800 <= value <= 2200:
        raise RequestError("Source year must be finite and within [1800,2200]")
    if p["closed"] is not None and not p["closed"][0] <= value <= p["closed"][1]:
        raise DriverDataError(
            "Requested source year outside closed scientific validity; no extrapolation"
        )
    return value, stamp


def coefficients_at(a, p, at):
    year, stamp = source_year(at, p)
    values = (
        a["coefficients"][0].copy()
        if p["order"] == 1
        else evaluate_spline(
            a["knots"], a["coefficients"], p["order"], np.array([year], dtype="<f8")
        )[0]
    )
    return (
        dict(
            profile=a["profile"],
            epoch_year=np.array(year, dtype="<f8"),
            **{k: a[k] for k in ["n", "m", "kind", "presence"]},
            coefficients=values,
        ),
        year,
        stamp,
    )
