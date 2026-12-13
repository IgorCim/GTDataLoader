from copy import deepcopy
from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
import pytest
from gtdataloader import api
from gtdataloader.planetary_profiles import PROFILES
from gtdataloader.errors import BundleError, DriverDataError, RequestError, CacheMiss, CacheError
from gtdataloader.storage.http import HTTPResult

F = Path(__file__).resolve().parents[1] / "reference/planetary"


@pytest.fixture(scope="module", params=list(PROFILES))
def model(request, tmp_path_factory):
    p = PROFILES[request.param]
    out = tmp_path_factory.mktemp("planetary")
    return p, api.fetch(
        api.PlanetaryRequest(p["model"], output_dir=out, input_file=F / p["filename"])
    )


def clone(base, out, mutate=None, replacements=None, roles=None):
    root = Path(base["bundle"])
    m = api.inspect(root)["metadata"]
    meta = deepcopy(
        {k: v for k, v in m.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    if mutate:
        mutate(meta)
    return api.create_bundle(
        out,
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


def test_immutable_roundtrip_export_and_no_pickle(model, tmp_path, monkeypatch):
    p, base = model
    root = Path(base["bundle"])
    before = (root / "manifest.json").read_bytes()
    expected = api.select_coefficients(root)
    load = np.load

    def safe(*a, **k):
        assert k.get("allow_pickle", False) is False
        return load(*a, **k)

    with monkeypatch.context() as patch:
        patch.setattr(np, "load", safe)
        exported = api.export(root, tmp_path / "legacy", target="gt-legacy")
        assert api.validate(exported["bundle"])["passed"]
        assert api.select_coefficients(exported["bundle"]) == expected
        replay = api.replay_bundle(exported["bundle"], tmp_path / "replay")
        assert replay["passed"]
        assert api.replay_bundle(replay["bundle"], tmp_path / "replay-again")["passed"]
        assert api.replay_bundle(root, tmp_path / "replay-base")["passed"]

        def bad_replay(m):
            m["processing"][-1]["manifest_sha256"] = "forged"

        with pytest.raises(BundleError):
            clone(replay, tmp_path / "forged-replay", mutate=bad_replay)
        canonical = api.export(replay["bundle"], tmp_path / "canonical")
        assert canonical["products"][0]["gt_input_file"] is None
        again = api.export(canonical["bundle"], tmp_path / "again", target="gt-legacy")
    owned = load(exported["products"][0]["gt_input_file"], allow_pickle=True).item()
    assert np.array_equal(owned["gh"][0], expected["coefficients"])
    assert owned["g"].shape == (1, p["gt_degree"], p["gt_degree"] + 1)
    assert owned["years"][0] == p["gt_epoch_label"]
    assert (
        Path(again["products"][0]["gt_input_file"]).read_bytes()
        == Path(exported["products"][0]["gt_input_file"]).read_bytes()
    )
    assert (root / "manifest.json").read_bytes() == before
    assert api.inspect(root, rows=2)["body"] == p["body"]
    assert expected["reference_radius_km"] == p["reference_radius_km"]


@pytest.mark.parametrize(
    "field",
    [
        "model",
        "body",
        "generation",
        "radius",
        "frame",
        "normalization",
        "source_degrees",
        "references",
        "coverage",
        "origin",
        "record",
        "version",
        "prepare",
        "limitations",
    ],
)
def test_metadata_forgery_refused(model, tmp_path, field):
    p, base = model

    def bad(m):
        if field == "model":
            m["model"]["name"] = "Earth"
        elif field == "body":
            m["model"]["body"] = "Earth"
        elif field == "generation":
            m["model"]["generation"] = "latest"
        elif field == "radius":
            m["science"]["reference_radius_km"] = 6371.2
        elif field == "frame":
            m["science"]["coordinates"] = "geographic"
        elif field == "normalization":
            m["science"]["normalization"] = "4pi"
        elif field == "source_degrees":
            m["science"]["source_degrees"]["max"] += 1
        elif field == "references":
            m["references"]["publication"] = "unknown"
        elif field == "coverage":
            m["coverage"] = {
                "requested": {
                    "start": "2025-01-01T00:00:00Z",
                    "end_exclusive": "2025-01-02T00:00:00Z",
                },
                "actual": None,
            }
        elif field == "origin":
            m["origin"]["mode"] = "generated"
        elif field == "record":
            m["quality"][0]["source_records"][0]["sha256"] = "0" * 64
        elif field == "version":
            m["versions"]["parser"] = "latest"
        elif field == "prepare":
            m["processing"][0]["gt_degree"] += 1
        else:
            m["gt_profile"]["limitations"] = []

    with pytest.raises(BundleError):
        clone(base, tmp_path / "forged", mutate=bad)


@pytest.mark.parametrize("field", ["raw", "canonical", "legacy", "role", "truncation", "label"])
def test_product_forgery_refused(model, tmp_path, field):
    p, base = model
    if field in {"legacy", "truncation", "label"}:
        base = api.export(base["bundle"], tmp_path / "export", target="gt-legacy")
    if field == "raw":
        with pytest.raises(BundleError):
            clone(base, tmp_path / "bad", replacements={"raw/" + p["filename"]: b"tampered"})
    elif field == "role":
        with pytest.raises(BundleError):
            clone(base, tmp_path / "bad", roles={"canonical/planetary.npz": "gt"})
    elif field == "canonical":
        path = Path(base["bundle"]) / "canonical/planetary.npz"
        with np.load(path, allow_pickle=False) as archive:
            a = {k: archive[k] for k in archive.files}
        a["source_values"][0] += 1
        a["coefficients"][0] += 1
        stream = io.BytesIO()
        np.savez_compressed(stream, **a)
        with pytest.raises(BundleError):
            clone(
                base, tmp_path / "bad", replacements={"canonical/planetary.npz": stream.getvalue()}
            )
    elif field == "legacy":
        path = f"gt/{p['model']}-internal.npy"
        with pytest.raises(BundleError):
            clone(base, tmp_path / "bad", replacements={path: b"malicious pickle"})
    else:

        def bad(m):
            m["processing"][-1][
                "truncated_degrees" if field == "truncation" else "gt_epoch_label"
            ] = "forged"

        with pytest.raises(BundleError):
            clone(base, tmp_path / "bad", mutate=bad)


class Client:
    allow_loopback_http = False

    def __init__(self):
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        p = next(p for p in PROFILES.values() if p["url"] == url)
        return HTTPResult((F / p["filename"]).read_bytes(), url, url, None)


def test_all_network_cache_offline_and_tamper_modes(tmp_path):
    client = Client()
    cache = api.SourceCache(tmp_path / "cache", client=client)
    for p in PROFILES.values():
        r = api.PlanetaryRequest(p["model"], output_dir=tmp_path / "out")
        results = [
            api.fetch(r, cache=cache),
            api.fetch(r, cache=cache),
            api.fetch(replace(r, offline=True), cache=cache),
        ]
        assert [x["source_records"][0]["mode"] for x in results] == [
            "network",
            "validated_cache",
            "offline_replay",
        ]
        assert [x["mode"] for x in results] == (
            ["gt_archive"] * 3
            if p["origin"] == "gt_archive"
            else ["network", "validated_cache", "offline_replay"]
        )
        assert len({x["bundle"] for x in results}) == 3
        assert len({x["source_records"][0]["retrieved_at"] for x in results}) == 1
    assert len(client.calls) == 9
    (tmp_path / "cache/objects" / (PROFILES[1]["sha256"] + ".bin")).write_bytes(b"tamper")
    with pytest.raises(CacheError):
        api.fetch(
            api.PlanetaryRequest("jrm09", output_dir=tmp_path / "bad", offline=True), cache=cache
        )
    assert len(client.calls) == 9


@pytest.mark.parametrize("value", [None, True, [], {}, "JRM33", "latest", "earth", "jrm34"])
def test_bad_model_before_io(tmp_path, value):
    with pytest.raises(RequestError):
        api.fetch(api.PlanetaryRequest(value, output_dir=tmp_path / "out"))
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("value", [True, None, 0, -1, float("nan"), float("inf"), 301, 10**1000])
def test_bad_timeout_before_io(tmp_path, value):
    with pytest.raises(RequestError):
        api.fetch(api.PlanetaryRequest("q3", output_dir=tmp_path / "out", timeout=value))
    assert not (tmp_path / "out").exists()


def test_explicit_modes_and_wrong_file(tmp_path):
    r = api.PlanetaryRequest("q3", output_dir=tmp_path / "out")
    with pytest.raises(DriverDataError):
        api.convert(r, F / PROFILES[6]["filename"])
    with pytest.raises(CacheMiss):
        api.fetch(replace(r, offline=True))
    result = api.convert(r, F / PROFILES[5]["filename"])
    assert result["mode"] == "gt_archive" and result["source_records"][0]["mode"] == "local_import"
    with pytest.raises(RequestError):
        api.convert(replace(r, offline=True), F / PROFILES[5]["filename"])
    with pytest.raises(RequestError):
        api.fetch(replace(r, offline=True, input_file=F / PROFILES[5]["filename"]))


@pytest.mark.parametrize("at", [2025, "2025-01-01", float("nan"), True])
def test_no_invented_time_law(model, tmp_path, at):
    p, base = model
    with pytest.raises(RequestError):
        api.select_coefficients(base["bundle"], at)
    with pytest.raises(RequestError):
        api.export(base["bundle"], tmp_path / "bad", at=at)
    assert not (tmp_path / "bad").exists()


def run_cli(tmp, *args):
    p = subprocess.run(
        [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, args), "--json"],
        cwd=tmp,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return p, json.loads(p.stdout)


@pytest.mark.parametrize("code", PROFILES)
def test_cli_convert_export_validate(tmp_path, code):
    p = PROFILES[code]
    proc, r = run_cli(
        tmp_path,
        "convert",
        "--source",
        "planetary",
        "--model",
        p["model"],
        "--input",
        F / p["filename"],
        "--output-dir",
        tmp_path / "out",
    )
    assert proc.returncode == 0 and r["ok"] and r["result"]["body"] == p["body"]
    proc, e = run_cli(
        tmp_path,
        "export",
        "--bundle",
        r["result"]["bundle"],
        "--target",
        "gt-legacy",
        "--output-dir",
        tmp_path / "exports",
    )
    assert proc.returncode == 0 and e["ok"]
    proc, v = run_cli(tmp_path, "validate", "--bundle", e["result"]["bundle"])
    assert proc.returncode == 0 and v["result"]["passed"]


@pytest.mark.parametrize(
    "extra",
    [
        ["--date", "2025-01-01"],
        ["--component", "core"],
        ["--generation", "14"],
        ["--model-version", "8.5"],
        ["--model", "q3"],
        ["--allow-provider-interpolation"],
        ["--strict-observed-window"],
        ["--dataset", "all"],
    ],
)
def test_cli_irrelevant_options_fail_before_io(tmp_path, extra):
    proc, r = run_cli(
        tmp_path,
        "fetch",
        "--source",
        "planetary",
        "--model",
        "jrm33",
        "--output-dir",
        tmp_path / "bad",
        *extra,
    )
    assert proc.returncode == 2 and r["error"]["code"] == 2
    assert not (tmp_path / "bad").exists()


def test_catalog_nine_complete_and_no_mutable_leak():
    entries = [x for x in api.catalog()["entries"] if x.get("source") == "planetary"]
    assert {x["model"] for x in entries} == {p["model"] for p in PROFILES.values()}
    assert all(x["status"] == "ready" and x["extra"] is None for x in entries)
    entries[0]["release"]["gt_degree"] = 999
    assert (
        next(x for x in api.catalog()["entries"] if x.get("source") == "planetary")["gt_degree"]
        == 10
    )
