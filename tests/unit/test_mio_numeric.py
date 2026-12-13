"""MIO raw order, completeness and independently generated Fourier diagnostics."""

from pathlib import Path
import io
import numpy as np
import pytest
from gtdataloader.mio_profiles import PROFILES, COEFFICIENT_ATOL_NT
from gtdataloader.parsers.mio import parse_mio
from gtdataloader.converters.mio import convert_mio
from gtdataloader.validation.mio import validate_mio_arrays
from gtdataloader.mio_math import phase_coefficients
from gtdataloader.errors import DriverDataError, BundleError, RequestError

F = Path(__file__).resolve().parents[1] / "reference/mio"


@pytest.fixture(scope="module", params=list(PROFILES))
def data(request):
    p = PROFILES[request.param]
    raw = (F / p["filename"]).read_bytes()
    return p, raw, convert_mio(parse_mio(raw, p), p)


def test_full_source_roundtrip(data):
    p, raw, a = data
    lines = [
        l for l in raw.decode("ascii").splitlines() if l.strip() and not l.lstrip().startswith("#")
    ]
    expected = np.loadtxt(io.StringIO("\n".join(lines[1:])))
    assert expected.shape == (2736, 52)
    assert np.array_equal(a["qs"].reshape(1368, 50), expected[:1368, 2:])
    assert np.array_equal(a["gh"].reshape(1368, 50), expected[1368:, 2:])
    assert sum(a[k].size for k in ["qs", "gh"]) == 136800
    assert np.array_equal(a["n"][:8], [1, 1, 1, 2, 2, 2, 2, 2])
    assert np.array_equal(a["m"][:8], [0, 1, -1, 0, 1, -1, 2, -2])
    assert a["n"][-1] == 60 and a["m"][-1] == -12
    assert validate_mio_arrays(a) == p


@pytest.mark.parametrize(
    "fault",
    [
        "short",
        "extra",
        "width",
        "nan",
        "inf",
        "duplicate",
        "second-block",
        "header",
        "fraction-index",
        "unicode",
        "line-limit",
        "bytes-limit",
    ],
)
def test_malformed_raw_refused(data, fault):
    p, raw, _ = data
    l = raw.decode("ascii").splitlines()
    h = next(i for i, s in enumerate(l) if s.strip() and not s.startswith("#"))
    first = h + 1
    if fault == "short":
        l.pop()
    elif fault == "extra":
        l.append(l[-1])
    elif fault == "width":
        l[first] = " ".join(l[first].split()[:-1])
    elif fault in {"nan", "inf"}:
        row = l[first].split()
        row[2] = fault
        l[first] = " ".join(row)
    elif fault == "duplicate":
        l[first + 1] = l[first]
    elif fault == "second-block":
        l[first + 1368], l[first + 1369] = l[first + 1369], l[first + 1368]
    elif fault == "header":
        row = l[h].split()
        row[8] = "111"
        l[h] = " ".join(row)
    elif fault == "fraction-index":
        l[first] = "1.0 " + " ".join(l[first].split()[1:])
    elif fault == "unicode":
        l[first] = "☀"
    elif fault == "line-limit":
        l[first] = "1 " * 4096
    elif fault == "bytes-limit":
        l = [" " * (3 * 1024 * 1024 + 1)]
    with pytest.raises(DriverDataError):
        parse_mio("\n".join(l).encode("utf-8"), p)


@pytest.mark.parametrize(
    "field", ["profile", "header", "n", "m", "p", "s", "qs", "gh", "extra", "missing"]
)
def test_canonical_shape_dtype_order(data, field):
    _, _, a = data
    b = {k: v.copy() for k, v in a.items()}
    if field == "extra":
        b["unclaimed"] = np.array(0)
    elif field == "missing":
        del b["gh"]
    elif field == "profile":
        b[field] = np.array(99, dtype="<i2")
    elif field in {"qs", "gh"}:
        b[field] = b[field].transpose(0, 2, 1, 3)[:, :4]
    else:
        b[field].flat[0] += 1
    with pytest.raises(BundleError):
        validate_mio_arrays(b)


@pytest.mark.parametrize("field", ["header", "n", "m", "p", "s", "qs", "gh"])
def test_dtype_and_nonfinite_refused(data, field):
    _, _, a = data
    b = dict(a)
    b[field] = b[field].astype("f4")
    with pytest.raises(BundleError):
        validate_mio_arrays(b)
    b = dict(a)
    b[field] = b[field].astype("f8")
    b[field].flat[0] = np.nan
    with pytest.raises(BundleError):
        validate_mio_arrays(b)


@pytest.mark.parametrize(
    "season,mut,f107",
    [(0.0, 0.0, 0.0), (0.25, 6.0, 70.0), (0.5, 12.0, 140.0), (0.999, 23.999, 240.0)],
)
@pytest.mark.parametrize("component", ["primary", "induced"])
def test_flux_scaling_and_radial_continuity(data, season, mut, f107, component):
    _, _, a = data
    x = phase_coefficients(
        a, season=season, mut=mut, f107=f107, component=component, region="below"
    )
    base = phase_coefficients(
        a, season=season, mut=mut, f107=0.0, component=component, region="below"
    )
    np.testing.assert_allclose(x, base * (1 + 0.01485 * f107), rtol=1e-14, atol=1e-13)
    above = phase_coefficients(
        a, season=season, mut=mut, f107=f107, component=component, region="above"
    )
    if component == "induced":
        assert np.array_equal(x, above)
    else:
        # -n*(r/a)^(n-1)*q vs (n+1)*(a/r)^(n+2)*g for B_r at the sheet.
        n = a["n"].astype(float)
        r = 1 + 110 / 6371.2
        np.testing.assert_allclose(
            -n * r ** (n - 1) * x, (n + 1) / r ** (n + 2) * above, rtol=3e-14, atol=1e-10
        )


@pytest.mark.parametrize(
    "key,value",
    [
        ("season", 1),
        ("season", -1),
        ("season", True),
        ("season", None),
        ("season", float("nan")),
        ("season", 10**1000),
        ("mut", 24),
        ("mut", -1),
        ("mut", []),
        ("mut", float("inf")),
        ("f107", -1),
        ("f107", None),
        ("f107", 10**1000),
        ("f107", float("nan")),
        ("component", "total"),
        ("component", []),
        ("region", "auto"),
        ("region", {}),
    ],
)
def test_phase_input_is_explicit_and_bounded(data, key, value):
    args = dict(season=0.25, mut=12.0, f107=70.0, component="primary", region="above")
    args[key] = value
    with pytest.raises(RequestError):
        phase_coefficients(data[2], **args)


def test_independent_reference_all_terms(data):
    p, _, a = data
    # This fixture must be generated solely by pinned unmodified ESA-VirES, not Loader.
    with np.load(F / (p["model"] + "-eox-reference.npz"), allow_pickle=False) as r:
        assert np.array_equal(r["qs"], a["qs"]) and np.array_equal(r["gh"], a["gh"])
        assert np.array_equal(r["nm"], np.column_stack([a["n"], a["m"]]))
        for j, (season, mut, f107) in enumerate(r["phase_cases"]):
            for component in ["primary", "induced"]:
                for region in ["below", "above"]:
                    actual = phase_coefficients(
                        a,
                        season=float(season),
                        mut=float(mut),
                        f107=float(f107),
                        component=component,
                        region=region,
                    )
                    np.testing.assert_allclose(
                        actual, r[component + "_" + region][j], rtol=0, atol=COEFFICIENT_ATOL_NT
                    )
