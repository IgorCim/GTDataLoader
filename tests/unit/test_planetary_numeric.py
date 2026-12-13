from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path
import numpy as np
import pytest
from gtdataloader.planetary_profiles import PROFILES, COEFFICIENT_ATOL_NT
from gtdataloader.parsers.planetary import parse_planetary
from gtdataloader.converters.planetary import convert_planetary
from gtdataloader.validation.planetary import validate_planetary_arrays
from gtdataloader.errors import DriverDataError, BundleError

F = Path(__file__).resolve().parents[1] / "reference/planetary"


@pytest.fixture(scope="module")
def arrays():
    return {
        code: convert_planetary(parse_planetary((F / p["filename"]).read_bytes(), p), p)
        for code, p in PROFILES.items()
    }


@pytest.mark.parametrize("code", PROFILES)
def test_all_coefficients_against_independent_controls(arrays, code):
    p = PROFILES[code]
    a = arrays[code]
    body = (F / p["filename"]).read_bytes()
    assert len(body) == p["size"] and hashlib.sha256(body).hexdigest() == p["sha256"]
    refs = json.loads((F / "controls/reference.json").read_text())
    item = next(x for x in refs["products"] if x["profile"] == code)
    path = F / f"controls/profile-{code}.npz"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]
    with np.load(path, allow_pickle=False) as ref:
        assert np.max(abs(a["source_values"] - ref["source_coefficients"])) <= COEFFICIENT_ATOL_NT
        assert np.max(abs(a["coefficients"] - ref["coefficients"])) <= COEFFICIENT_ATOL_NT
        assert np.all(ref["compared_components"])
    assert validate_planetary_arrays(a) == p
    assert len(a["source_values"]) == p["source_degree"] * (p["source_degree"] + 2)
    assert len(a["coefficients"]) == p["gt_degree"] * (p["gt_degree"] + 2)
    assert p["reference_radius_km"] != 6371.2


def test_jrm33_external_is_retained_and_never_mixed(arrays):
    assert np.array_equal(arrays[2]["external_values"], [-213.8, 12.1, -3.2])
    assert arrays[2]["coefficients"][0] == 410993.4
    assert arrays[1]["external_values"].size == 0


def test_published_coefficient_labels_are_not_reordered(arrays):
    # Publisher formula images confirm h21=-1.4, g22=-7, h31=.8, g32=9.2.
    assert np.array_equal(
        arrays[7]["coefficients"],
        [-215.8, 0.2, 2.7, -57, 1, -1.4, -7, -3.3, -36.7, 2.9, 0.8, 9.2, 2.6, -2.5, 0.1],
    )
    assert np.array_equal(
        arrays[9]["coefficients"], [-725.6, 35.7, 6.9, 3.8, 31.9, 13.5, -9.8, -5.4]
    )


@pytest.mark.parametrize("code", PROFILES)
@pytest.mark.parametrize(
    "mutation",
    [
        "missing",
        "profile",
        "dtype",
        "order",
        "presence",
        "coefficient",
        "source",
        "external",
        "nan",
        "shape",
    ],
)
def test_numeric_tampering_refused(arrays, code, mutation):
    a = deepcopy(arrays[code])
    if mutation == "missing":
        del a["source_values"]
    elif mutation == "profile":
        a["profile"][...] = 99
    elif mutation == "dtype":
        a["n"] = a["n"].astype("<i4")
    elif mutation == "order":
        a["m"][0] = 1
    elif mutation == "presence":
        a["presence"][0] = False
    elif mutation == "coefficient":
        a["coefficients"][0] += 1
    elif mutation == "source":
        a["source_values"][0] += 1
    elif mutation == "external":
        a["external_values"] = np.r_[a["external_values"], 0.0]
    elif mutation == "nan":
        a["coefficients"][0] = np.nan
    else:
        a["coefficients"] = a["coefficients"][:, None]
    with pytest.raises(BundleError):
        validate_planetary_arrays(a)


@pytest.mark.parametrize("code", PROFILES)
@pytest.mark.parametrize(
    "mutation", ["empty", "missing_last", "duplicated", "nonfinite", "wrong_header", "binary"]
)
def test_source_structure_refused(code, mutation):
    p = PROFILES[code]
    raw = (F / p["filename"]).read_bytes()
    decoded = gzip.decompress(raw) if p["format"] == "langlais-gzip" else raw
    lines = decoded.splitlines()
    if mutation == "empty":
        decoded = b""
    elif mutation == "missing_last":
        decoded = b"\n".join(lines[:-1])
    elif mutation == "duplicated":
        decoded += b"\n" + lines[-1] + b"\n"
    elif mutation == "nonfinite":
        row = lines[-1].split()
        row[-1] = b"NaN"
        lines[-1] = b" ".join(row)
        decoded = b"\n".join(lines)
    elif mutation == "wrong_header":
        if p["format"] == "gt-text":
            lines = [x for x in lines if not x.startswith(b"#")]
            lines[0] = b"1999.0"
        else:
            lines[0] = b"unrecognised release"
        decoded = b"\n".join(lines)
    else:
        decoded = b"\xff\x00\x80"
    body = gzip.compress(decoded) if p["format"] == "langlais-gzip" else decoded
    with pytest.raises(DriverDataError):
        parse_planetary(body, p)


def test_bounded_gzip_and_object_input():
    with pytest.raises(DriverDataError, match="exceeds"):
        parse_planetary(gzip.compress(b"0" * (4 * 1024 * 1024 + 1)), PROFILES[8])
    with pytest.raises(DriverDataError):
        parse_planetary(b"\x93NUMPYpickle", PROFILES[8])
    with pytest.raises(DriverDataError):
        parse_planetary(b"x" * (1024 * 1024 + 1), PROFILES[1])


def test_sign_of_h_is_index_not_coefficient_sign(arrays):
    assert arrays[1]["coefficients"][2] == 21330.5
    assert arrays[5]["coefficients"][2] == -15684
    assert arrays[6]["coefficients"][2] == -9889
