from copy import deepcopy
from dataclasses import replace
import io, json
from pathlib import Path
import subprocess, sys
import numpy as np
import pytest
from gtdataloader import api
from gtdataloader.mio_profiles import PROFILES
from gtdataloader.errors import BundleError, RequestError, DriverDataError, CacheMiss, CacheError
from gtdataloader.storage.http import HTTPResult

F = Path(__file__).resolve().parents[1] / "reference/mio"


@pytest.fixture(scope="module", params=list(PROFILES))
def model(request, tmp_path_factory):
    p = PROFILES[request.param]
    return p, api.fetch(
        api.MIORequest(
            p["model"], output_dir=tmp_path_factory.mktemp("mio"), input_file=F / p["filename"]
        )
    )


def clone(base, out, mutate=None, replacements=None, roles=None, schemas=None):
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
                (schemas or {}).get(x["path"], x["schema"]),
            )
            for x in m["files"]
        ],
        meta,
    )


def test_roundtrip_all_terms_and_no_pickle(model, tmp_path, monkeypatch):
    p, base = model
    root = Path(base["bundle"])
    before = (root / "manifest.json").read_bytes()
    load = np.load

    def safe(*a, **k):
        assert k.get("allow_pickle", False) is False
        return load(*a, **k)

    with monkeypatch.context() as patch:
        patch.setattr(np, "load", safe)
        replay = api.replay_bundle(root, tmp_path / "replay")
        canonical = api.export(replay["bundle"], tmp_path / "export")
        again = api.export(canonical["bundle"], tmp_path / "again", target="canonical")
        assert api.validate(again["bundle"])["passed"]
        view = api.inspect(again["bundle"], rows=2)
        assert view["status"] == "raw_canonical_only" and len(view["head"]) == 2
        assert (
            view["products"][0]["total_values"] == 136800
            and not view["products"][0]["gt_input_file"]
        )
        selected = api.select_mio_coefficients(
            again["bundle"], season=0.2, mut=12.0, f107=70.0, component="primary", region="above"
        )
        assert (
            len(selected["coefficients"]) == 1368
            and selected["is_internal"]
            and not selected["gt_certified"]
        )
    assert (root / "manifest.json").read_bytes() == before
    assert (Path(again["bundle"]) / "canonical/mio.npz").read_bytes() == (
        root / "canonical/mio.npz"
    ).read_bytes()


@pytest.mark.parametrize(
    "target,at", [("gt", None), ("gt-legacy", None), ("canonical", "2020-01-01"), (None, 2020.5)]
)
def test_unsafe_export_and_gauss_selection_refused(model, tmp_path, target, at):
    _, base = model
    with pytest.raises(RequestError):
        api.export(base["bundle"], tmp_path / "bad", target=target, at=at)
    with pytest.raises(RequestError):
        api.select_coefficients(base["bundle"], at)
    assert not (tmp_path / "bad").exists()


@pytest.mark.parametrize(
    "field",
    [
        "name",
        "component",
        "generation",
        "science",
        "coordinates",
        "normalization",
        "radius",
        "time",
        "origin",
        "release",
        "record",
        "versions",
        "references",
        "coverage",
        "prepare",
        "history",
        "limitations",
        "consumer",
    ],
)
def test_metadata_forgery_refused(model, tmp_path, field):
    _, base = model

    def bad(m):
        if field == "name":
            m["model"]["name"] = "ordinary Gauss"
        elif field == "component":
            m["model"]["component"] = "internal"
        elif field == "generation":
            m["model"]["generation"] = "latest"
        elif field == "science":
            m["science"]["exported_degrees"] = {"min": 1, "max": 60}
        elif field == "coordinates":
            m["science"]["coordinates"] = "geographic"
        elif field == "normalization":
            m["science"]["normalization"] = "4pi"
        elif field == "radius":
            m["science"]["reference_radius_km"] = 6371.0
        elif field == "time":
            m["science"]["time_law"] = "static"
        elif field == "origin":
            m["origin"]["final_url"] = "https://example.org/other"
        elif field == "release":
            m["origin"]["release"] = "0" * 64
        elif field == "record":
            m["quality"][0]["source_records"][0]["version"] = "latest"
        elif field == "versions":
            m["versions"]["converter"] = "one-column-gh"
        elif field == "references":
            m["references"]["publication"] = "unknown"
        elif field == "coverage":
            m["coverage"]["requested"] = {
                "start": "2020-01-01T00:00:00Z",
                "end_exclusive": "2020-01-02T00:00:00Z",
            }
        elif field == "prepare":
            m["processing"][0]["shape"] = [1368, 1]
        elif field == "history":
            m["processing"].append({"operation": "export_mio", "target": "gt-legacy"})
        elif field == "limitations":
            m["gt_profile"]["limitations"] = []
        else:
            m["gt_profile"]["profile"] = "ordinary-GT-Gauss"

    with pytest.raises(BundleError):
        clone(base, tmp_path / "bad", mutate=bad)


@pytest.mark.parametrize(
    "field", ["raw", "role", "schema", "qs", "gh", "transpose", "drop-column", "drop-component"]
)
def test_payload_forgery_refused(model, tmp_path, field):
    p, base = model
    if field == "raw":
        with pytest.raises(BundleError):
            clone(base, tmp_path / "bad", replacements={"raw/" + p["filename"]: b"tampered"})
    elif field in {"role", "schema"}:
        kw = (
            {"roles": {"canonical/mio.npz": "gt"}}
            if field == "role"
            else {"schemas": {"canonical/mio.npz": "numeric-npz-v1"}}
        )
        with pytest.raises(BundleError):
            clone(base, tmp_path / "bad", **kw)
    else:
        with np.load(Path(base["bundle"]) / "canonical/mio.npz", allow_pickle=False) as z:
            a = {k: z[k] for k in z.files}
        if field in {"qs", "gh"}:
            a[field][-1, -1, -1, -1] += 1
        elif field == "transpose":
            a["qs"] = a["qs"].transpose(0, 2, 1, 3)
        elif field == "drop-column":
            a["qs"] = a["qs"][..., :1]
        else:
            del a["gh"]
        out = io.BytesIO()
        np.savez_compressed(out, **a)
        with pytest.raises(BundleError):
            clone(base, tmp_path / "bad", replacements={"canonical/mio.npz": out.getvalue()})


@pytest.mark.parametrize("value", [None, True, [], {}, "DIFI", "latest", "difi8", "cm6"])
def test_unknown_model_before_io(tmp_path, value):
    with pytest.raises(RequestError):
        api.fetch(api.MIORequest(value, output_dir=tmp_path / "bad"))
    assert not (tmp_path / "bad").exists()


@pytest.mark.parametrize("value", [True, None, 0, -1, float("nan"), float("inf"), 301, 10**1000])
def test_bad_timeout_before_io(tmp_path, value):
    with pytest.raises(RequestError):
        api.fetch(api.MIORequest("difi6", output_dir=tmp_path / "bad", timeout=value))
    assert not (tmp_path / "bad").exists()


def test_modes_cache_reuse_offline_and_tamper(tmp_path):
    class Client:
        def __init__(self):
            self.calls = []

        def get(self, url, **kw):
            self.calls.append(url)
            p = next(p for p in PROFILES.values() if p["url"] == url)
            return HTTPResult((F / p["filename"]).read_bytes(), url, url, None)

    client = Client()
    cache = api.SourceCache(tmp_path / "cache", client=client)
    for p in PROFILES.values():
        req = api.MIORequest(p["model"], output_dir=tmp_path / p["model"])
        a = api.fetch(req, cache=cache)
        b = api.fetch(req, cache=cache)
        c = api.fetch(replace(req, offline=True), cache=cache)
        assert [x["mode"] for x in [a, b, c]] == ["network", "validated_cache", "offline_replay"]
        raw = tmp_path / "cache/objects" / (p["sha256"] + ".bin")
        raw.write_bytes(b"tampered")
        with pytest.raises(CacheError):
            api.fetch(replace(req, offline=True), cache=cache)
    assert len(client.calls) == 2


def test_convert_explicit_and_no_source_fallback(tmp_path):
    r = api.MIORequest("difi6", output_dir=tmp_path / "out")
    with pytest.raises(DriverDataError):
        api.convert(r, F / "MIO_CM6.DBL")
    with pytest.raises(CacheMiss):
        api.fetch(replace(r, offline=True))
    for kwargs in [dict(offline=True), dict(input_file=F / PROFILES[1]["filename"])]:
        with pytest.raises(RequestError):
            api.convert(replace(r, **kwargs), F / PROFILES[1]["filename"])
    with pytest.raises(RequestError):
        api.fetch(replace(r, offline=True, input_file=F / PROFILES[1]["filename"]))


def cli(tmp, *args):
    r = subprocess.run(
        [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, args), "--json"],
        cwd=tmp,
        capture_output=True,
        text=True,
        timeout=90,
    )
    return r, json.loads(r.stdout)


@pytest.mark.parametrize("code", list(PROFILES))
def test_cli_convert_inspect_validate_and_export_refusal(tmp_path, code):
    p = PROFILES[code]
    options = (
        ["--source", "difi", "--model-version", "6"]
        if code == 1
        else ["--source", "cm6", "--component", "ionosphere"]
    )
    proc, r = cli(
        tmp_path,
        "convert",
        *options,
        "--input",
        F / p["filename"],
        "--output-dir",
        tmp_path / "out",
    )
    assert proc.returncode == 0 and r["result"]["status"] == "raw_canonical_only"
    bundle = r["result"]["bundle"]
    for command in ["inspect", "validate"]:
        proc, v = cli(tmp_path, command, "--bundle", bundle)
        assert proc.returncode == 0 and v["ok"]
    proc, e = cli(
        tmp_path,
        "export",
        "--bundle",
        bundle,
        "--target",
        "gt-legacy",
        "--output-dir",
        tmp_path / "bad",
    )
    assert proc.returncode == 2 and "MIO" in proc.stderr and not (tmp_path / "bad").exists()
    proc, v = cli(
        tmp_path,
        "export",
        "--bundle",
        bundle,
        "--target",
        "canonical",
        "--output-dir",
        tmp_path / "canonical",
    )
    assert proc.returncode == 0 and v["result"]["status"] == "raw_canonical_only"


@pytest.mark.parametrize(
    "extra",
    [
        ["--date", "2020-01-01"],
        ["--model", "difi6"],
        ["--component", "core"],
        ["--model-version", "8.5"],
        ["--generation", "14"],
        ["--dataset", "all"],
        ["--strict-observed-window"],
        ["--allow-provider-interpolation"],
    ],
)
def test_cli_irrelevant_options_before_io(tmp_path, extra):
    proc, r = cli(
        tmp_path,
        "fetch",
        "--source",
        "difi",
        "--model-version",
        "6",
        "--output-dir",
        tmp_path / "bad",
        *extra,
    )
    assert proc.returncode == 2 and r["error"]["code"] == 2 and not (tmp_path / "bad").exists()


def test_catalog_mio_status_does_not_change_earth_contract():
    entries = api.catalog()["entries"]
    d = next(x for x in entries if x.get("model") == "difi")
    cm = next(x for x in entries if x.get("source") == "cm6")
    assert d["status"] == "raw_canonical_only" and cm["status"] == "ready"
    assert cm["ionosphere"]["status"] == "raw_canonical_only" and len(cm["releases"]) == 2
    d["release"]["header"][0] = 999
    assert (
        next(x for x in api.catalog()["entries"] if x.get("model") == "difi")["release"]["header"][
            0
        ]
        == 60
    )
