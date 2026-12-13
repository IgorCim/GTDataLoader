"""Bundle/cache/CLI, safe legacy encoding and unchanged originals for IGRF."""

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest
from gtdataloader import api
from gtdataloader.bundle_types import BundleFile
from gtdataloader.errors import (
    BundleError,
    CacheError,
    CacheMiss,
    DriverDataError,
    RequestError,
    SourceUnavailable,
)
from gtdataloader.storage.http import HTTPResult

FIXTURES = Path(__file__).resolve().parents[1] / "reference/igrf"


def local(tmp_path, generation=14):
    return api.fetch(
        api.IGRFRequest(
            generation,
            output_dir=tmp_path / "out",
            input_file=FIXTURES / f"igrf{generation}coeffs.txt",
        )
    )


def clone(result, output, *, mutate_metadata=None, replace_files=None):
    root = Path(result["bundle"])
    manifest = api.inspect(root)["metadata"]
    metadata = deepcopy(
        {k: v for k, v in manifest.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    if mutate_metadata:
        mutate_metadata(metadata)
    replacement = replace_files or {}
    files = [
        BundleFile(
            x["path"],
            replacement.get(x["path"], (root / x["path"]).read_bytes()),
            x["role"],
            x["schema"],
        )
        for x in manifest["files"]
    ]
    return api.create_bundle(output, files, metadata)


class Client:
    allow_loopback_http = False

    def __init__(self):
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        generation = 13 if "igrf13" in url else 14
        return HTTPResult((FIXTURES / f"igrf{generation}coeffs.txt").read_bytes(), url, url, None)


@pytest.mark.parametrize("generation", [13, 14])
def test_local_roundtrip_snapshot_and_full_legacy(generation, tmp_path, monkeypatch):
    result = local(tmp_path, generation)
    root = Path(result["bundle"])
    before = {
        p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()
    }
    assert result["mode"] == "local_import" and result["products"][0]["gt_input_file"] is None
    assert api.validate(root)["passed"]
    assert api.inspect(root, rows=3)["head"][0]["kind"] == "g"
    year = 2022.123456789 if generation == 13 else 2026.123456789
    snapshot = api.export(root, tmp_path / "export", at=year)
    assert snapshot["products"][0]["gt_input_file"] is None
    value = api.select_coefficients(snapshot["bundle"], year)
    expected = api.select_coefficients(root, year)
    assert value == expected
    with pytest.raises(DriverDataError, match="Snapshot"):
        api.select_coefficients(snapshot["bundle"], year + 0.01)
    # First validate with a guard forbidding all object/pickle readers.
    real_load = np.load

    def numeric_only(*args, **kwargs):
        assert kwargs.get("allow_pickle", False) is False, "Loader attempted to unpickle"
        return real_load(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(np, "load", numeric_only)
        single = api.export(root, tmp_path / "legacy-single", target="gt-legacy", at=year)
        full = api.export(root, tmp_path / "legacy-full", target="gt-legacy")
        assert api.validate(single["bundle"])["passed"] and api.validate(full["bundle"])["passed"]
        assert api.replay_bundle(full["bundle"], tmp_path / "replay")["passed"]
    # Only our owned generated files are explicitly read as a legacy consumer.
    legacy = real_load(single["products"][0]["gt_input_file"], allow_pickle=True).item()
    assert legacy["years"].shape == (1,) and legacy["g"].shape == (1, 13, 14)
    np.testing.assert_array_equal(legacy["gh"][0], expected["coefficients"])
    full_data = real_load(full["products"][0]["gt_input_file"], allow_pickle=True).item()
    assert "slope" not in full_data
    assert full_data["years"][-1] == (2025 if generation == 13 else 2030)
    np.testing.assert_allclose(
        full_data["gh"][-1],
        api.select_coefficients(root, float(full_data["years"][-1]))["coefficients"],
        rtol=0,
        atol=0,
    )
    for j, (n, m, k) in enumerate(zip(value["n"], value["m"], value["kind"])):
        assert legacy["h" if k else "g"][0, n - 1, m] == legacy["gh"][0, j]
    assert {
        p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()
    } == before


def test_cache_exact_generations_offline_time_and_source_isolation(tmp_path):
    client = Client()
    cache = api.SourceCache(tmp_path / "cache", client=client)
    results = []
    for generation in [13, 14]:
        request = api.IGRFRequest(generation, output_dir=tmp_path / "out")
        first = api.fetch(request, cache=cache)
        again = api.fetch(request, cache=cache)
        from dataclasses import replace

        offline = api.fetch(replace(request, offline=True), cache=cache)
        assert [x["mode"] for x in [first, again, offline]] == [
            "network",
            "validated_cache",
            "offline_replay",
        ]
        assert (
            first["source_records"][0]["retrieved_at"]
            == again["source_records"][0]["retrieved_at"]
            == offline["source_records"][0]["retrieved_at"]
        )
        results.append(first)
    assert (
        len(client.calls) == 2 and "igrf13" in client.calls[0][0] and "igrf14" in client.calls[1][0]
    )
    assert all(call[1]["max_bytes"] == 128 * 1024 for call in client.calls)
    assert results[0]["source_records"][0]["sha256"] != results[1]["source_records"][0]["sha256"]


def test_wrong_generation_cache_and_local_are_refused(tmp_path):
    with pytest.raises(DriverDataError):
        api.fetch(
            api.IGRFRequest(
                13, output_dir=tmp_path / "wrong", input_file=FIXTURES / "igrf14coeffs.txt"
            )
        )
    assert not (tmp_path / "wrong").exists()

    class Wrong(Client):
        def get(self, url, **kwargs):
            return HTTPResult((FIXTURES / "igrf13coeffs.txt").read_bytes(), url, url, None)

    with pytest.raises(CacheError):
        api.fetch(
            api.IGRFRequest(14, output_dir=tmp_path / "network"),
            cache=api.SourceCache(tmp_path / "cache", client=Wrong()),
        )
    assert not list((tmp_path / "network").glob("bundle-*"))


@pytest.mark.parametrize("generation", [None, True, False, 12, 15, 14.0, "latest", "14.0", [], {}])
def test_request_generation_is_explicit(generation, tmp_path):
    with pytest.raises(RequestError):
        api.fetch(api.IGRFRequest(generation, output_dir=tmp_path / "out"))
    assert not (tmp_path / "out").exists()


def test_missing_source_and_cache_explicit(tmp_path):
    with pytest.raises(SourceUnavailable):
        api.fetch(api.IGRFRequest(14, output_dir=tmp_path / "out", input_file=tmp_path / "absent"))
    with pytest.raises(CacheMiss):
        api.fetch(
            api.IGRFRequest(
                14, output_dir=tmp_path / "out", cache_dir=tmp_path / "absent-cache", offline=True
            )
        )
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(
    "kind",
    [
        "science",
        "generation",
        "radius",
        "units",
        "normalization",
        "origin",
        "source_hash",
        "source_size",
        "source_mode",
        "validity",
        "export_degrees",
    ],
)
def test_manifest_contradictions_refused_without_publishing(tmp_path, kind):
    result = local(tmp_path)

    def change(m):
        if kind == "science":
            m["science"]["coordinates"] = "GSM"
        elif kind == "generation":
            m["model"]["generation"] = "13"
        elif kind == "radius":
            m["science"]["reference_radius_km"] = 6371.0
        elif kind == "units":
            m["science"]["units"]["secular_variation"] = "nT"
        elif kind == "normalization":
            m["science"]["normalization"] = "fully normalized"
        elif kind == "origin":
            m["origin"]["release"] = "IGRF-13"
        elif kind == "source_hash":
            m["quality"][0]["source_records"][0]["sha256"] = "0" * 64
        elif kind == "source_size":
            m["quality"][0]["source_records"][0]["size"] += 1
        elif kind == "source_mode":
            m["quality"][0]["source_records"][0]["mode"] = "generated"
        elif kind == "validity":
            m["processing"][0]["validity_decimal_year_closed"][1] = 2035.0
        elif kind == "export_degrees":
            m["science"]["exported_degrees"] = {"min": 1, "max": 13}

    with pytest.raises(BundleError):
        clone(result, tmp_path / "invalid", mutate_metadata=change)
    assert not list((tmp_path / "invalid").glob("bundle-*"))
    assert api.validate(result["bundle"])["passed"]


def test_raw_canonical_crosslink_even_with_recalculated_hashes(tmp_path):
    result = local(tmp_path)
    root = Path(result["bundle"])
    from gtdataloader.validation.gauss import load_arrays
    from gtdataloader.converters.igrf import npz_bytes

    a = load_arrays((root / "canonical/igrf.npz").read_bytes())
    a["coefficients"][0, 0] += 1
    with pytest.raises(BundleError, match="raw/canonical"):
        clone(result, tmp_path / "invalid", replace_files={"canonical/igrf.npz": npz_bytes(a)})


def test_legacy_unsafe_payload_never_executes(tmp_path):
    result = local(tmp_path)
    exported = api.export(result["bundle"], tmp_path / "export", target="gt-legacy", at=2026.0)
    marker = tmp_path / "UNSAFE_PICKLE_EXECUTED"
    # A real executable pickle sentinel. Never unpickle this; byte comparison must reject it.
    import pickle

    class Hostile:
        def __reduce__(self):
            return (Path.write_text, (marker, "unsafe"))

    stream = io.BytesIO()
    np.save(stream, np.array(Hostile(), dtype=object), allow_pickle=True)
    name = "gt/igrf14-snapshot.npy"
    with pytest.raises(BundleError, match="pickle was not executed"):
        clone(exported, tmp_path / "invalid", replace_files={name: stream.getvalue()})
    assert not marker.exists()
    # The generic numeric schema must refuse object arrays too.
    metadata = api.bundle_metadata(
        mode="generated", retrieved_at=datetime.now(timezone.utc).isoformat()
    )
    with pytest.raises(BundleError):
        api.create_bundle(
            tmp_path / "numeric",
            [BundleFile("canonical/evil.npy", stream.getvalue(), "canonical", "numeric-npy-v1")],
            metadata,
        )
    assert not marker.exists()


def cli(tmp_path, *args):
    process = subprocess.run(
        [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, args), "--json"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return process, json.loads(process.stdout)


@pytest.mark.parametrize("generation", [13, 14])
def test_real_cli_convert_export_inspect_validate(generation, tmp_path):
    process, data = cli(
        tmp_path,
        "convert",
        "--source",
        "igrf",
        "--generation",
        generation,
        "--input",
        FIXTURES / f"igrf{generation}coeffs.txt",
        "--output-dir",
        tmp_path / "converted",
    )
    assert process.returncode == 0 and data["ok"]
    bundle = data["result"]["bundle"]
    year = 2025.0 if generation == 13 else 2026.0
    process, data = cli(
        tmp_path, "export", "--bundle", bundle, "--at", year, "--output-dir", tmp_path / "snapshot"
    )
    assert process.returncode == 0 and data["result"]["products"][0]["gt_input_file"] is None
    snapshot = data["result"]["bundle"]
    process, data = cli(tmp_path, "inspect", "--bundle", snapshot, "--rows", 1)
    assert process.returncode == 0 and data["result"]["snapshot"]["decimal_year"] == year
    assert data["result"]["snapshot"]["head"][0] == pytest.approx(
        -29376.3 if generation == 13 else -29337.4, abs=1e-10
    )
    process, data = cli(tmp_path, "validate", "--bundle", snapshot)
    assert process.returncode == 0 and data["result"]["passed"]
    process, data = cli(
        tmp_path,
        "export",
        "--bundle",
        bundle,
        "--target",
        "gt-legacy",
        "--output-dir",
        tmp_path / "full",
    )
    assert process.returncode == 0 and data["result"]["products"][0]["gt_input_file"]
    process, data = cli(
        tmp_path,
        "export",
        "--bundle",
        bundle,
        "--at",
        "2030-01-01T00:00:01Z",
        "--output-dir",
        tmp_path / "outside",
    )
    assert (
        process.returncode == 4
        and data["error"]["code"] == 4
        and not (tmp_path / "outside").exists()
    )


@pytest.mark.parametrize(
    "args",
    [
        ["fetch", "--source", "igrf"],
        ["fetch", "--source", "igrf", "--generation", "14", "--date", "2026-01-01"],
        ["fetch", "--source", "igrf", "--generation", "14", "--allow-provider-interpolation"],
        ["fetch", "--source", "igrf", "--generation", "14", "--strict-observed-window"],
        ["fetch", "--source", "igrf", "--generation", "14", "--model", "t89"],
        ["fetch", "--source", "omni", "--generation", "14", "--date", "2023-10-15"],
        [
            "fetch",
            "--source",
            "igrf",
            "--generation",
            "14",
            "--offline",
            "--input-dir",
            "somewhere",
        ],
    ],
)
def test_cli_bad_requests_before_io(args, tmp_path):
    process, value = cli(tmp_path, *args)
    assert process.returncode == 2 and value["error"]["code"] == 2
    assert not (tmp_path / "gtdataloader-data").exists()
