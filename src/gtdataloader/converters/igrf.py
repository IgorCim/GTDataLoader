"""IGRF time interpolation and SV propagation, preserving float64 precision."""

from datetime import datetime, timezone
import io
import math
import re
import numpy as np

from gtdataloader.errors import DriverDataError, RequestError
from gtdataloader.validation.gauss import validate_igrf_arrays


def npz_bytes(arrays):
    stream = io.BytesIO()
    np.savez(stream, **arrays)
    return stream.getvalue()


def decimal_year(at):
    """UTC elapsed seconds / actual calendar year; never discard sub-day time."""
    if isinstance(at, (float, int)) and not isinstance(at, bool):
        value = float(at)
        if not math.isfinite(value):
            raise RequestError("Nonfinite decimal year")
        return value, None
    if isinstance(at, str) and re.fullmatch(r"[0-9]{4}(?:\.[0-9]+)?", at):
        return float(at), None
    try:
        stamp = datetime.fromisoformat(at.replace("Z", "+00:00")) if isinstance(at, str) else at
        if not isinstance(stamp, datetime):
            raise ValueError("Expected ISO datetime or decimal year")
        stamp = (
            stamp.replace(tzinfo=timezone.utc)
            if stamp.tzinfo is None
            else stamp.astimezone(timezone.utc)
        )
        start = datetime(stamp.year, 1, 1, tzinfo=timezone.utc)
        end = datetime(stamp.year + 1, 1, 1, tzinfo=timezone.utc)
        return stamp.year + (stamp - start).total_seconds() / (
            end - start
        ).total_seconds(), stamp.isoformat().replace("+00:00", "Z")
    except (TypeError, ValueError, OverflowError) as exc:
        raise RequestError("at must be an ISO UTC timestamp or finite decimal year") from exc


def coefficients_at(arrays, at):
    validate_igrf_arrays(arrays)
    year, stamp = decimal_year(at)
    epochs = arrays["epochs"]
    first = epochs[0]
    last, end = arrays["sv_interval"]
    utc_outside = False
    if stamp is not None:
        actual = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        utc_outside = (
            not datetime(int(first), 1, 1, tzinfo=timezone.utc)
            <= actual
            <= datetime(int(end), 1, 1, tzinfo=timezone.utc)
        )
    if utc_outside or not first <= year <= end:
        raise DriverDataError(
            f"IGRF-{int(arrays['generation'])}: date outside closed validity [{first:g}, {end:g}]"
        )
    if year >= last:
        values = arrays["coefficients"][-1] + (year - last) * arrays["sv"]
        present = arrays["presence"][-1].copy()
    else:
        index = int(np.searchsorted(epochs, year, side="right") - 1)
        t = (year - epochs[index]) / (epochs[index + 1] - epochs[index])
        values = (1 - t) * arrays["coefficients"][index] + t * arrays["coefficients"][index + 1]
        present = arrays["presence"][index].copy()
        if t:
            present |= arrays["presence"][index + 1]
    return {
        "generation": int(arrays["generation"]),
        "decimal_year": year,
        "at_utc": stamp,
        "coefficients": values,
        "presence": present,
    }
