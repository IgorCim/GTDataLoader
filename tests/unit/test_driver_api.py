"""Driver API/semantic failures. No live network and no pymsis required here."""

from dataclasses import replace
from datetime import datetime, timezone
import hashlib, io, json
from pathlib import Path
import runpy

import numpy as np
import pytest

from gtdataloader import api
from gtdataloader.errors import BundleError, DriverDataError, EnvironmentFailure, RequestError
from gtdataloader.requests import FetchRequest, normalize
from gtdataloader.services import driver_fetch
from gtdataloader.storage.http import HTTPResult
from gtdataloader.converters.weather_quality import verify_center81
from gtdataloader.schemas import MSIS_DTYPE

F = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/stage3_fixtures.py"))


def fixtures(tmp_path):
    return F["write"](tmp_path / "input")


def request(tmp_path, source="omni", **kwargs):
    return FetchRequest(source=source, output_dir=tmp_path / "out", **kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"source": "unknown"},
        {"source": "omni", "date": "2023-02-29"},
        {"source": "omni", "date": "2023-10-15", "start": "2023-10-15"},
        {"source": "omni", "start": "2023-01-01"},
        {"source": "ta15", "start": "2023-01-01T00:01", "end": "2023-01-01T00:10"},
        {"source": "omni", "date": "2023-10-15", "models": ("t15b",)},
        {"source": "omni", "date": "2023-10-15", "models": ("t89", "89")},
        {"source": "omni", "date": "2023-10-15", "models": "t96"},
        {"source": "omni", "date": "2023-10-15", "timeout": True},
        {"source": "omni", "date": "2023-10-15", "timeout": 301},
        {"source": "omni", "date": "2023-10-15", "allow_provider_interpolation": True},
        {"source": "omni", "date": "2023-10-15", "strict_observed_window": True},
        {"source": "omni", "date": "2023-10-15", "dataset": "all"},
        {"source": "omni", "date": "1962-01-01"},
        {"source": "ta15", "date": "1994-01-01"},
        {"source": "omni", "start": "2023-01-01", "end": "2025-01-01"},
        {"source": "omni", "date": "2023-10-15", "offline": "true"},
    ],
)
def test_invalid_requests_before_io(tmp_path, kwargs):
    out = tmp_path / "must-not-create"
    with pytest.raises(RequestError):
        api.fetch(FetchRequest(output_dir=out, **kwargs))
    assert not out.exists()


def test_defaults_and_utc_boundaries(tmp_path):
    one = normalize(request(tmp_path, date="2024-02-29"))
    assert one.models == ("t89", "t96") and one.end - one.start == __import__("datetime").timedelta(
        days=1
    )
    two = normalize(request(tmp_path, start="2023-10-15T03:00+03:00", end="2023-10-15T04:00+03:00"))
    assert two.start == datetime(2023, 10, 15) and two.end == datetime(2023, 10, 15, 1)
    assert not one.output_dir.exists()


def test_default_omni_two_products_and_canonical_masks(tmp_path):
    data = fixtures(tmp_path)
    result = api.fetch(request(tmp_path, date="2023-10-15", input_dir=data))
    assert result["mode"] == "local_import" and [p["model"] for p in result["products"]] == [
        "t89",
        "t96",
    ]
    assert [p["rows"] for p in result["products"]] == [24, 24]
    assert all(Path(p["gt_input_file"]).is_absolute() for p in result["products"])
    rows89 = api.load_inputs(result["products"][0]["gt_input_file"], "89")
    rows96 = api.load_inputs(result["products"][1]["gt_input_file"], "96")
    np.testing.assert_array_equal(rows89["T89_input"], np.full(24, 3))
    np.testing.assert_array_equal(rows96["T96_input"], np.tile([2.3, -25, 4, -3], (24, 1)))
    checked = api.inspect(result["bundle"], rows=2)
    assert len(checked["head"]) == 2 and checked["head"][0]["t89_valid"] is True
    assert checked["metadata"]["science"]["coordinates"] == "GSM"


@pytest.mark.parametrize(
    "codes,expected",
    [
        ([0, 3], 1),
        ([7, 10, 13], 2),
        ([17, 20, 23], 3),
        ([27, 30, 33], 4),
        ([37, 40, 43], 5),
        ([47, 50, 53], 6),
        ([57, 60, 63, 67, 70, 73, 77, 80, 83, 87, 90], 7),
    ],
)
def test_all_kp_categories_from_explicit_reference_table(tmp_path, codes, expected):
    data = tmp_path / "input"
    data.mkdir()
    for i, kp in enumerate(codes):
        (data / "omni2_2023.dat").write_bytes(F["omni"](hours=1, kp=kp))
        result = api.fetch(
            request(
                tmp_path,
                start="2023-10-15",
                end="2023-10-15T01:00",
                models=("t89",),
                input_dir=data,
            )
        )
        assert (
            api.select_inputs(result["bundle"], "t89", "2023-10-15T00:59:59")["values"]["t89"]
            == expected
        )


def test_unselected_t96_missing_allowed_and_selected_failure_atomic(tmp_path):
    data = fixtures(tmp_path)
    (data / "omni2_2023.dat").write_bytes(F["omni"](bz=999.9))
    result = api.fetch(request(tmp_path, date="2023-10-15", models=("t89",), input_dir=data))
    rows = api.load_inputs(result["products"][0]["gt_input_file"], "89")
    assert np.isnan(rows["T96_input"]).all()
    head = api.inspect(result["bundle"], rows=1)["head"][0]
    assert head["t96_valid"] == [True, True, True, False] and head["t96"][3] == 0
    assert api.validate(result["bundle"])["passed"]
    previous = set((tmp_path / "out").iterdir())
    with pytest.raises(DriverDataError):
        api.fetch(request(tmp_path, date="2023-10-15", input_dir=data))
    assert set((tmp_path / "out").iterdir()) == previous


class Client:
    allow_loopback_http = False

    def __init__(self, bodies):
        self.bodies = bodies
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        return HTTPResult(self.bodies[url.rsplit("/", 1)[-1]], url, url, None)


def test_one_source_per_year_cache_and_offline_modes(tmp_path):
    client = Client({"omni2_2023.dat": F["omni"]()})
    cache = api.SourceCache(tmp_path / "cache", client=client)
    req = request(tmp_path, date="2023-10-15")
    one = api.fetch(req, cache=cache)
    two = api.fetch(req, cache=cache)
    offline = api.fetch(replace(req, offline=True), cache=cache)
    assert [one["mode"], two["mode"], offline["mode"]] == [
        "network",
        "validated_cache",
        "offline_replay",
    ]
    assert len(client.calls) == 1
    assert (
        one["source_records"][0]["retrieved_at"]
        == two["source_records"][0]["retrieved_at"]
        == offline["source_records"][0]["retrieved_at"]
    )


def test_cross_year_half_open_interval(tmp_path):
    client = Client(
        {
            "omni2_2023.dat": F["omni"](datetime(2023, 12, 31, 23), 1),
            "omni2_2024.dat": F["omni"](datetime(2024, 1, 1), 1),
        }
    )
    result = api.fetch(
        request(tmp_path, start="2023-12-31T23:00", end="2024-01-01T01:00"),
        cache=api.SourceCache(tmp_path / "cache", client=client),
    )
    assert len(client.calls) == 2 and len(result["source_records"]) == 2
    assert [p["rows"] for p in result["products"]] == [2, 2]


@pytest.mark.parametrize(
    "at,day",
    [
        ("2023-10-15T00:00", "2023-10-15T00:00:00Z"),
        ("2023-10-15T00:59:59.999999", "2023-10-15T00:00:00Z"),
        ("2023-10-15T04:00+03:00", "2023-10-15T01:00:00Z"),
    ],
)
def test_selection_containing_hour(tmp_path, at, day):
    data = fixtures(tmp_path)
    r = api.fetch(request(tmp_path, date="2023-10-15", input_dir=data))
    assert api.select_inputs(r["bundle"], "t96", at)["date"] == day


@pytest.mark.parametrize("at", ["2023-10-14T23:59:59", "2023-10-16T00:00:00"])
def test_selection_outside_never_clamps(tmp_path, at):
    data = fixtures(tmp_path)
    r = api.fetch(request(tmp_path, date="2023-10-15", input_dir=data))
    with pytest.raises(DriverDataError):
        api.select_inputs(r["bundle"], "t89", at)


def test_ta15_full_fields_flags_and_containing_slot(tmp_path):
    data = fixtures(tmp_path)
    req = request(
        tmp_path, "ta15", start="2023-01-01T00:30", end="2023-01-01T01:30", input_dir=data
    )
    r = api.fetch(req)
    value = api.select_inputs(r["bundle"], "t15b", "2023-01-01T00:34:59")
    assert value["date"] == "2023-01-01T00:30:00Z"
    assert value["values"]["tilt_gsw_rad"] == -0.4 and value["values"]["velocity_gse_km_s"] == [
        -600,
        -20,
        -10,
    ]
    assert "GSW" in value["coordinates"] and "GSE" in value["coordinates"]
    (data / "2023_OMNI_5m_with_TA15_drivers.dat").write_bytes(F["ta15"](flag=2))
    with pytest.raises(DriverDataError):
        api.fetch(req)
    allowed = api.fetch(replace(req, allow_provider_interpolation=True))
    assert api.inspect(allowed["bundle"], rows=1)["head"][0]["imf_flag"] == 2


@pytest.mark.parametrize(
    "flag,bindex", [(0, 0.3), (3, 0.3), (1, -0.01), (1, 2.01), (1, float("nan"))]
)
def test_ta15_bad_quality_never_publishes(tmp_path, flag, bindex):
    data = fixtures(tmp_path)
    (data / "2023_OMNI_5m_with_TA15_drivers.dat").write_bytes(F["ta15"](flag=flag, bindex=bindex))
    with pytest.raises(DriverDataError):
        api.fetch(
            request(
                tmp_path,
                "ta15",
                start="2023-01-01T00:30",
                end="2023-01-01T01:30",
                input_dir=data,
                allow_provider_interpolation=True,
            )
        )
    assert not (tmp_path / "out").exists()


def test_convert_arbitrary_named_file_and_export_new_bundle(tmp_path):
    path = tmp_path / "my-source.txt"
    path.write_bytes(F["omni"]())
    original = api.convert(request(tmp_path, date="2023-10-15", include_gt=False), path)
    assert all(p["gt_input_file"] is None for p in original["products"])
    before = api.validate(original["bundle"])
    result = api.export(original["bundle"], tmp_path / "exports")
    assert result["bundle"] != original["bundle"] and result["mode"] == "offline_replay"
    assert all(Path(p["gt_input_file"]).is_file() for p in result["products"])
    assert api.validate(original["bundle"]) == before


def test_worker_reports_localized_error_with_non_utf8_diagnostics(monkeypatch):
    monkeypatch.setattr(
        driver_fetch,
        "_WORKER",
        "import os, sys\n"
        "print('Ошибка DLL', file=sys.stderr, flush=True)\n"
        "os.write(2, b'Native diagnostic: \\xcf\\xee\\xeb\\xe8\\xf2\\xe8\\xea\\xe0\\n')\n"
        "sys.exit(1)\n",
    )
    with pytest.raises(EnvironmentFailure, match="Ошибка DLL") as error:
        driver_fetch.run_atmosphere("", datetime(2024, 10, 6), datetime(2024, 10, 7))
    assert "Native diagnostic:" in str(error.value)


def fake_atmosphere(monkeypatch, *, full=False, bad=None):
    monkeypatch.setattr(driver_fetch, "ensure_environment", lambda source: None)
    rows = np.empty(1, dtype=MSIS_DTYPE)
    rows[0] = (
        np.datetime64("2024-09-10"),
        100 if full else 102,
        100 if full else 110,
        np.ones(7) if full else [4, 25, 24, 23, 22, 17.5, 9.5],
    )
    if bad == "date":
        rows["date"] += np.timedelta64(1, "h")
    if bad == "f107":
        rows["f107"] += 1
    if bad == "ap":
        rows["ap"][0, -1] += 0.5
    monkeypatch.setattr(driver_fetch, "run_atmosphere", lambda *args: (rows, "synthetic-worker"))


def test_atmosphere_manual_arithmetic_and_unverified_window(tmp_path, monkeypatch):
    fake_atmosphere(monkeypatch)
    data = fixtures(tmp_path)
    r = api.fetch(
        request(tmp_path, "celestrak", start="2024-09-10", end="2024-09-10T01:00", input_dir=data)
    )
    row = api.select_inputs(r["bundle"], "nrlmsis", "2024-09-10T00:59")
    assert row["values"]["ap"] == [4, 25, 24, 23, 22, 17.5, 9.5]
    assert (
        row["values"]["f107"] == 102 and row["values"]["center81_observed_window_verified"] is False
    )
    assert any("unverified" in x for x in r["limitations"])


@pytest.mark.parametrize("bad", ["date", "f107", "ap"])
def test_bad_worker_result_refused(tmp_path, monkeypatch, bad):
    fake_atmosphere(monkeypatch, bad=bad)
    data = fixtures(tmp_path)
    with pytest.raises(DriverDataError):
        api.fetch(
            request(
                tmp_path, "celestrak", start="2024-09-10", end="2024-09-10T01:00", input_dir=data
            )
        )
    assert not (tmp_path / "out").exists()


def test_strict_observed_81day_window(tmp_path, monkeypatch):
    fake_atmosphere(monkeypatch, full=True)
    data = fixtures(tmp_path)
    r = api.fetch(
        request(
            tmp_path,
            "celestrak",
            start="2024-09-10",
            end="2024-09-10T01:00",
            input_dir=data / "strict",
            strict_observed_window=True,
        )
    )
    assert (
        api.select_inputs(r["bundle"], "nrlmsis", "2024-09-10")["values"][
            "center81_observed_window_verified"
        ]
        is True
    )
    (data / "strict" / "SW-Last5Years.csv").write_bytes(F["weather"]())
    with pytest.raises(DriverDataError):
        api.fetch(
            request(
                tmp_path,
                "celestrak",
                start="2024-09-10",
                end="2024-09-10T01:00",
                input_dir=data / "strict",
                strict_observed_window=True,
            )
        )


@pytest.mark.parametrize(
    "mutation",
    [
        "coordinates",
        "units",
        "source_hash",
        "coverage",
        "selected_models",
        "request_time",
        "gt_content",
    ],
)
def test_semantic_links_fail_even_after_rehash(tmp_path, mutation):
    data = fixtures(tmp_path)
    result = api.fetch(request(tmp_path, date="2023-10-15", input_dir=data))
    root = Path(result["bundle"])
    manifest = json.loads((root / "manifest.json").read_text())
    if mutation == "coordinates":
        manifest["science"]["coordinates"] = "GSW"
    elif mutation == "units":
        manifest["science"]["units"]["Pdyn"] = "nT"
    elif mutation == "source_hash":
        manifest["quality"][0]["source_records"][0]["sha256"] = "0" * 64
    elif mutation == "coverage":
        manifest["coverage"]["actual"]["end_exclusive"] = "2023-10-17T00:00:00Z"
    elif mutation == "selected_models":
        manifest["processing"][0]["request"]["models"] = ["t15b"]
    elif mutation == "request_time":
        manifest["processing"][0]["request"]["start"] = "2023-10-15T01:00:00Z"
    elif mutation == "gt_content":
        path = root / "gt/t89.npy"
        rows = np.load(path, allow_pickle=False)
        rows["T89_input"] = 4
        np.save(path, rows, allow_pickle=False)
        entry = next(x for x in manifest["files"] if x["path"] == "gt/t89.npy")
        entry["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    body = json.dumps(manifest).encode()
    (root / "manifest.json").write_bytes(body)
    report = json.loads((root / "validation.json").read_text())
    report["manifest_sha256"] = hashlib.sha256(body).hexdigest()
    (root / "validation.json").write_text(json.dumps(report))
    with pytest.raises(BundleError):
        api.validate(root)


def test_observed_today_does_not_prove_all_centered_days(tmp_path, monkeypatch):
    import csv

    fake_atmosphere(monkeypatch, full=True)
    data = fixtures(tmp_path)
    records = list(csv.DictReader(io.StringIO(F["weather"](full_window=True).decode())))
    next(x for x in records if x["DATE"] == "2024-08-20")["F10.7_DATA_TYPE"] = "PRD"
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=F["HEADER"])
    writer.writeheader()
    writer.writerows(records)
    (data / "strict" / "SW-Last5Years.csv").write_text(stream.getvalue())
    req = request(
        tmp_path, "celestrak", start="2024-09-10", end="2024-09-10T01:00", input_dir=data / "strict"
    )
    assert api.fetch(req)["products"][0]["rows"] == 1
    with pytest.raises(DriverDataError):
        api.fetch(replace(req, strict_observed_window=True))


@pytest.mark.parametrize("delta,valid", [(0, True), (0.1, True), (0.12, False)])
def test_explicit_centered_mean_quantization_tolerance(delta, valid):
    import csv

    records = list(csv.DictReader(io.StringIO(F["weather"](full_window=True).decode())))
    next(x for x in records if x["DATE"] == "2024-09-10")["F10.7_OBS_CENTER81"] = str(100 + delta)
    if valid:
        value = verify_center81(records, datetime(2024, 9, 10), datetime(2024, 9, 10, 1), True)
        assert value["observed_window_verified"] and value["max_difference_sfu"] <= 0.11
    else:
        with pytest.raises(DriverDataError):
            verify_center81(records, datetime(2024, 9, 10), datetime(2024, 9, 10, 1), True)
