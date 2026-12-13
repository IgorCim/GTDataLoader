from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import io, json, subprocess, sys
import numpy as np
import pytest
from gtdataloader import api
from gtdataloader.earth_profiles import PROFILES, EARTH_SCHEMA, EARTH_SNAPSHOT
from gtdataloader.errors import BundleError, DriverDataError, RequestError, CacheMiss, CacheError
from gtdataloader.storage.http import HTTPResult

F = Path(__file__).resolve().parents[1] / "reference/earth"


@pytest.fixture(scope="module", params=list(PROFILES))
def model(request, tmp_path_factory):
    p = PROFILES[request.param]
    out = tmp_path_factory.mktemp("earth")
    result = api.fetch(
        api.EarthModelRequest(
            p["source"], p["component"], output_dir=out, input_file=F / p["filename"]
        )
    )
    return p, result


def clone(base, tmp, mutate=None, replacements=None, roles=None):
    root = Path(base["bundle"])
    m = api.inspect(root)["metadata"]
    meta = deepcopy(
        {k: v for k, v in m.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    if mutate:
        mutate(meta)
    return api.create_bundle(
        tmp,
        [
            api.BundleFile(
                x["path"],
                (replacements or {}).get(x["path"], (root / x["path"]).read_bytes()),
                (roles or {}).get(x["path"], x["role"]),
                x["schema"],
            )
            for x in m["files"]
        ],
        meta,
    )


def test_roundtrip_snapshot_legacy_and_immutable(model, tmp_path, monkeypatch):
    p, base = model
    before = (Path(base["bundle"]) / "manifest.json").read_bytes()
    at = float(np.mean(p["closed"])) if p["closed"] else 2015.0
    expected = api.select_coefficients(base["bundle"], at)
    load = np.load

    def safe(*args, **kwargs):
        assert kwargs.get("allow_pickle", False) is False
        return load(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(np, "load", safe)
        snap = api.export(base["bundle"], tmp_path / "snap", at=at)
        legacy = api.export(base["bundle"], tmp_path / "gt", at=at, target="gt-legacy")
        assert api.validate(legacy["bundle"])["passed"]
        assert api.select_coefficients(snap["bundle"], at) == expected
        assert api.replay_bundle(legacy["bundle"], tmp_path / "replay")["passed"]
    owned = load(legacy["products"][0]["gt_input_file"], allow_pickle=True).item()
    offset = p["selected"][0] ** 2 - 1
    assert np.all(owned["gh"][0, :offset] == 0)
    assert np.array_equal(owned["gh"][0, offset:], expected["coefficients"])
    assert owned["g"].shape == (1, p["selected"][1], p["selected"][1] + 1)
    assert (Path(base["bundle"]) / "manifest.json").read_bytes() == before
    assert api.inspect(base["bundle"], rows=2)["profile"] == p["id"]
    if p["closed"]:
        with pytest.raises(DriverDataError):
            api.select_coefficients(snap["bundle"], at + 0.001)
        with pytest.raises(RequestError):
            api.export(base["bundle"], tmp_path / "no-at", target="gt-legacy")
    else:
        assert api.export(base["bundle"], tmp_path / "static", target="gt-legacy")["passed"]
        assert (
            api.select_coefficients(snap["bundle"], 2100.0)["coefficients"]
            == expected["coefficients"]
        )


@pytest.mark.parametrize(
    "field",
    [
        "model",
        "science",
        "record",
        "origin",
        "reference",
        "prepare",
        "fit",
        "limitations",
        "coverage",
        "version",
    ],
)
def test_metadata_forgery_rejected(model, tmp_path, field):
    p, base = model

    def bad(m):
        if field == "model":
            m["model"]["generation"] = "latest"
        elif field == "science":
            m["science"]["normalization"] = "fully normalised"
        elif field == "record":
            m["quality"][0]["source_records"][0]["sha256"] = "0" * 64
        elif field == "origin":
            m["origin"]["release"] = "wrong"
        elif field == "reference":
            m["references"]["license"] = "invented"
        elif field == "prepare":
            m["processing"][0]["source_time_scale"] = "calendar"
        elif field == "fit":
            m["processing"][0]["max_snapshot_fit_error_nt"] += 0.1
        elif field == "limitations":
            m["gt_profile"]["limitations"] = []
        elif field == "coverage":
            m["processing"][0]["validity_source_year_closed"] = [1800, 2200]
        else:
            m["versions"]["converter"] = "unknown"

    with pytest.raises(BundleError):
        clone(base, tmp_path / "out", bad)
    assert not list((tmp_path / "out").glob("bundle-*"))
    assert not list((tmp_path / "out").glob(".pending-*"))


def test_raw_and_canonical_crosslink_rejected(model, tmp_path):
    p, base = model
    root = Path(base["bundle"])
    raw = (root / "raw" / p["filename"]).read_bytes()
    with pytest.raises(BundleError):
        clone(base, tmp_path / "raw", replacements={"raw/" + p["filename"]: raw + b"\n"})
    with np.load(root / "canonical/earth.npz", allow_pickle=False) as archive:
        a = {k: archive[k] for k in archive.files}
    a["source_values"][0, 0] += 1
    stream = io.BytesIO()
    np.savez_compressed(stream, **a)
    with pytest.raises(BundleError):
        clone(base, tmp_path / "canonical", replacements={"canonical/earth.npz": stream.getvalue()})


class Client:
    allow_loopback_http = False

    def __init__(self):
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        p = next(p for p in PROFILES.values() if p["url"] == url)
        return HTTPResult((F / p["filename"]).read_bytes(), url, url, None)


def test_all_pinned_cache_offline_and_tamper(tmp_path):
    client = Client()
    cache = api.SourceCache(tmp_path / "cache", client=client)
    for p in PROFILES.values():
        req = api.EarthModelRequest(p["source"], p["component"], output_dir=tmp_path / "out")
        results = [
            api.fetch(req, cache=cache),
            api.fetch(req, cache=cache),
            api.fetch(replace(req, offline=True), cache=cache),
        ]
        assert [r["mode"] for r in results] == ["network", "validated_cache", "offline_replay"]
        assert len({r["source_records"][0]["retrieved_at"] for r in results}) == 1
        assert len({r["bundle"] for r in results}) == 3
    assert len(client.calls) == 6
    entry = tmp_path / "cache/objects" / (PROFILES[1]["sha256"] + ".bin")
    entry.write_bytes(b"tampered")
    with pytest.raises(CacheError):
        api.fetch(
            api.EarthModelRequest("cm6", "core", output_dir=tmp_path / "out", offline=True),
            cache=cache,
        )
    assert len(client.calls) == 6


@pytest.mark.parametrize(
    "source,component",
    [
        (None, "core"),
        (True, "core"),
        ([], "static"),
        ("cm6", None),
        ("cm6", "ionosphere"),
        ("cov-obs", "ensemble"),
        ("lcs", "core"),
        ("sifm", {}),
        ("latest", "core"),
    ],
)
def test_invalid_identity_before_io(tmp_path, source, component):
    with pytest.raises(RequestError):
        api.fetch(api.EarthModelRequest(source, component, output_dir=tmp_path / "out"))
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("timeout", [True, None, 0, -1, float("nan"), float("inf"), 301, 10**1000])
def test_invalid_timeout_before_io(tmp_path, timeout):
    with pytest.raises(RequestError):
        api.fetch(
            api.EarthModelRequest("cm6", "core", output_dir=tmp_path / "out", timeout=timeout)
        )
    assert not (tmp_path / "out").exists()


def test_wrong_source_offline_miss_and_convert(tmp_path):
    req = api.EarthModelRequest("cm6", "core", output_dir=tmp_path / "out")
    with pytest.raises(DriverDataError):
        api.fetch(replace(req, input_file=F / "MLI_CM6.shc"))
    with pytest.raises(CacheMiss):
        api.fetch(replace(req, offline=True))
    result = api.convert(req, F / "MCO_CM6.shc")
    assert result["source"] == "cm6"
    with pytest.raises(RequestError):
        api.convert(replace(req, offline=True), F / "MCO_CM6.shc")


def test_catalog_pinned_six_products():
    c = api.catalog()
    entries = {x.get("source"): x for x in c["entries"]}
    for source in ["cm6", "cov-obs", "lcs", "sifm"]:
        assert entries[source]["status"] == "ready" and entries[source]["extra"] is None
    assert sum(len(entries[x]["releases"]) for x in ["cm6", "cov-obs", "lcs", "sifm"]) == 6


def test_canonical_role_is_mandatory(model, tmp_path):
    p, base = model
    with pytest.raises(BundleError):
        clone(base, tmp_path / "out", roles={"canonical/earth.npz": "gt"})


@pytest.mark.parametrize("field", ["coefficients", "time", "profile", "presence", "legacy"])
def test_forged_snapshot_rejected(model, tmp_path, field):
    p, base = model
    at = float(np.mean(p["closed"])) if p["closed"] else 2015.0
    exported = api.export(base["bundle"], tmp_path / "base", target="gt-legacy", at=at)
    root = Path(exported["bundle"])
    if field == "legacy":
        path = f"gt/earth-{p['id']}-snapshot.npy"
        new = (root / path).read_bytes() + b"tamper"
    else:
        path = "canonical/snapshot.npz"
        with np.load(root / path, allow_pickle=False) as archive:
            a = {k: archive[k] for k in archive.files}
        if field == "coefficients":
            a["coefficients"][0] += 1
        elif field == "time":
            a["epoch_year"][...] = float(a["epoch_year"]) + 0.0001
        elif field == "profile":
            a["profile"][...] = 99
        else:
            a["presence"][0] = False
        stream = io.BytesIO()
        np.savez_compressed(stream, **a)
        new = stream.getvalue()
    with pytest.raises(BundleError):
        clone(exported, tmp_path / "forged", replacements={path: new})


def run_cli(tmp, *args):
    proc = subprocess.run(
        [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, args), "--json"],
        cwd=tmp,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return proc, json.loads(proc.stdout)


@pytest.mark.parametrize("code", PROFILES)
def test_cli_convert_snapshot_validate(tmp_path, code):
    p = PROFILES[code]
    proc, value = run_cli(
        tmp_path,
        "convert",
        "--source",
        p["source"],
        "--component",
        p["component"],
        "--input",
        F / p["filename"],
        "--output-dir",
        tmp_path / "out",
    )
    assert proc.returncode == 0 and value["ok"] and value["result"]["profile"] == code
    base = value["result"]
    at = float(np.mean(p["closed"])) if p["closed"] else 2015.0
    proc, value = run_cli(
        tmp_path,
        "export",
        "--bundle",
        base["bundle"],
        "--at",
        at,
        "--target",
        "gt-legacy",
        "--output-dir",
        tmp_path / "exports",
    )
    assert proc.returncode == 0 and value["ok"]
    proc, value = run_cli(tmp_path, "validate", "--bundle", value["result"]["bundle"])
    assert proc.returncode == 0 and value["result"]["passed"]


@pytest.mark.parametrize(
    "extra",
    [
        ["--date", "2015-01-01"],
        ["--generation", "14"],
        ["--model-version", "8.5"],
        ["--model", "t89"],
        ["--allow-provider-interpolation"],
        ["--strict-observed-window"],
        ["--dataset", "all"],
    ],
)
def test_cli_irrelevant_options_rejected_before_io(tmp_path, extra):
    proc, value = run_cli(
        tmp_path,
        "fetch",
        "--source",
        "cm6",
        "--component",
        "core",
        "--output-dir",
        tmp_path / "out",
        *extra,
    )
    assert proc.returncode == 2 and value["error"]["code"] == 2
    assert not (tmp_path / "out").exists()


def test_catalog_does_not_expose_mutable_profiles():
    before = api.catalog()
    entry = next(x for x in before["entries"] if x.get("source") == "cm6")
    entry["releases"][0]["selected"][0] = 99
    after = next(x for x in api.catalog()["entries"] if x.get("source") == "cm6")
    assert after["releases"][0]["selected"] == [1, 18]
