"""Explicit phase-only coefficient diagnostic; not a geographic field/GT consumer."""

import math
import numpy as np
from gtdataloader.errors import RequestError


def phase_coefficients(a, *, season, mut, f107, component, region):
    for key, value, low, high in [
        ("season", season, 0, 1),
        ("mut", mut, 0, 24),
        ("f107", f107, 0, math.inf),
    ]:
        try:
            valid = type(value) in {int, float} and low <= value < high and math.isfinite(value)
        except OverflowError:
            valid = False
        if not valid:
            raise RequestError(f"{key} must be an explicit finite scalar in [{low},{high})")
    if (
        type(component) is not str
        or type(region) is not str
        or component not in {"primary", "induced"}
        or region not in {"below", "above"}
    ):
        raise RequestError("MIO requires exact primary/induced and below/above sheet region")
    angle = 2 * np.pi * (a["s"][:, None] * season + a["p"][None, :] * mut / 24)
    tensor = a["qs"] if component == "primary" else a["gh"]
    values = (tensor[..., 0] * np.cos(angle) + tensor[..., 1] * np.sin(angle)).sum(axis=(1, 2))
    try:
        with np.errstate(over="raise", invalid="raise"):
            values *= 1 + float(a["header"][9]) * f107
            if component == "primary" and region == "above":
                n = a["n"].astype(float)
                values *= -(n / (n + 1)) * (1 + float(a["header"][8]) / 6371.2) ** (2 * n + 1)
    except FloatingPointError as exc:
        raise RequestError("MIO diagnostic exceeds finite floating-point range") from exc
    return values
