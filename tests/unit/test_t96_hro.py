"""Independent examples for the requested nearest-hour Dst rule and public path."""

from dataclasses import replace
from datetime import datetime, timedelta
from copy import deepcopy
import io
import json
from pathlib import Path
import shutil

import numpy as np
import pytest

from gtdataloader import api
from gtdataloader.cli_commands import main
from gtdataloader.converters.t96_hro import dst_timestamp, required_dst_hours
from gtdataloader.errors import BundleError, DriverDataError, RequestError, CacheMiss
from gtdataloader.integrations.gt_t96_hro import check_series
from gtdataloader.storage.http import HTTPResult
from gtdataloader.t96_requests import T96HRORequest, normalize_t96


START = datetime(2023, 10, 15, 12)


def hro_row(stamp, pressure=2.5, by=3.0, bz=-4.0):
    values = ["0"] * 49
    values[:4] = [str(stamp.year), str(stamp.timetuple().tm_yday), str(stamp.hour), str(stamp.minute)]
    # Unneeded solar wind and GSE IMF may be missing: T96 reads pressure/GSM IMF.
    values[14:17] = ["9999.99"] * 3
    values[17:19] = list(map(str, (by, bz)))
    values[21:25] = ["99999.9"] * 4
    values[25] = "999.99"
    values[27] = str(pressure)
    return " ".join(values)


def omni_row(stamp, dst):
    values = ["0"] * 55
    values[:3] = [str(stamp.year), str(stamp.timetuple().tm_yday), str(stamp.hour)]
    values[38], values[28], values[40], values[15], values[16] = "99", "99.99", str(dst), "999.9", "999.9"
    return " ".join(values)


def bodies(start=START, count=12, pressure=2.5):
    rows = {}
    for i in range(count):
        stamp = start + timedelta(minutes=5 * i)
        name = f"omni_5min{stamp.year}.asc"
        rows.setdefault(name, []).append(hro_row(stamp, pressure))
    for i, stamp in enumerate(required_dst_hours(start, start + timedelta(minutes=5 * count))):
        name = f"omni2_{stamp.year}.dat"
        rows.setdefault(name, []).append(omni_row(stamp, -10 - 10 * i))
    return {name: ("\n".join(lines) + "\n").encode("ascii") for name, lines in rows.items()}


def local_request(tmp_path, dataset="hro", start=START, count=12, **changes):
    folder = tmp_path / "inputs"
    folder.mkdir(exist_ok=True)
    for name, body in bodies(start, count).items():
        (folder / name).write_bytes(body)
    request = T96HRORequest(dataset, start=start, end=start + timedelta(minutes=count * 5),
                            input_dir=folder, output_dir=tmp_path / "outputs")
    return replace(request, **changes)


@pytest.mark.parametrize("minute", range(0, 60, 5))
def test_all_twelve_dst_assignments(minute):
    actual = dst_timestamp(START.replace(minute=minute))
    assert actual == START + timedelta(hours=0 if minute <= 30 else 1)


@pytest.mark.parametrize("stamp,expected", [
    (datetime(2023, 12, 31, 23, 30), datetime(2023, 12, 31, 23)),
    (datetime(2023, 12, 31, 23, 35), datetime(2024, 1, 1)),
    (datetime(2024, 2, 28, 23, 55), datetime(2024, 2, 29)),
    (datetime(2024, 2, 29, 23, 35), datetime(2024, 3, 1)),
])
def test_calendar_boundaries(stamp, expected):
    assert dst_timestamp(stamp) == expected


@pytest.mark.parametrize("dataset", ["hro", "hro2"])
def test_public_conversion_and_handoff(tmp_path, dataset):
    request = local_request(tmp_path, dataset)
    result = api.fetch(request)
    assert result["omni_dataset"] == dataset and result["mode"] == "local_import"
    assert result["products"][0]["rows"] == 12
    assert result["products"][0]["gt_input_file"] is None  # no misleading hourly legacy file
    preview = api.inspect(result["bundle"], rows=12)["head"]
    assert [r["t96"][1] for r in preview] == [-10] * 7 + [-20] * 5
    assert [r["dst_time"] for r in preview] == ["2023-10-15T12:00:00Z"] * 7 + ["2023-10-15T13:00:00Z"] * 5
    assert all(r["t96"][0] == 2.5 and r["t96"][2:] == [3, -4] for r in preview)
    prepared = api.prepare_gt(result["bundle"], tmp_path / "gt", model="T96")
    checked = api.validate_gt_input(prepared["gt_input_file"])
    assert checked["passed"] and prepared["time"]["step_seconds"] == 300
    assert api.select_inputs(result["bundle"], "T96", "2023-10-15T12:34:59.999999")["values"]["t96"][1] == -10
    assert api.select_inputs(result["bundle"], "T96", "2023-10-15T12:35:00Z")["values"]["t96"][1] == -20
    with pytest.raises(DriverDataError):
        api.select_inputs(result["bundle"], "T96", "2023-10-15T13:00:00Z")
    with pytest.raises(RequestError, match="prepare-gt"):
        api.export(result["bundle"], tmp_path / "legacy-export")


@pytest.mark.parametrize("dataset", ["hro", "hro2"])
def test_new_year_requires_next_omni2_year_even_if_hro_ends_before_it(tmp_path, dataset):
    request = local_request(tmp_path, dataset, datetime(2023, 12, 31, 23, 30), 6)
    result = api.fetch(request)
    assert {Path(r["path"]).name for r in result["source_records"]} == {
        "omni_5min2023.asc", "omni2_2023.dat", "omni2_2024.dat"}
    head = api.inspect(result["bundle"], rows=6)["head"]
    assert head[0]["t96"][1] == -10
    assert head[1]["dst_time"] == "2024-01-01T00:00:00Z"
    assert all(row["t96"][1] == -20 for row in head[1:])


@pytest.mark.parametrize("minute,expected_hour", [(30, 12), (35, 13)])
def test_does_not_require_unselected_dst_hour(tmp_path, minute, expected_hour):
    start = START.replace(minute=minute)
    request = local_request(tmp_path, start=start, count=1)
    result = api.fetch(request)
    # The fixture only supplies the selected hour. Its first Dst is -10.
    row = api.inspect(result["bundle"], rows=1)["head"][0]
    assert row["dst_time"] == f"2023-10-15T{expected_hour:02}:00:00Z"
    assert row["t96"][1] == -10


@pytest.mark.parametrize("dst", [99999, -99999, "nan", "inf"])
def test_selected_dst_missing_is_refused_not_replaced(tmp_path, dst):
    request = local_request(tmp_path, start=START.replace(minute=35), count=1)
    # A valid earlier Dst cannot replace the missing/invalid selected next hour.
    (request.input_dir / "omni2_2023.dat").write_text(
        omni_row(START, -5) + "\n" + omni_row(START + timedelta(hours=1), dst), encoding="ascii")
    with pytest.raises(DriverDataError, match="Dst"):
        api.fetch(request)
    assert not request.output_dir.exists()


def test_absent_next_hour_is_refused(tmp_path):
    request = local_request(tmp_path, start=START.replace(minute=35), count=1)
    (request.input_dir / "omni2_2023.dat").write_text(omni_row(START, -5), encoding="ascii")
    with pytest.raises(DriverDataError, match="Missing selected Dst"):
        api.fetch(request)


@pytest.mark.parametrize("field,value", [("pressure", 99.99), ("pressure", 0), ("by", 9999.99), ("bz", 9999.99)])
def test_bad_hro_values_refused(tmp_path, field, value):
    request = local_request(tmp_path, count=1)
    (request.input_dir / "omni_5min2023.asc").write_text(hro_row(START, **{field: value}), encoding="ascii")
    with pytest.raises(DriverDataError):
        api.fetch(request)


@pytest.mark.parametrize("changes", [
    {"dataset": "omni2"}, {"dataset": "unknown"}, {"timeout": True}, {"timeout": 0},
    {"timeout": 301}, {"offline": "yes"}, {"offline": True}, {"start": "2023-10-15T12:01"},
    {"end": START}, {"start": "1980-01-01", "end": "1980-01-02"},
    {"date": "2023-10-15"},
])
def test_request_failures_before_writes(tmp_path, changes):
    request = replace(local_request(tmp_path), **changes)
    with pytest.raises(RequestError):
        api.fetch(request)
    assert not request.output_dir.exists()


def test_timezone_and_date_requests(tmp_path):
    request = local_request(tmp_path)
    normalized = normalize_t96(replace(request, start="2023-10-15T15:00+03:00", end="2023-10-15T16:00+03:00"))
    assert normalized.start == START and normalized.end == START + timedelta(hours=1)
    day = normalize_t96(replace(request, start=None, end=None, date="2024-02-29"))
    assert day.end == datetime(2024, 3, 1)


class Client:
    def __init__(self):
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        data = bodies(pressure=2.7 if "/modified/" in url else 2.5)
        return HTTPResult(data[url.rsplit("/", 1)[-1]], url, url, None)


def test_dataset_separation_cache_and_offline(tmp_path):
    client = Client()
    cache = api.SourceCache(tmp_path / "cache", client=client)
    request = T96HRORequest("hro", start=START, end=START + timedelta(hours=1), output_dir=tmp_path / "out")
    first = api.fetch(request, cache=cache)
    second = api.fetch(request, cache=cache)
    offline = api.fetch(replace(request, offline=True), cache=cache)
    modified = api.fetch(replace(request, dataset="hro2"), cache=cache)
    assert [r["mode"] for r in [first, second, offline, modified]] == ["network", "validated_cache", "offline_replay", "network"]
    assert len(client.calls) == 3
    assert "/modified/" in client.calls[-1]
    assert api.inspect(first["bundle"], rows=1)["head"][0]["t96"][0] == 2.5
    assert api.inspect(modified["bundle"], rows=1)["head"][0]["t96"][0] == 2.7


def test_empty_cache_refused(tmp_path):
    with pytest.raises(CacheMiss):
        api.fetch(T96HRORequest("hro", start=START, end=START + timedelta(hours=1),
                               output_dir=tmp_path / "out", offline=True))


@pytest.mark.parametrize("dataset", ["hro", "hro2"])
def test_cli_convert_and_inspect(tmp_path, dataset, capsys):
    request = local_request(tmp_path, dataset)
    code = main(["convert", "--source", "omni", "--model", "T96", "--omni-dataset", dataset,
                 "--start", START.isoformat(), "--end", (START + timedelta(hours=1)).isoformat(),
                 "--input", str(request.input_dir), "--output-dir", str(request.output_dir), "--json"])
    assert code == 0
    result = json.loads(capsys.readouterr().out)["result"]
    assert result["omni_dataset"] == dataset and result["products"][0]["rows"] == 12


@pytest.mark.parametrize("extra", [["--model", "t89"], ["--source", "celestrak"], ["--format", "gt-npy"]])
def test_cli_rejects_incompatible_modes(tmp_path, extra, capsys):
    args = ["convert", "--source", "omni", "--omni-dataset", "hro", "--date", "2023-10-15",
            "--input", str(tmp_path), "--output-dir", str(tmp_path / "out"), "--json", *extra]
    assert main(args) == 2
    assert json.loads(capsys.readouterr().out)["error"]["code"] == 2
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("mutation", ["dst_time", "same_hour", "invalid_mask", "wrong_grid", "wrong_dtype", "nonfinite"])
def test_numeric_contract_refuses_self_consistent_repacked_bad_inputs(tmp_path, mutation):
    result = api.fetch(local_request(tmp_path))
    with np.load(result["products"][0]["canonical_file"], allow_pickle=False) as file:
        arrays = {key: file[key].copy() for key in file.files}
    if mutation == "dst_time":
        arrays["dst_time"][6] += np.timedelta64(1, "h")
    elif mutation == "same_hour":
        arrays["t96"][1, 1] = -999
    elif mutation == "invalid_mask":
        arrays["t96_valid"][0, 1] = False
    elif mutation == "wrong_grid":
        arrays["date"][0] += np.timedelta64(1, "s")
    elif mutation == "wrong_dtype":
        arrays["t96"] = arrays["t96"].astype("f4")
    else:
        arrays["t96"][0, 1] = np.nan
    def require(condition, message):
        if not condition:
            raise BundleError(message)
    with pytest.raises(BundleError):
        check_series(arrays, require)


def test_tamper_refused_after_handoff(tmp_path):
    result = api.fetch(local_request(tmp_path))
    prepared = api.prepare_gt(result["bundle"], tmp_path / "gt")
    bad = tmp_path / "damaged-copy"
    shutil.copytree(prepared["bundle"], bad)
    file = bad / "input.npz"
    body = bytearray(file.read_bytes()); body[0] ^= 1; file.write_bytes(body)
    with pytest.raises(DriverDataError, match="integrity"):
        api.validate_gt_input(bad)
    assert api.validate_gt_input(prepared["bundle"])["passed"]


@pytest.mark.parametrize("change", ["dataset", "dst_policy", "dst_assignment", "url"])
def test_repacked_source_provenance_cannot_lie_about_dataset_or_policy(tmp_path, change):
    result = api.fetch(local_request(tmp_path))
    manifest = api.inspect(result["bundle"])["metadata"]
    metadata = {key: deepcopy(value) for key, value in manifest.items()
                if key not in {"schema", "id", "created_at", "files"}}
    request = metadata["processing"][0]["request"]
    if change == "dataset":
        request["dataset"] = "hro2"
    elif change == "dst_policy":
        request["dst_policy"] = "always-earlier"
    elif change == "dst_assignment":
        request["dst_assignment"]["tie_break"] = "later"
    else:
        metadata["quality"][0]["source_records"][-1]["request_url"] = "https://example.invalid/dst"
    files = [api.BundleFile(row["path"], Path(result["bundle"]) / row["path"], row["role"], row["schema"])
             for row in manifest["files"]]
    with pytest.raises(BundleError):
        api.create_bundle(tmp_path / "repacked", files, metadata)


def test_hro_bundle_cannot_be_relabelled_as_t89(tmp_path):
    result = api.fetch(local_request(tmp_path))
    with pytest.raises(RequestError, match="not selected"):
        api.prepare_gt(result["bundle"], tmp_path / "wrong-model", model="T89")
