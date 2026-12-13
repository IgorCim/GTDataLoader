"""Independent exact-version MAT/ChaosMagPy checks; complete multi-block errors."""

from copy import deepcopy
import hashlib, json
from pathlib import Path
import numpy as np
import pytest
from gtdataloader.bspline import basis_matrix, evaluate_spline
from gtdataloader.converters.shc import reconstruct_shc, shc_coefficients_at, chaos_time
from gtdataloader.parsers.shc import parse_shc
from gtdataloader.errors import BundleError, DriverDataError, RequestError
from gtdataloader.validation.shc import validate_shc_arrays

F = Path(__file__).resolve().parents[1] / "reference/chaos"
META = json.loads((F / "reference.json").read_text())


@pytest.fixture(
    scope="module",
    params=[("7.18", "core"), ("7.18", "static"), ("8.5", "core"), ("8.5", "static")],
)
def model(request):
    version, component = request.param
    body = (F / f"CHAOS-{version}_{component}.shc").read_bytes()
    a, errors = reconstruct_shc(parse_shc(body), version, component)
    with np.load(F / f"CHAOS-{version}_{component}.npz", allow_pickle=False) as archive:
        reference = {k: archive[k] for k in archive.files}
    return version, component, a, errors, reference


def test_full_author_mat_and_shc_coefficients(model):
    version, component, a, errors, ref = model
    validate_shc_arrays(a)
    values = (
        evaluate_spline(
            a["b0_knots"], a["b0_spline_coefficients"], int(a["b0_parameters"][3]), ref["times"]
        )
        if component == "core"
        else a["b0_spline_coefficients"]
    )
    np.testing.assert_allclose(
        values, ref["coefficients"], rtol=0, atol=META["coefficient_atol_nt"]
    )
    np.testing.assert_allclose(values, ref["shc_coefficients"], rtol=0, atol=1e-7)
    assert max(errors) <= 1e-5
    name = f"{version}/{component}"
    record = META["models"][name]
    assert hashlib.sha256((F / record["file"]).read_bytes()).hexdigest() == record["sha256"]
    assert (
        hashlib.sha256((F / f"CHAOS-{version}_{component}.shc").read_bytes()).hexdigest()
        == record["shc_sha256"]
    )


def test_exact_source_samples_indices_and_masks(model):
    _, component, a, _, _ = model
    p = a["b0_parameters"]
    nmin, nmax, count, order, step = map(int, p)
    assert (nmin, nmax, order, step) == ((1, 20, 6, 5) if component == "core" else (21, 185, 1, 0))
    assert len(a["b0_n"]) == nmax * (nmax + 2) - (nmin * nmin - 1)
    assert np.all(a["b0_presence"])
    actual = evaluate_spline(
        a["b0_knots"], a["b0_spline_coefficients"], order, (a["b0_times"] - 2000) * 365.25
    )
    np.testing.assert_allclose(actual, a["b0_samples"], rtol=0, atol=1e-5)


def test_closed_core_boundaries_and_timeless_static(model):
    _, component, a, _, _ = model
    first, last = a["b0_times"][[0, -1]]
    for year in [float(first), float(last)]:
        assert np.all(np.isfinite(shc_coefficients_at(a, year)[0]["coefficients"]))
    if component == "core":
        for year in [first - 1e-8, last + 1e-8]:
            with pytest.raises(DriverDataError):
                shc_coefficients_at(a, float(year))
    else:
        one = shc_coefficients_at(a, "1800-01-01")[0]["coefficients"]
        two = shc_coefficients_at(a, "2200-01-01")[0]["coefficients"]
        np.testing.assert_array_equal(one, two)


def polynomial_source(order, nmin=1, nmax=1):
    step = 0 if order == 1 else order - 1
    times = np.array([2000.0]) if order == 1 else np.linspace(2000.0, 2002.0, 2 * step + 1)
    rows = [f"{nmin} {nmax} {len(times)} {order} {step}", " ".join(map(str, times))]
    for n in range(nmin, nmax + 1):
        for m in range(n + 1):
            for kind in [0, 1] if m else [0]:
                scale = n * 10 + m + kind / 10
                values = scale + (times - 2000) ** (order - 1)
                rows.append(f"{n} {-m if kind else m} " + " ".join(map(str, values)))
    return ("# synthetic analytic polynomial\n" + "\n".join(rows) + "\n").encode()


@pytest.mark.parametrize("order", [1, 2, 3, 4, 5, 6])
def test_synthetic_exact_polynomials_all_orders(order):
    p = parse_shc(polynomial_source(order))
    a, _ = reconstruct_shc(p, "7.18", "core")
    validate_shc_arrays(a)
    for year in np.linspace(2000, 2002, 17):
        result = shc_coefficients_at(a, float(year))[0]["coefficients"]
        expected = np.array([10.0, 11.0, 11.1]) + (year - 2000) ** (order - 1)
        np.testing.assert_allclose(result, expected, rtol=0, atol=1e-10)


def test_all_blocks_comments_and_different_time_laws_are_retained():
    source = (
        polynomial_source(4)
        + b"# between blocks\n"
        + polynomial_source(1, 2, 2)
        + b"# trailing comment\n"
    )
    parsed = parse_shc(source)
    assert len(parsed["blocks"]) == 2 and len(parsed["comments"]) == 4
    a, _ = reconstruct_shc(parsed, "8.5", "core")
    validate_shc_arrays(a)
    result = shc_coefficients_at(a, 2001.0)[0]
    assert len(result["coefficients"]) == 8
    np.testing.assert_allclose(result["coefficients"][:3], [11.0, 12.0, 12.1], rtol=0, atol=1e-10)
    np.testing.assert_allclose(
        result["coefficients"][3:], [21.0, 22.0, 22.1, 23.0, 23.1], rtol=0, atol=1e-10
    )


@pytest.mark.parametrize(
    "mutation",
    [
        "missing",
        "duplicate",
        "wrong_sign",
        "wrong_order",
        "nan",
        "overflow",
        "bad_int",
        "bad_step",
        "tail",
        "degree",
        "allocation",
        "time_order",
        "extra",
        "overlap",
        "empty",
        "html",
        "nonascii",
    ],
)
def test_bad_shc_refused(mutation):
    text = polynomial_source(4).decode()
    lines = text.splitlines()
    if mutation == "missing":
        lines.pop()
    elif mutation == "duplicate":
        lines[-1] = lines[-2]
    elif mutation == "wrong_sign":
        lines[-1] = lines[-1].replace("1 -1", "1 1", 1)
    elif mutation == "wrong_order":
        lines[-1], lines[-2] = lines[-2], lines[-1]
    elif mutation in ["nan", "overflow"]:
        cells = lines[3].split()
        cells[2] = "nan" if mutation == "nan" else "1e999"
        lines[3] = " ".join(cells)
    elif mutation == "bad_int":
        lines[1] = "1.0 1 7 4 3"
    elif mutation == "bad_step":
        lines[1] = "1 1 7 4 2"
    elif mutation == "tail":
        lines[1] = "1 1 6 4 3"
    elif mutation == "degree":
        lines[1] = "1 186 7 4 3"
    elif mutation == "allocation":
        lines[1] = "1 185 1021 6 5"
    elif mutation == "time_order":
        lines[2] = " ".join(["2000"] * 7)
    elif mutation == "extra":
        lines.append("unknown")
    body = ("\n".join(lines) + "\n").encode()
    if mutation == "overlap":
        body += polynomial_source(1)
    if mutation == "empty":
        body = b"# only comments\n"
    if mutation == "html":
        body = b"<html>error</html>"
    if mutation == "nonascii":
        body += b"\xff"
    with pytest.raises(DriverDataError):
        parse_shc(body)


@pytest.mark.parametrize(
    "key",
    [
        "parameters",
        "n",
        "m",
        "kind",
        "times",
        "samples",
        "presence",
        "knots",
        "spline_coefficients",
    ],
)
def test_numeric_schema_refuses_missing_or_wrong_type(key):
    a, _ = reconstruct_shc(parse_shc(polynomial_source(6)), "8.5", "core")
    b = deepcopy(a)
    del b["b0_" + key]
    with pytest.raises(BundleError):
        validate_shc_arrays(b)
    b = deepcopy(a)
    b["b0_" + key] = b["b0_" + key].astype("f4")
    with pytest.raises(BundleError):
        validate_shc_arrays(b)


@pytest.mark.parametrize("at", [None, True, False, float("nan"), float("inf"), "bad", "2023-02-29"])
def test_bad_time_request(at):
    with pytest.raises(RequestError):
        chaos_time(at)


def test_chaos_calendar_time_is_not_igrf_calendar_decimal_year():
    assert chaos_time("2024-02-29T12:00Z")[0] == 8825.5
    assert chaos_time("2024-02-29T15:00+03:00")[0] == 8825.5
    assert chaos_time(2024.5)[0] == 24.5 * 365.25
