"""Independent official table/SHC/field checks and hostile input refusal."""

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import pytest

from gtdataloader.converters.igrf import coefficients_at, decimal_year, npz_bytes
from gtdataloader.errors import BundleError, DriverDataError, RequestError
from gtdataloader.gauss_types import natural_indices
from gtdataloader.parsers.igrf import parse_igrf
from gtdataloader.validation.gauss import load_arrays, validate_igrf_arrays

REFERENCE = Path(__file__).resolve().parents[1] / "reference/igrf"
GRID = json.loads((REFERENCE / "official-reference-grid.json").read_text())


def table(generation=14):
    return (REFERENCE / f"igrf{generation}coeffs.txt").read_bytes()


def field_xyz(coefficients, radius, theta_deg, lon_deg):
    """Test-only direct unnormalised Legendre recursion + factorial Schmidt factors.

    This is independent of BGS's packed Schmidt recurrence and of the GT code.
    Field is -grad(V); X north, Y east, Z down; positive east longitude.
    """
    theta = math.radians(theta_deg)
    phi = math.radians(lon_deg)
    s, c = math.sin(theta), math.cos(theta)
    p = np.zeros((14, 14))
    d = np.zeros_like(p)
    p[0, 0] = 1
    for m in range(14):
        if m:
            p[m, m] = (2 * m - 1) * s * p[m - 1, m - 1]
            d[m, m] = (2 * m - 1) * (c * p[m - 1, m - 1] + s * d[m - 1, m - 1])
        if m < 13:
            p[m + 1, m] = (2 * m + 1) * c * p[m, m]
            d[m + 1, m] = (2 * m + 1) * (-s * p[m, m] + c * d[m, m])
        for n in range(m + 2, 14):
            p[n, m] = ((2 * n - 1) * c * p[n - 1, m] - (n + m - 1) * p[n - 2, m]) / (n - m)
            d[n, m] = (
                (2 * n - 1) * (-s * p[n - 1, m] + c * d[n - 1, m]) - (n + m - 1) * d[n - 2, m]
            ) / (n - m)
    br = bt = bp = 0.0
    index = 0
    for n in range(1, 14):
        scale = (6371.2 / radius) ** (n + 2)
        for m in range(n + 1):
            norm = math.sqrt((2 if m else 1) * math.factorial(n - m) / math.factorial(n + m))
            g = float(coefficients[index])
            index += 1
            h = float(coefficients[index]) if m else 0.0
            if m:
                index += 1
            cp, sp = math.cos(m * phi), math.sin(m * phi)
            v = g * cp + h * sp
            br += (n + 1) * scale * v * p[n, m] * norm
            bt -= scale * v * d[n, m] * norm
            if m:
                quotient = p[n, m] / s if abs(s) > 1e-14 else (d[n, m] / c if m == 1 else 0.0)
                bp += scale * m * (g * sp - h * cp) * quotient * norm
    return np.array([-bt, bp, -br])


@pytest.mark.parametrize("generation", [13, 14])
def test_exact_table_and_numeric_roundtrip(generation):
    records = json.loads((REFERENCE / "sources.json").read_text())
    row = next(x for x in records if x["name"] == f"igrf{generation}coeffs.txt")
    assert hashlib.sha256(table(generation)).hexdigest() == row["sha256"]
    data = parse_igrf(table(generation), generation)
    assert validate_igrf_arrays(data) == generation
    copied = load_arrays(npz_bytes(data))
    for key in data:
        np.testing.assert_array_equal(copied[key], data[key])
    assert data["coefficients"].dtype == np.float64
    assert np.count_nonzero(data["sv_presence"]) == 80
    assert np.all(data["coefficients"][:20, 120:] == 0)


@pytest.mark.parametrize(
    "generation,case",
    [(int(g), case) for g, model in GRID["models"].items() for case in model["cases"]],
    ids=lambda x: str(x["decimal_year"]) if isinstance(x, dict) else str(x),
)
def test_all_coefficients_and_field_against_official_bgs(generation, case):
    data = parse_igrf(table(generation), generation)
    result = coefficients_at(data, case["decimal_year"])
    np.testing.assert_allclose(result["coefficients"], case["coefficients"], rtol=0, atol=1e-10)
    differences = []
    for point in case["points"]:
        actual = field_xyz(
            result["coefficients"],
            point["radius_km"],
            point["colatitude_deg"],
            point["longitude_deg"],
        )
        differences.extend(abs(actual - np.array(point["xyz_nt"])))
    assert max(differences) <= GRID["tolerance_nt"]


@pytest.mark.parametrize("year,g10", [(2025.0, -29350.0), (2026.0, -29337.4), (2030.0, -29287.0)])
def test_igrf14_sv_is_not_next_epoch_field(year, g10):
    data = parse_igrf(table(), 14)
    result = coefficients_at(data, year)
    assert result["coefficients"][0] == pytest.approx(g10, abs=1e-10)
    np.testing.assert_array_equal(
        result["coefficients"][data["n"] > 8], data["coefficients"][-1, data["n"] > 8]
    )


@pytest.mark.parametrize(
    "at,expected",
    [
        ("2024-07-02T00:00:00Z", 2024.5),
        ("2024-07-02T12:00:00Z", 2024 + 183.5 / 366),
        ("2026-01-01T03:00:00+03:00", 2026.0),
        ("1900-01-01", 1900.0),
        (datetime(2025, 1, 1, tzinfo=timezone.utc), 2025.0),
        ("2026.25", 2026.25),
        (2026.25, 2026.25),
    ],
)
def test_decimal_year_utc_leap_and_subday(at, expected):
    assert decimal_year(at)[0] == expected


@pytest.mark.parametrize(
    "at", [None, True, False, float("nan"), float("inf"), "bad", "2025-02-29", [], {}, "NaN"]
)
def test_invalid_dates(at):
    with pytest.raises(RequestError):
        decimal_year(at)


@pytest.mark.parametrize(
    "generation,at",
    [
        (13, 1899.99999),
        (13, 2025.000001),
        (13, 2026.0),
        (14, 2030.000001),
        (14, "2030-01-01T00:00:01Z"),
    ],
)
def test_no_silent_extrapolation(generation, at):
    with pytest.raises(DriverDataError, match="closed validity"):
        coefficients_at(parse_igrf(table(generation), generation), at)


@pytest.mark.parametrize(
    "mutation",
    [
        "version",
        "units",
        "epochs",
        "sv_header",
        "labels",
        "missing",
        "duplicate",
        "index",
        "h0",
        "kind",
        "nan",
        "inf",
        "overflow",
        "column",
        "high_sv",
        "high_historical",
        "trailing",
        "nonascii",
        "html",
        "oversize",
    ],
)
def test_bad_source_refused(mutation):
    lines = table().decode().splitlines()
    if mutation == "version":
        lines[0] = lines[0].replace("14th", "13th")
    elif mutation == "units":
        lines[1] = lines[1].replace("nanoTesla/year", "nanoTesla")
    elif mutation == "epochs":
        lines[3] = lines[3].replace("1905.0", "1900.0")
    elif mutation == "sv_header":
        lines[3] = lines[3].replace("2025-30", "2030-35")
    elif mutation == "labels":
        lines[2] = lines[2].replace("DGRF", "IGRF", 1)
    elif mutation == "missing":
        lines.pop()
    elif mutation == "duplicate":
        lines[-1] = lines[-2]
    elif mutation in ["index", "h0", "kind"]:
        fields = lines[4].split()
        if mutation == "index":
            fields[1] = "1.0"
        if mutation == "h0":
            fields[0] = "h"
        if mutation == "kind":
            fields[0] = "z"
        lines[4] = " ".join(fields)
    elif mutation in ["nan", "inf", "overflow", "column"]:
        fields = lines[4].split()
        if mutation == "column":
            fields.pop()
        else:
            fields[3] = {"nan": "nan", "inf": "inf", "overflow": "1e999"}[mutation]
        lines[4] = " ".join(fields)
    elif mutation == "high_sv":
        fields = lines[-1].split()
        fields[-1] = "0.1"
        lines[-1] = " ".join(fields)
    elif mutation == "high_historical":
        fields = lines[-1].split()
        fields[3] = "0.1"
        lines[-1] = " ".join(fields)
    elif mutation == "trailing":
        lines.append("extra")
    body = ("\n".join(lines) + "\n").encode()
    if mutation == "nonascii":
        body += b"\xff"
    if mutation == "html":
        body = b"<html>Error</html>"
    if mutation == "oversize":
        body = b"x" * (128 * 1024 + 1)
    with pytest.raises(DriverDataError):
        parse_igrf(body, 14)


@pytest.mark.parametrize(
    "key",
    [
        "generation",
        "epochs",
        "n",
        "m",
        "kind",
        "coefficients",
        "presence",
        "sv",
        "sv_presence",
        "sv_interval",
    ],
)
def test_canonical_validation_independent_of_parser(key):
    data = parse_igrf(table(), 14)
    bad = deepcopy(data)
    del bad[key]
    with pytest.raises(BundleError):
        validate_igrf_arrays(bad)
    bad = deepcopy(data)
    bad[key] = bad[key].astype("f4")
    with pytest.raises(BundleError):
        validate_igrf_arrays(bad)


def test_row_permutation_is_canonicalized_without_loss():
    lines = table().decode().splitlines()
    permuted = ("\n".join(lines[:4] + list(reversed(lines[4:]))) + "\n").encode()
    a, b = parse_igrf(table(), 14), parse_igrf(permuted, 14)
    for key in a:
        np.testing.assert_array_equal(a[key], b[key])


def test_natural_order_and_presences():
    n, m, k = natural_indices()
    assert list(zip(n[:8], m[:8], k[:8])) == [
        (1, 0, 0),
        (1, 1, 0),
        (1, 1, 1),
        (2, 0, 0),
        (2, 1, 0),
        (2, 1, 1),
        (2, 2, 0),
        (2, 2, 1),
    ]
    data = parse_igrf(table(), 14)
    assert np.count_nonzero(coefficients_at(data, 1995.0)["presence"]) == 120
    assert np.count_nonzero(coefficients_at(data, 1997.5)["presence"]) == 195
    assert np.count_nonzero(coefficients_at(data, 2000.0)["presence"]) == 195


@pytest.mark.parametrize("generation", [13, 14])
def test_every_epoch_against_independent_bgs_shc(generation):
    a = parse_igrf(table(generation), generation)
    # This is the distinct official SHC table, not our NOAA text fixture.
    lines = [
        x
        for x in (REFERENCE / f"IGRF{generation}.SHC").read_text().splitlines()
        if x.strip() and not x.lstrip().startswith(chr(35))
    ]
    shc = np.loadtxt(lines[2:])
    np.testing.assert_array_equal(a["coefficients"], shc[:, 2:-1].T)
    np.testing.assert_allclose(a["coefficients"][-1] + 5 * a["sv"], shc[:, -1], rtol=0, atol=1e-10)


@pytest.mark.parametrize(
    "generation,at",
    [
        (13, "2025-01-01T00:00:00.000001Z"),
        (14, "2030-01-01T00:00:00.000001Z"),
        (14, "1899-12-31T23:59:59.999999Z"),
    ],
)
def test_timestamp_boundary_checked_before_float_rounding(generation, at):
    with pytest.raises(DriverDataError, match="closed validity"):
        coefficients_at(parse_igrf(table(generation), generation), at)


@pytest.mark.parametrize(
    "year,theta,lon,radius,expected",
    [
        (2025.0, 56.0, -3.0, 6375.0, [28927.56, 261.98, 30910.08]),
        (2030.0, 45.0, -5.0, 6375.0, [22959.82, 224.80, 40764.14]),
        (1900.0, 175.0, -150.0, 6300.0, [-5072.93, 10620.34, -67233.55]),
    ],
)
def test_published_bgs_control_values(year, theta, lon, radius, expected):
    gh = coefficients_at(parse_igrf(table(), 14), year)["coefficients"]
    np.testing.assert_allclose(field_xyz(gh, radius, theta, lon), expected, rtol=0, atol=0.1)
