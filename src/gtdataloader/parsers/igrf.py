"""Strict NOAA/IAGA IGRF-13/14 coefficient tables; SV stays a derivative."""

import re
import numpy as np

from gtdataloader.errors import DriverDataError
from gtdataloader.gauss_types import IGRF_GENERATIONS, IGRF_MAX_BYTES, natural_indices

NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z")


def parse_igrf(body, generation):
    """Require the complete published table, including explicit truncation zeros.

    Table row order is immaterial; each natural (n,m,g/h) key is required once.
    Missing rows are never filled. Presence records the formal model degrees,
    rather than mistaking published padding zeros for measured coefficients.
    """
    if type(generation) is not int or generation not in IGRF_GENERATIONS:
        raise DriverDataError("IGRF generation must be explicitly 13 or 14")
    if not isinstance(body, bytes) or not 0 < len(body) <= IGRF_MAX_BYTES:
        raise DriverDataError("IGRF text must be bounded nonempty bytes")
    try:
        text = body.decode("ascii")
    except UnicodeError as exc:
        raise DriverDataError("IGRF table must be ASCII text") from exc
    lines = text.splitlines()
    epoch, end = IGRF_GENERATIONS[generation]
    expected_first = (
        f"# {generation}th Generation International Geomagnetic Reference Field "
        "Schmidt semi-normalised spherical harmonic coefficients, degree n=1,13"
    )
    expected_units = (
        "# in units nanoTesla for IGRF and definitive DGRF main-field models "
        "(degree n=1,8 nanoTesla/year for secular variation (SV))"
    )
    if (
        len(lines) != 199
        or lines[0].strip() != expected_first
        or lines[1].strip() != expected_units
    ):
        raise DriverDataError("Unknown IGRF table header, generation, units or row count")
    epochs = np.arange(1900, epoch + 1, 5, dtype="<f8")
    labels = lines[2].split()
    expected_labels = ["DGRF" if 1945 <= y < epoch else "IGRF" for y in epochs]
    if labels != ["c/s", "deg", "ord", *expected_labels, "SV"]:
        raise DriverDataError("IGRF definitive/non-definitive epoch labels mismatch")
    header = lines[3].split()
    if header != ["g/h", "n", "m", *(f"{y:.1f}" for y in epochs), f"{epoch}-{str(end)[-2:]}"]:
        raise DriverDataError("IGRF epoch axis or SV interval mismatch")
    n, m, kind = natural_indices()
    keys = {(int(a), int(b), "h" if c else "g"): i for i, (a, b, c) in enumerate(zip(n, m, kind))}
    coefficients = np.zeros((len(epochs), len(n)), dtype="<f8")
    sv = np.zeros(len(n), dtype="<f8")
    seen = set()
    for line_number, line in enumerate(lines[4:], 5):
        fields = line.split()
        if len(fields) != len(epochs) + 4:
            raise DriverDataError(f"IGRF line {line_number}: incorrect column count")
        k, a, b = fields[:3]
        if not re.fullmatch(r"[1-9][0-9]*", a) or not re.fullmatch(r"0|[1-9][0-9]*", b):
            raise DriverDataError(f"IGRF line {line_number}: noninteger degree/order")
        key = (int(a), int(b), k)
        if key not in keys or key in seen:
            raise DriverDataError(f"IGRF line {line_number}: invalid or duplicate coefficient")
        if any(NUMBER.fullmatch(x) is None for x in fields[3:]):
            raise DriverDataError(f"IGRF line {line_number}: invalid numeric coefficient")
        values = np.array([float(x) for x in fields[3:]], dtype="<f8")
        if not np.all(np.isfinite(values)):
            raise DriverDataError(f"IGRF line {line_number}: nonfinite coefficient")
        i = keys[key]
        coefficients[:, i] = values[:-1]
        sv[i] = values[-1]
        seen.add(key)
    if seen != set(keys):
        raise DriverDataError("IGRF table is missing coefficients")
    presence = n[None, :] <= np.where(epochs < 2000, 10, 13)[:, None]
    sv_presence = n <= 8
    if np.any(coefficients[~presence] != 0) or np.any(sv[~sv_presence] != 0):
        raise DriverDataError("Nonzero coefficient outside the declared IGRF truncation")
    return {
        "generation": np.array(generation, dtype="<i2"),
        "epochs": epochs,
        "n": n,
        "m": m,
        "kind": kind,
        "coefficients": coefficients,
        "presence": presence,
        "sv": sv,
        "sv_presence": sv_presence,
        "sv_interval": np.array([epoch, end], dtype="<f8"),
    }
