from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json
import numpy as np
import pytest
from gtdataloader.earth_profiles import PROFILES, COEFFICIENT_ATOL_NT, knots_for
from gtdataloader.parsers.earth import parse_earth
from gtdataloader.converters.earth import convert_earth, coefficients_at, source_year
from gtdataloader.validation.earth import validate_earth_arrays, validate_earth_snapshot
from gtdataloader.errors import BundleError, DriverDataError, RequestError

F = Path(__file__).resolve().parents[1] / "reference/earth"


@pytest.fixture(scope="module")
def models():
    result = {}
    for code, p in PROFILES.items():
        body = (F / p["filename"]).read_bytes()
        assert len(body) == p["size"] and hashlib.sha256(body).hexdigest() == p["sha256"]
        parsed = parse_earth(body, p)
        a, error = convert_earth(parsed, p)
        validate_earth_arrays(a)
        result[code] = (a, error)
    return result


@pytest.mark.parametrize("code", PROFILES)
def test_all_independent_coefficients(models, code):
    a, error = models[code]
    p = PROFILES[code]
    reference = json.loads((F / "controls/reference.json").read_text())
    item = next(x for x in reference["products"] if x["profile"] == code)
    body = (F / f"controls/profile-{code}.npz").read_bytes()
    assert hashlib.sha256(body).hexdigest() == item["sha256"]
    with np.load(F / f"controls/profile-{code}.npz", allow_pickle=False) as ref:
        for at, expected in zip(ref["dates"], ref["coefficients"]):
            snapshot, year, _ = coefficients_at(a, p, float(at))
            validate_earth_snapshot(snapshot)
            assert year == at
            assert np.max(abs(snapshot["coefficients"] - expected)) <= COEFFICIENT_ATOL_NT
    assert error <= p["fit_atol"]


@pytest.mark.parametrize("code", [1, 3, 5])
def test_closed_endpoints_and_nextafter(models, code):
    p = PROFILES[code]
    a, _ = models[code]
    for endpoint, direction in [(p["closed"][0], -np.inf), (p["closed"][1], np.inf)]:
        coefficients_at(a, p, endpoint)
        with pytest.raises(DriverDataError):
            coefficients_at(a, p, float(np.nextafter(endpoint, direction)))


@pytest.mark.parametrize("code", [2, 4, 6])
def test_static_timeless(models, code):
    p = PROFILES[code]
    a, _ = models[code]
    first, _, _ = coefficients_at(a, p, 1800.0)
    last, _, _ = coefficients_at(a, p, 2200.0)
    assert np.array_equal(first["coefficients"], last["coefficients"])


@pytest.mark.parametrize("code", [1, 5])
def test_refuse_unestablished_utc(models, code):
    with pytest.raises(RequestError, match="UTC"):
        coefficients_at(models[code][0], PROFILES[code], "2014-06-01T12:00:00Z")


def test_cov_author_time_and_microsecond_boundary(models):
    p = PROFILES[3]
    a = models[3][0]
    first, _, _ = coefficients_at(a, p, 2020.0)
    actual, year, stamp = coefficients_at(a, p, "2020-01-01T00:00:00Z")
    assert year == 2020.0 and stamp == "2020-01-01T00:00:00Z"
    assert np.array_equal(actual["coefficients"], first["coefficients"])
    with pytest.raises(DriverDataError):
        coefficients_at(a, p, "2020-01-01T00:00:00.000001Z")


@pytest.mark.parametrize(
    "at",
    [
        True,
        False,
        None,
        [],
        {},
        "bad",
        "NaN",
        float("nan"),
        float("inf"),
        "2023-02-29",
        1700.0,
        2300.0,
        10**1000,
    ],
)
def test_invalid_time(at):
    with pytest.raises((DriverDataError, RequestError)):
        source_year(at, PROFILES[3])


@pytest.mark.parametrize("code", PROFILES)
@pytest.mark.parametrize(
    "mutation",
    ["missing", "dtype", "order", "presence", "knots", "coefficients", "header", "times"],
)
def test_canonical_tamper(models, code, mutation):
    a = deepcopy(models[code][0])
    if mutation == "missing":
        del a["source_values"]
    elif mutation == "dtype":
        a["n"] = a["n"].astype("<i4")
    elif mutation == "order":
        a["n"][0] += 1
    elif mutation == "presence":
        a["presence"][0] = False
    elif mutation == "knots":
        a["knots"][0] += 1
    elif mutation == "coefficients":
        a["coefficients"][0, 0] += 1
    elif mutation == "header":
        a["source_header"][0] += 1
    elif mutation == "times":
        a["source_times"][0] = float("nan")
    with pytest.raises(BundleError):
        validate_earth_arrays(a)


def test_component_ranges_and_raw_preservation(models):
    assert len(models[1][0]["n"]) == 360
    assert len(models[2][0]["n"]) == 14445
    assert len(models[3][0]["n"]) == 224
    assert len(models[4][0]["n"]) == 34595
    assert len(models[5][0]["n"]) == 195
    assert len(models[6][0]["n"]) == 4845
    assert set(models[5][0]["n"]).isdisjoint(models[6][0]["n"])
    assert np.array_equal(models[5][0]["source_values"], models[6][0]["source_values"])
    assert len(models[1][0]["source_times"]) == 206
    assert models[1][0]["knots"][-1] == 2019.5


@pytest.mark.parametrize("code", PROFILES)
@pytest.mark.parametrize("change", ["truncate", "row", "nan"])
def test_parser_rejects_malformed_source(code, change):
    p = PROFILES[code]
    body = (F / p["filename"]).read_bytes()
    if change == "truncate":
        body = body[:-40]
    elif change == "row":
        body += b"\n1 0 0\n"
    else:
        # Appending is not allowed even if all existing rows remain valid.
        body += b"\nnan\n"
    with pytest.raises(DriverDataError):
        parse_earth(body, p)
