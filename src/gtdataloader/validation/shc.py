"""Independent numeric SHC invariants; no source/parser/converter imports."""

import numpy as np
from gtdataloader.bspline import evaluate_spline
from gtdataloader.errors import BundleError
from gtdataloader.shc_types import (
    BLOCK_FIELDS,
    MAX_SHC_BLOCKS,
    MAX_SHC_ELEMENTS,
    MAX_SHC_TOTAL_ELEMENTS,
    FIT_ATOL_NT,
    block_indices,
    clamped_knots,
)


def validate_shc_arrays(a):
    def need(key, dtype, shape):
        value = a.get(key)
        if (
            not isinstance(value, np.ndarray)
            or value.dtype != np.dtype(dtype)
            or value.shape != shape
            or not np.all(np.isfinite(value))
        ):
            raise BundleError("SHC canonical dtype/shape/finite mismatch: " + key)
        return value

    need("release", "<i2", (2,))
    need("component", "u1", ())
    need("block_count", "<i2", ())
    if tuple(a["release"]) not in {(7, 18), (8, 5)} or int(a["component"]) not in {0, 1}:
        raise BundleError("Unknown CHAOS version/component")
    count = int(a["block_count"])
    if not 1 <= count <= MAX_SHC_BLOCKS:
        raise BundleError("SHC block count exceeds profile")
    expected = {"release", "component", "block_count"} | {
        f"b{i}_{key}" for i in range(count) for key in BLOCK_FIELDS
    }
    if set(a) != expected:
        raise BundleError("SHC canonical members mismatch")
    covered = set()
    total = 0
    for i in range(count):
        prefix = f"b{i}_"
        parameters = need(prefix + "parameters", "<i4", (5,))
        nmin, nmax, size, order, step = map(int, parameters)
        if not 1 <= nmin <= nmax <= 185 or not 1 <= size <= 1024 or not 1 <= order <= 6:
            raise BundleError("SHC declared bounds mismatch")
        if (order == 1 and step != 0) or (
            order > 1 and (step != order - 1 or size < order or (size - 1) % step)
        ):
            raise BundleError("SHC incomplete knot interval")
        if covered.intersection(range(nmin, nmax + 1)):
            raise BundleError("Overlapping SHC blocks")
        covered.update(range(nmin, nmax + 1))
        n, m, kind = block_indices(nmin, nmax)
        width = len(n)
        total += size * width
        if size * width > MAX_SHC_ELEMENTS or total > MAX_SHC_TOTAL_ELEMENTS:
            raise BundleError("SHC numeric allocation exceeded")
        for key, dtype, values in [("n", "<i2", n), ("m", "<i2", m), ("kind", "u1", kind)]:
            need(prefix + key, dtype, (width,))
            if not np.array_equal(a[prefix + key], values):
                raise BundleError("SHC natural order mismatch")
        present = need(prefix + "presence", "?", (width,))
        if not np.all(present):
            raise BundleError("SHC source cannot silently fill missing coefficients")
        times = need(prefix + "times", "<f8", (size,))
        if np.any(np.diff(times) <= 0) or np.any(times < 1800) or np.any(times > 2200):
            raise BundleError("Invalid SHC decimal time axis")
        samples = need(prefix + "samples", "<f8", (size, width))
        mjd = (times - 2000.0) * 365.25
        knots = clamped_knots(mjd, order, step)
        need(prefix + "knots", "<f8", knots.shape)
        if not np.array_equal(a[prefix + "knots"], knots):
            raise BundleError("SHC knots/time scale mismatch")
        c = need(prefix + "spline_coefficients", "<f8", (len(knots) - order, width))
        try:
            with np.errstate(over="raise", invalid="raise"):
                error = float(np.max(abs(evaluate_spline(knots, c, order, mjd) - samples)))
        except (FloatingPointError, ValueError) as exc:
            raise BundleError("Nonfinite SHC spline residual") from exc
        if error > FIT_ATOL_NT:
            raise BundleError("SHC spline does not reproduce original samples")
    return {
        "version": ".".join(str(int(x)) for x in a["release"]),
        "component": "core" if int(a["component"]) == 0 else "static",
        "degree_ranges": [
            [int(a[f"b{i}_parameters"][0]), int(a[f"b{i}_parameters"][1])] for i in range(count)
        ],
    }
