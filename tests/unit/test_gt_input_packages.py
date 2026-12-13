"""Public GT input producer/validation contracts, with GT absent."""

from copy import deepcopy
from datetime import datetime
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil

import numpy as np
import pytest
from gtdataloader import api
from gtdataloader.errors import DataLoaderError, DriverDataError, EnvironmentFailure, RequestError

F = Path(__file__).resolve().parents[1] / "reference/igrf"


@pytest.fixture(scope="module", params=[13, 14])
def canonical(request, tmp_path_factory):
    out = tmp_path_factory.mktemp("gt-source")
    return api.fetch(
        api.IGRFRequest(
            request.param, input_file=F / f"igrf{request.param}coeffs.txt", output_dir=out
        )
    )


@pytest.fixture(scope="module")
def igrf14(tmp_path_factory):
    return api.fetch(
        api.IGRFRequest(
            14, input_file=F / "igrf14coeffs.txt", output_dir=tmp_path_factory.mktemp("gt-14")
        )
    )


@pytest.fixture(scope="module")
def prepared(igrf14, tmp_path_factory):
    return api.prepare_gt(
        igrf14["bundle"], tmp_path_factory.mktemp("gt-prepared"), at="2026-01-01T00:00:00Z"
    )


def inventory(root):
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*")
        if p.is_file()
    }


def clone(prepared, tmp_path):
    root = tmp_path / "copy"
    shutil.copytree(prepared["bundle"], root)
    return root


def manifest(root):
    return json.loads((root / "gt-input.json").read_text())


def save(root, m):
    (root / "gt-input.json").write_text(json.dumps(m), encoding="utf-8")


@pytest.mark.parametrize("at", ["2000-01-01T00:00:00Z", "2020-03-01T00:00:00Z", 2020.25])
def test_both_igrf_generations_and_explicit_time(canonical, tmp_path, at):
    original = Path(canonical["bundle"])
    before = inventory(original)
    state = np.random.get_state()
    result = api.prepare_gt(original, tmp_path / "out", at=at, model="igrf")
    after = np.random.get_state()
    assert state[0] == after[0] and np.array_equal(state[1], after[1]) and state[2:] == after[2:]
    assert (
        inventory(original) == before and api.validate_gt_input(result["gt_input_file"])["passed"]
    )
    assert importlib.util.find_spec("gtsimulation") is None
    assert result["identity"]["model"] == "IGRF" and result["identity"]["radius_km"] == 6371.2
    assert result["time"]["kind"] == ("native-year" if isinstance(at, float) else "utc")
    assert len(list((tmp_path / "out").iterdir())) == 1


def test_igrf_known_official_sv_and_full_reference(igrf14, tmp_path):
    result = api.prepare_gt(igrf14["bundle"], tmp_path / "out", at="2026-01-01T00:00:00Z")
    with np.load(Path(result["bundle"]) / "input.npz", allow_pickle=False) as z:
        assert z["coefficients"][0] == -29337.4 and int(z["degree"]) == 13
        assert len(z["coefficients"]) == 195 and np.all(z["presence"])
    reference = api.prepare_gt(igrf14["bundle"], tmp_path / "ref", purpose="earth-reference")
    assert reference["identity"]["family"] == "earth-reference"
    assert api.validate_gt_input(reference["bundle"])["passed"]
    with np.load(Path(reference["bundle"]) / "input.npz", allow_pickle=False) as z:
        assert z["coefficients"][-1, 0] == -29350.0 and z["sv"][0] == 12.6
        assert np.array_equal(z["sv_interval"], [2025.0, 2030.0])


@pytest.mark.parametrize(
    "options",
    [
        {},
        dict(at=True),
        dict(at="2030-01-01T00:00:00.000001Z"),
        dict(at="1899-12-31T23:59:59Z"),
        dict(at=2026, model="t96"),
        dict(at=2026, purpose="unknown"),
        dict(at=2026, purpose="earth-reference"),
    ],
)
def test_invalid_requests_before_output(igrf14, tmp_path, options):
    out = tmp_path / "must-not-create"
    with pytest.raises(DataLoaderError):
        api.prepare_gt(igrf14["bundle"], out, **options)
    assert not out.exists()


def test_generation13_cannot_claim_reference(tmp_path):
    base = api.fetch(
        api.IGRFRequest(13, input_file=F / "igrf13coeffs.txt", output_dir=tmp_path / "source")
    )
    with pytest.raises(RequestError):
        api.prepare_gt(base["bundle"], tmp_path / "out", purpose="earth-reference")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("output", [None, True, 42, [], {}])
def test_output_path_type_is_request_error(igrf14, output):
    with pytest.raises(RequestError):
        api.prepare_gt(igrf14["bundle"], output, at=2026)


@pytest.mark.parametrize(
    "key,value",
    [
        ("schema", "wrong"),
        ("identity", {}),
        ("time", {}),
        ("payload", {}),
        ("source", {}),
        ("producer", {}),
        ("files", []),
    ],
)
def test_manifest_structure_and_profiles_rejected(prepared, tmp_path, key, value):
    root = clone(prepared, tmp_path)
    m = manifest(root)
    m[key] = value
    save(root, m)
    with pytest.raises(DataLoaderError):
        api.validate_gt_input(root)


@pytest.mark.parametrize(
    "field,value",
    [
        ("model", "CHAOS"),
        ("version", 13),
        ("component", "static"),
        ("body", "Jupiter"),
        ("radius_km", 6381.2),
        ("normalization", "unnormalized"),
        ("frame", "GSE"),
    ],
)
def test_identity_cannot_relabel_source(prepared, tmp_path, field, value):
    root = clone(prepared, tmp_path)
    m = manifest(root)
    m["identity"][field] = value
    save(root, m)
    with pytest.raises(DriverDataError):
        api.validate_gt_input(root)


@pytest.mark.parametrize(
    "value",
    [
        dict(kind="static", at_utc=None, epoch=None),
        dict(kind="utc", at_utc="2026-01-02T00:00:00Z", epoch=None),
        dict(kind="native-year", at_utc=None, epoch=2027.0),
    ],
)
def test_snapshot_epoch_cannot_be_relabelled(prepared, tmp_path, value):
    root = clone(prepared, tmp_path)
    m = manifest(root)
    m["time"] = value
    save(root, m)
    with pytest.raises(DriverDataError):
        api.validate_gt_input(root)


@pytest.mark.parametrize(
    "path",
    [
        "../escape",
        "C:/escape",
        "/absolute",
        "source\\manifest.json",
        "source/../manifest.json",
        "./input.npz",
        "",
    ],
)
def test_unsafe_inventory_paths_rejected(prepared, tmp_path, path):
    root = clone(prepared, tmp_path)
    m = manifest(root)
    m["files"][0]["path"] = path
    save(root, m)
    with pytest.raises(DriverDataError):
        api.validate_gt_input(root)


@pytest.mark.parametrize("size", [True, -1, 64 * 1024**2 + 1, "1"])
def test_unbounded_or_noninteger_file_size_rejected(prepared, tmp_path, size):
    root = clone(prepared, tmp_path)
    m = manifest(root)
    m["files"][0]["size"] = size
    save(root, m)
    with pytest.raises(DriverDataError):
        api.validate_gt_input(root)


@pytest.mark.parametrize("member", ["input.npz", "source/manifest.json", "source/validation.json"])
def test_file_tamper_without_manifest_update(prepared, tmp_path, member):
    root = clone(prepared, tmp_path)
    p = root / member
    p.write_bytes(p.read_bytes() + b"changed")
    with pytest.raises(DriverDataError):
        api.validate_gt_input(root)


@pytest.mark.parametrize("field", ["coefficients", "presence", "degree"])
def test_payload_tamper_with_updated_sha_still_refused(prepared, tmp_path, field):
    root = clone(prepared, tmp_path)
    p = root / "input.npz"
    with np.load(p, allow_pickle=False) as z:
        a = {k: z[k] for k in z.files}
    if field == "coefficients":
        a[field][0] += 1
    elif field == "presence":
        a[field][0] = False
    else:
        a[field] = np.array(14, dtype="<u2")
    out = io.BytesIO()
    np.savez(out, **a)
    p.write_bytes(out.getvalue())
    m = manifest(root)
    row = next(x for x in m["files"] if x["path"] == "input.npz")
    row["size"] = p.stat().st_size
    row["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    save(root, m)
    with pytest.raises(DriverDataError):
        api.validate_gt_input(root)


def test_object_npz_is_never_unpickled(prepared, tmp_path):
    root = clone(prepared, tmp_path)
    p = root / "input.npz"
    out = io.BytesIO()
    np.savez(out, data=np.array([{"unsafe": "object"}], dtype=object))
    p.write_bytes(out.getvalue())
    m = manifest(root)
    row = next(x for x in m["files"] if x["path"] == "input.npz")
    row["size"] = p.stat().st_size
    row["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    save(root, m)
    with pytest.raises(DriverDataError):
        api.validate_gt_input(root)


def test_extra_file_and_duplicate_json_keys_refused(prepared, tmp_path):
    root = clone(prepared, tmp_path)
    extra = root / "unlisted"
    extra.write_text("data")
    with pytest.raises(DriverDataError):
        api.validate_gt_input(root)
    extra.unlink()
    p = root / "gt-input.json"
    body = p.read_text()
    p.write_text(body[:-1] + ',"schema":"gt-external-input-v1"}')
    with pytest.raises(DriverDataError):
        api.validate_gt_input(root)


def test_rename_failure_preserves_existing_complete_result(igrf14, tmp_path, monkeypatch):
    out = tmp_path / "out"
    first = api.prepare_gt(igrf14["bundle"], out, at=2026.0)
    before = inventory(Path(first["bundle"]))
    rename = Path.rename

    def fail(self, *args, **kwargs):
        if self.name.startswith(".gt-input-"):
            raise PermissionError("synthetic rename failure")
        return rename(self, *args, **kwargs)

    monkeypatch.setattr(Path, "rename", fail)
    with pytest.raises(EnvironmentFailure) as error:
        api.prepare_gt(igrf14["bundle"], out, at=2026.0)
    assert isinstance(error.value.__cause__, PermissionError)
    assert inventory(Path(first["bundle"])) == before
    assert [x.name for x in out.iterdir()] == [Path(first["bundle"]).name]


@pytest.mark.parametrize(
    "model,gt_component,body,degree",
    [
        ("jrm09", "core", "Jupiter", 10),
        ("jrm33", "core", "Jupiter", 18),
        ("cassini11", "core", "Saturn", 11),
        ("cassini11plus", "core", "Saturn", 14),
        ("q3", "core", "Uranus", 2),
        ("o8", "core", "Neptune", 3),
        ("mbf_a_n", "core", "Mercury", 3),
        ("langlais2019", "static", "Mars", 134),
        ("magmodel4", "core", "Ganymede", 2),
    ],
)
def test_planetary_public_gt_component_contract(model, gt_component, body, degree, tmp_path):
    from gtdataloader.planetary_profiles import profile_for

    p = profile_for(model)
    source = api.fetch(
        api.PlanetaryRequest(
            model, input_file=F.parent / "planetary" / p["filename"], output_dir=tmp_path / "source"
        )
    )
    result = api.prepare_gt(source["bundle"], tmp_path / "out")
    assert result["identity"]["component"] == gt_component and result["identity"]["body"] == body
    assert result["time"] == dict(kind="static", at_utc=None, epoch=None)
    assert api.validate_gt_input(result["gt_input_file"])["passed"]
    with np.load(Path(result["bundle"]) / "input.npz", allow_pickle=False) as z:
        assert int(z["degree"]) == degree
