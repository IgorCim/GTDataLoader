"""Exact release/cache/API/CLI, immutable originals and unsafe payload refusal."""

from copy import deepcopy
from pathlib import Path
import io, json, subprocess, sys
import numpy as np
import pytest
from gtdataloader import api
from gtdataloader.bundle_types import BundleFile
from gtdataloader.chaos_profiles import PROFILES
from gtdataloader.errors import BundleError, CacheError, CacheMiss, DriverDataError, RequestError
from gtdataloader.storage.http import HTTPResult

F = Path(__file__).resolve().parents[1] / "reference/chaos"


@pytest.fixture(scope="module", params=list(PROFILES))
def model(request, tmp_path_factory):
    v, c = request.param
    out = tmp_path_factory.mktemp("chaos")
    result = api.fetch(api.CHAOSRequest(v, c, output_dir=out, input_file=F / f"CHAOS-{v}_{c}.shc"))
    return v, c, result


def clone(result, out, mutate=None, replacements=None):
    root = Path(result["bundle"])
    m = api.inspect(root)["metadata"]
    meta = deepcopy(
        {k: v for k, v in m.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    if mutate:
        mutate(meta)
    replacement = replacements or {}
    return api.create_bundle(
        out,
        [
            BundleFile(
                x["path"],
                replacement.get(x["path"], (root / x["path"]).read_bytes()),
                x["role"],
                x["schema"],
            )
            for x in m["files"]
        ],
        meta,
    )


def test_roundtrip_exact_snapshot_legacy_and_no_unpickle(model, tmp_path, monkeypatch):
    v, c, base = model
    before = (Path(base["bundle"]) / "manifest.json").read_bytes()
    assert base["mode"] == "local_import" and base["version"] == v and base["component"] == c
    preview = api.inspect(base["bundle"], rows=3)
    assert preview["head"][0]["n"] == (1 if c == "core" else 21)
    expected = api.select_coefficients(base["bundle"], "2020-01-01T12:00Z")
    original_load = np.load

    def safe(*args, **kwargs):
        assert kwargs.get("allow_pickle", False) is False, "Loader attempted pickle"
        return original_load(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(np, "load", safe)
        snapshot = api.export(base["bundle"], tmp_path / "snapshot", at="2020-01-01T12:00Z")
        legacy = api.export(
            base["bundle"], tmp_path / "legacy", target="gt-legacy", at="2020-01-01T12:00Z"
        )
        assert (
            api.validate(legacy["bundle"])["passed"]
            and api.replay_bundle(legacy["bundle"], tmp_path / "replay")["passed"]
        )
        assert api.select_coefficients(snapshot["bundle"], "2020-01-01T12:00Z") == expected
    owned = original_load(legacy["products"][0]["gt_input_file"], allow_pickle=True).item()
    nmax = 20 if c == "core" else 185
    offset = 0 if c == "core" else 440
    assert owned["g"].shape == (1, nmax, nmax + 1) and owned["gh"].shape == (1, nmax * (nmax + 2))
    np.testing.assert_array_equal(owned["gh"][0, offset:], expected["coefficients"])
    assert np.all(owned["gh"][0, :offset] == 0)
    assert (Path(base["bundle"]) / "manifest.json").read_bytes() == before
    if c == "core":
        with pytest.raises(DriverDataError):
            api.select_coefficients(snapshot["bundle"], "2020-01-02")
        with pytest.raises(RequestError):
            api.export(base["bundle"], tmp_path / "no-date", target="gt-legacy")
        with pytest.raises(DriverDataError):
            api.export(base["bundle"], tmp_path / "late", at="2040-01-01")
    else:
        assert (
            api.select_coefficients(snapshot["bundle"], "2100-01-01")["coefficients"]
            == expected["coefficients"]
        )
        assert api.export(base["bundle"], tmp_path / "constant", target="gt-legacy")["passed"]


@pytest.mark.parametrize("bad", [None, True, 7.18, 8.5, "latest", "8.6", {}, []])
def test_explicit_version_before_io(bad, tmp_path):
    with pytest.raises(RequestError):
        api.fetch(api.CHAOSRequest(bad, "core", output_dir=tmp_path / "out"))
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("bad", [None, [], {}, "ionosphere"])
def test_explicit_component_before_io(bad, tmp_path):
    with pytest.raises(RequestError):
        api.fetch(api.CHAOSRequest("8.5", bad, output_dir=tmp_path / "out"))
    assert not (tmp_path / "out").exists()


class Client:
    allow_loopback_http = False

    def __init__(self):
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        v, c = next(key for key, p in PROFILES.items() if p["url"] == url)
        return HTTPResult((F / f"CHAOS-{v}_{c}.shc").read_bytes(), url, url, None)


def test_cache_pins_all_four_models_and_preserves_times(tmp_path):
    from dataclasses import replace

    client = Client()
    cache = api.SourceCache(tmp_path / "cache", client=client)
    for v, c in PROFILES:
        req = api.CHAOSRequest(v, c, output_dir=tmp_path / "out")
        one = api.fetch(req, cache=cache)
        two = api.fetch(req, cache=cache)
        three = api.fetch(replace(req, offline=True), cache=cache)
        assert [x["mode"] for x in [one, two, three]] == [
            "network",
            "validated_cache",
            "offline_replay",
        ]
        assert len({x["source_records"][0]["retrieved_at"] for x in [one, two, three]}) == 1
    assert len(client.calls) == 4 and len(set(client.calls)) == 4


def test_wrong_release_or_component_rejected(tmp_path):
    with pytest.raises(DriverDataError, match="SHA"):
        api.fetch(
            api.CHAOSRequest(
                "8.5", "core", input_file=F / "CHAOS-7.18_core.shc", output_dir=tmp_path / "out"
            )
        )
    assert not (tmp_path / "out").exists()
    with pytest.raises(CacheMiss):
        api.fetch(
            api.CHAOSRequest(
                "8.5",
                "core",
                offline=True,
                cache_dir=tmp_path / "absent",
                output_dir=tmp_path / "out",
            )
        )


@pytest.mark.parametrize(
    "what",
    ["radius", "component", "time_scale", "source_hash", "closed_coverage", "parser", "padding"],
)
def test_manifest_contradictions_refused(what, tmp_path):
    base = api.fetch(
        api.CHAOSRequest(
            "8.5", "core", input_file=F / "CHAOS-8.5_core.shc", output_dir=tmp_path / "source"
        )
    )

    def mutate(m):
        if what == "radius":
            m["science"]["reference_radius_km"] = 6371.0
        elif what == "component":
            m["model"]["component"] = "static"
        elif what == "time_scale":
            m["processing"][0]["source_time_scale"] = "calendar_year"
        elif what == "source_hash":
            m["quality"][0]["source_records"][0]["sha256"] = "0" * 64
        elif what == "closed_coverage":
            m["processing"][0]["validity_mjd2000_closed"][1] += 1
        elif what == "parser":
            m["versions"]["parser"] = "unknown"
        elif what == "padding":
            m["science"]["exported_degrees"] = {"min": 1, "max": 20}

    with pytest.raises(BundleError):
        clone(base, tmp_path / "invalid", mutate=mutate)
    assert not list((tmp_path / "invalid").glob("bundle-*"))


def test_changed_samples_and_spline_refused_even_with_new_hashes(tmp_path):
    base = api.fetch(
        api.CHAOSRequest(
            "8.5", "core", input_file=F / "CHAOS-8.5_core.shc", output_dir=tmp_path / "source"
        )
    )
    from gtdataloader.validation.gauss import load_arrays
    from gtdataloader.converters.igrf import npz_bytes

    original = load_arrays((Path(base["bundle"]) / "canonical/chaos.npz").read_bytes())
    for key in ["b0_samples", "b0_spline_coefficients"]:
        a = deepcopy(original)
        a[key][0, 0] += 1
        with pytest.raises(BundleError):
            clone(base, tmp_path / key, replacements={"canonical/chaos.npz": npz_bytes(a)})


def test_hostile_legacy_never_executes(tmp_path):
    base = api.fetch(
        api.CHAOSRequest(
            "8.5", "core", input_file=F / "CHAOS-8.5_core.shc", output_dir=tmp_path / "source"
        )
    )
    product = api.export(base["bundle"], tmp_path / "legacy", target="gt-legacy", at=2020.0)
    marker = tmp_path / "EXECUTED"

    class Hostile:
        def __reduce__(self):
            return (Path.write_text, (marker, "bad"))

    stream = io.BytesIO()
    np.save(stream, np.array(Hostile(), dtype=object), allow_pickle=True)
    with pytest.raises(BundleError, match="pickle was not executed"):
        clone(
            product,
            tmp_path / "invalid",
            replacements={"gt/CHAOS-8.5_core-snapshot.npy": stream.getvalue()},
        )
    assert not marker.exists()


def cli(tmp_path, *args):
    process = subprocess.run(
        [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, args), "--json"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=90,
    )
    return process, json.loads(process.stdout)


@pytest.mark.parametrize("v,c", list(PROFILES))
def test_actual_cli_convert_export_inspect(v, c, tmp_path):
    process, result = cli(
        tmp_path,
        "convert",
        "--source",
        "chaos",
        "--model-version",
        v,
        "--component",
        c,
        "--input",
        F / f"CHAOS-{v}_{c}.shc",
        "--output-dir",
        tmp_path / "out",
    )
    assert process.returncode == 0 and result["result"]["version"] == v
    bundle = result["result"]["bundle"]
    process, result = cli(
        tmp_path,
        "export",
        "--bundle",
        bundle,
        "--at",
        "2020-02-29T12:00Z",
        "--target",
        "gt-legacy",
        "--output-dir",
        tmp_path / "snapshot",
    )
    assert process.returncode == 0 and result["result"]["products"][0]["gt_input_file"]
    process, result = cli(tmp_path, "inspect", "--bundle", result["result"]["bundle"], "--rows", 1)
    assert process.returncode == 0 and result["result"]["snapshot"]["head"]
    if c == "core":
        process, result = cli(
            tmp_path,
            "export",
            "--bundle",
            bundle,
            "--at",
            "2040-01-01",
            "--output-dir",
            tmp_path / "outside",
        )
        assert process.returncode == 4 and not (tmp_path / "outside").exists()


@pytest.mark.parametrize(
    "args",
    [
        ["fetch", "--source", "chaos"],
        ["fetch", "--source", "chaos", "--model-version", "8.5"],
        [
            "fetch",
            "--source",
            "chaos",
            "--model-version",
            "8.5",
            "--component",
            "core",
            "--date",
            "2020-01-01",
        ],
        [
            "fetch",
            "--source",
            "chaos",
            "--model-version",
            "8.5",
            "--component",
            "core",
            "--generation",
            "14",
        ],
        [
            "fetch",
            "--source",
            "chaos",
            "--model-version",
            "8.5",
            "--component",
            "core",
            "--strict-observed-window",
        ],
        ["fetch", "--source", "igrf", "--generation", "14", "--component", "core"],
        ["fetch", "--source", "omni", "--date", "2023-10-15", "--model-version", "8.5"],
    ],
)
def test_cli_request_errors_before_io(args, tmp_path):
    process, result = cli(tmp_path, *args)
    assert process.returncode == 2 and result["error"]["code"] == 2
    assert not (tmp_path / "gtdataloader-data").exists()
