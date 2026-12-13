"""External GT driver series: strict provenance, time intervals and complete inputs."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import io, json, hashlib, runpy
import numpy as np
import pytest
from gtdataloader import api
from gtdataloader.requests import FetchRequest
from gtdataloader.errors import RequestError, DriverDataError
from gtdataloader.integrations.gt_driver_contract import (
    load_drivers,
    driver_index,
    atmospheric_values,
)

F = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/stage3_fixtures.py"))


def make(tmp_path, model="T96", strict=True):
    data = F["write"](tmp_path / "fixtures")
    if model in {"T89", "T96"}:
        source, start, end = "omni", "2023-10-15", "2023-10-15T02:00"
    elif model == "T15B":
        source, start, end = "ta15", "2023-01-01T00:30", "2023-01-01T00:40"
    else:
        source, start, end = "celestrak", "2024-09-10", "2024-09-10T02:00"
        if strict:
            data = data / "strict"
    request = FetchRequest(
        source=source,
        start=start,
        end=end,
        models=(model.lower(),),
        output_dir=tmp_path / "bundles",
        input_dir=data,
        strict_observed_window=(model == "NRLMSIS" and strict),
    )
    if model == "NRLMSIS":
        # Unit contract fixture only. Real pymsis file/tuple calculations run in
        # the separate GT acceptance process; NumPy-only installations run these tests too.
        from gtdataloader.services import driver_fetch
        from gtdataloader.schemas import MSIS_DTYPE

        rows = np.empty(2, dtype=MSIS_DTYPE)
        rows["date"] = np.array(["2024-09-10T00:00", "2024-09-10T01:00"], dtype="M8[s]")
        rows["f107"] = 100 if strict else 102
        rows["f107a"] = 100 if strict else 110
        rows["ap"] = np.ones(7) if strict else [4, 25, 24, 23, 22, 17.5, 9.5]
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(driver_fetch, "ensure_environment", lambda *args: None)
            patch.setattr(
                driver_fetch, "run_atmosphere", lambda *args: (rows, "synthetic-contract-worker")
            )
            result = api.fetch(request)
    else:
        result = api.fetch(request)
    return result, datetime.fromisoformat(start), datetime.fromisoformat(end)


@pytest.mark.parametrize("model", ["T89", "T96", "T15B", "NRLMSIS"])
def test_full_driver_correspondence_and_containing_boundaries(tmp_path, model):
    bundle, start, end = make(tmp_path, model)
    out = api.prepare_gt(bundle["bundle"], tmp_path / "output", model=model)
    assert api.validate_gt_input(out["bundle"])["passed"]
    p = load_drivers(out["gt_input_file"], model)
    step = p.manifest["time"]["step_seconds"]
    for offset, expected in [(0, 0), (1e-6, 0), (step - 1e-6, 0), (step, 1), (2 * step - 1e-6, 1)]:
        assert driver_index(p, start + timedelta(seconds=offset)) == expected
    assert (
        driver_index(p, start.replace(tzinfo=timezone.utc).astimezone(timezone(timedelta(hours=7))))
        == 0
    )
    for date in [start - timedelta(microseconds=1), end, end + timedelta(hours=1)]:
        with pytest.raises(ValueError):
            driver_index(p, date)
    assert all(not a.flags.writeable for a in p.arrays.values())
    before = p.arrays["date"].copy()
    (Path(out["bundle"]) / "input.npz").write_bytes(b"corrupt subsequent filesystem write")
    assert driver_index(p, start) == 0
    np.testing.assert_array_equal(p.arrays["date"], before)
    with pytest.raises(DriverDataError):
        api.validate_gt_input(out["bundle"])


@pytest.mark.parametrize(
    "options",
    [
        {"at": "2023-10-15"},
        {"purpose": "earth-reference"},
        {"model": "IGRF"},
        {"model": "T89"},
        {"model": True},
    ],
)
def test_wrong_request_is_not_exported(tmp_path, options):
    bundle, _, _ = make(tmp_path)
    with pytest.raises(RequestError):
        api.prepare_gt(bundle["bundle"], tmp_path / "must-not-exist", **options)
    assert not (tmp_path / "must-not-exist").exists()


def test_model_choice_is_mandatory_for_two_omni_products(tmp_path):
    data = F["write"](tmp_path / "fixtures")
    result = api.fetch(
        FetchRequest(
            source="omni", date="2023-10-15", input_dir=data, output_dir=tmp_path / "bundle"
        )
    )
    with pytest.raises(RequestError, match="Choose one"):
        api.prepare_gt(result["bundle"], tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_unverified_center81_cannot_become_gt_ready(tmp_path):
    bundle, _, _ = make(tmp_path, "NRLMSIS", strict=False)
    with pytest.raises(DriverDataError, match="81-day"):
        api.prepare_gt(bundle["bundle"], tmp_path / "output")
    assert not list((tmp_path / "output").iterdir())


@pytest.mark.parametrize("mode", [-1, 1])
def test_explicit_atmosphere_complete_tuple(mode):
    ap = np.arange(7, dtype=float)
    f, fa, values = atmospheric_values(100, 110, ap, mode)
    assert f.shape == (1,) and fa.shape == (1,) and values.shape == (1, 7)
    ap[:] = 99
    np.testing.assert_array_equal(values[0], np.arange(7))


@pytest.mark.parametrize(
    "changes",
    [
        {"geomagnetic_activity": None},
        {"geomagnetic_activity": True},
        {"geomagnetic_activity": 0},
        {"geomagnetic_activity": 2},
        {"ap": [1]},
        {"ap": [1] * 8},
        {"f107": None},
        {"f107": 0},
        {"f107a": -1},
        {"f107": np.inf},
        {"ap": [np.nan] * 7},
        {"ap": [-1] * 7},
        {"ap": [401] * 7},
        {"f107": [100, 101]},
    ],
)
def test_bad_manual_atmosphere(changes):
    kw = dict(f107=100, f107a=110, ap=[1] * 7, geomagnetic_activity=-1)
    kw.update(changes)
    with pytest.raises(ValueError):
        atmospheric_values(**kw)


@pytest.mark.parametrize(
    "key,value",
    [
        ("model", "T89"),
        ("frame", "GSW"),
        ("body", "Mars"),
        ("normalization", "Schmidt semi-normalised"),
        ("version", 14),
    ],
)
def test_relabelled_driver_identity_refused(tmp_path, key, value):
    bundle, _, _ = make(tmp_path)
    prepared = api.prepare_gt(bundle["bundle"], tmp_path / "output")
    manifest = Path(prepared["gt_input_file"])
    body = json.loads(manifest.read_text())
    body["identity"][key] = value
    manifest.write_text(json.dumps(body))
    with pytest.raises(DriverDataError):
        api.validate_gt_input(manifest)


def test_driver_payload_tamper_even_with_updated_outer_hash(tmp_path):
    bundle, _, _ = make(tmp_path)
    prepared = api.prepare_gt(bundle["bundle"], tmp_path / "output")
    manifest = Path(prepared["gt_input_file"])
    data = json.loads(manifest.read_text())
    with np.load(manifest.parent / "input.npz", allow_pickle=False) as z:
        arrays = {k: z[k] for k in z.files}
    arrays["t96"][0, 0] += 1
    stream = io.BytesIO()
    np.savez(stream, **arrays)
    payload = stream.getvalue()
    (manifest.parent / "input.npz").write_bytes(payload)
    descriptor = next(x for x in data["files"] if x["path"] == "input.npz")
    descriptor.update(size=len(payload), sha256=hashlib.sha256(payload).hexdigest())
    manifest.write_text(json.dumps(data))
    with pytest.raises(DriverDataError, match="canonical"):
        api.validate_gt_input(manifest)
