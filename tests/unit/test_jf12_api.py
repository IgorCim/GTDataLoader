from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import io, json, subprocess, sys
import numpy as np
import pytest
from scipy.io import loadmat
from gtdataloader import api
from gtdataloader.errors import BundleError, RequestError
from gtdataloader.jf12_profiles import ALGORITHM, recipe_bytes


@pytest.fixture(scope="module", params=[0, 7])
def model(request, tmp_path_factory):
    r = api.JF12Request(
        seed=request.param,
        grid=8,
        box_size=1.0,
        l_min=0.25,
        l_max=1.0,
        spectral_index=5 / 3,
        algorithm=ALGORITHM,
        output_dir=tmp_path_factory.mktemp("jf12"),
    )
    return api.generate(r)


def arrays(base):
    with np.load(Path(base["bundle"]) / "canonical/jf12.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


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


def test_roundtrip_mat_and_canonical_preserve_every_value(model, tmp_path, monkeypatch):
    root = Path(model["bundle"])
    before = (root / "manifest.json").read_bytes()
    a = arrays(model)
    load = np.load

    def safe(*args, **kwargs):
        assert kwargs.get("allow_pickle", False) is False
        return load(*args, **kwargs)

    state = np.random.get_state()
    with monkeypatch.context() as patch:
        patch.setattr(np, "load", safe)
        mat = api.export(root, tmp_path / "mat", target="gt-mat")
        replay = api.replay_bundle(mat["bundle"], tmp_path / "replay")
        canonical = api.export(replay["bundle"], tmp_path / "canonical")
        again = api.export(canonical["bundle"], tmp_path / "again", target="gt")
        assert api.validate(again["bundle"])["passed"]
        view = api.inspect(root, rows=2)
        assert len(view["head"]) == 2 and view["head"][1]["index"] == [0, 0, 1]
    after = np.random.get_state()
    assert state[0] == after[0] and np.array_equal(state[1], after[1]) and state[2:] == after[2:]
    assert (root / "manifest.json").read_bytes() == before
    one = Path(mat["products"][0]["gt_input_file"])
    two = Path(again["products"][0]["gt_input_file"])
    assert one.read_bytes() == two.read_bytes()
    d = loadmat(one, spmatrix=False)
    assert all(
        np.array_equal(d[k], a[k]) and d[k].dtype == np.dtype("<f4") for k in ["Gx", "Gy", "Gz"]
    )
    assert (
        float(d["boxSize"].squeeze()) == 1.0
        and int(d["seed"].squeeze()) == int(a["seed"])
        and int(d["grid"].squeeze()) == 8
    )
    assert canonical["products"][0]["gt_input_file"] is None
    assert (Path(canonical["bundle"]) / "canonical/jf12.npz").read_bytes() == (
        root / "canonical/jf12.npz"
    ).read_bytes()


@pytest.mark.parametrize(
    "field",
    [
        "name",
        "body",
        "component",
        "algorithm",
        "origin",
        "release",
        "coordinates",
        "normalization",
        "units",
        "time_law",
        "coverage",
        "references",
        "versions",
        "preparation",
        "statistics",
        "statistics_type",
        "scope",
        "limitations",
        "consumer",
        "history",
    ],
)
def test_metadata_forgery_refused(model, tmp_path, field):
    def bad(m):
        if field in {"name", "body", "component"}:
            m["model"][field] = "wrong"
        elif field == "algorithm":
            m["model"]["generation"] = "default_rng"
        elif field == "origin":
            m["origin"]["mode"] = "network"
        elif field == "release":
            m["origin"]["release"] = "0" * 64
        elif field in {"coordinates", "normalization", "time_law"}:
            m["science"][field] = "wrong"
        elif field == "units":
            m["science"]["units"] = {"Gx": "nT"}
        elif field == "coverage":
            m["coverage"]["actual"] = {
                "start": "2000-01-01T00:00:00Z",
                "end_exclusive": "2001-01-01T00:00:00Z",
            }
        elif field == "references":
            m["references"]["publication"] = "unknown"
        elif field == "versions":
            m["versions"]["converter"] = "latest"
        elif field == "preparation":
            m["processing"][0]["rng"] = "default_rng"
        elif field == "statistics":
            m["quality"][0]["statistics"]["vector_rms"] = 2.0
        elif field == "statistics_type":
            m["quality"][0]["statistics"]["vector_rms"] = True
        elif field == "scope":
            m["quality"][0]["statistics"]["scope"] = "full Galactic field solenoidality certified"
        elif field == "limitations":
            m["gt_profile"]["limitations"] = []
        elif field == "consumer":
            m["gt_profile"]["profile"] = "fake"
        else:
            m["processing"].append({"operation": "export_jf12", "target": "gt-legacy"})

    with pytest.raises(BundleError):
        clone(model, tmp_path / "bad", mutate=bad)


@pytest.mark.parametrize(
    "field", ["raw", "role", "schema", "field", "seed", "shape", "extra", "missing", "mat"]
)
def test_payload_forgery_refused(model, tmp_path, field):
    base = model
    if field == "mat":
        base = api.export(model["bundle"], tmp_path / "mat", target="gt-mat")
        with pytest.raises(BundleError):
            clone(
                base,
                tmp_path / "bad",
                replacements={"gt/jf12-turbulence.mat": b"malicious object/compressed MAT"},
            )
    elif field == "raw":
        with pytest.raises(BundleError):
            clone(base, tmp_path / "bad", replacements={"raw/generation.json": b"{}"})
    elif field in {"role", "schema"}:
        kw = (
            {"roles": {"canonical/jf12.npz": "gt"}}
            if field == "role"
            else {"schemas": {"canonical/jf12.npz": "numeric-npz-v1"}}
        )
        with pytest.raises(BundleError):
            clone(base, tmp_path / "bad", **kw)
    else:
        a = arrays(base)
        if field == "field":
            a["Gx"][0, 0, 0] += 0.1
        elif field == "seed":
            a["seed"] = np.array(999, dtype="<u4")
        elif field == "shape":
            a["Gx"] = a["Gx"][:, :, :-1]
        elif field == "extra":
            a["unknown"] = np.array(0)
        else:
            del a["Gz"]
        stream = io.BytesIO()
        np.savez_compressed(stream, **a)
        replacements = {"canonical/jf12.npz": stream.getvalue()}
        if field == "seed":
            replacements["raw/generation.json"] = recipe_bytes(
                a
            )  # Forge raw digest too; seed reconstruction must still fail.
        with pytest.raises(BundleError):
            clone(base, tmp_path / "bad", replacements=replacements)


@pytest.mark.parametrize(
    "target,at", [("gt-legacy", None), ("canonical", 2000), ("gt-mat", "2020-01-01"), (None, True)]
)
def test_no_gauss_or_epoch_claim(model, tmp_path, target, at):
    with pytest.raises(RequestError):
        api.export(model["bundle"], tmp_path / "bad", target=target, at=at)
    with pytest.raises(RequestError):
        api.select_coefficients(model["bundle"], at)
    assert not (tmp_path / "bad").exists()


def test_fetch_never_implicitly_generates(tmp_path):
    r = api.JF12Request(0, 16, 1.0, 0.125, 1.0, 5 / 3, ALGORITHM, output_dir=tmp_path / "bad")
    with pytest.raises(RequestError):
        api.fetch(r)
    with pytest.raises(RequestError):
        api.convert(r, tmp_path / "not-an-approved-input.mat")
    assert not (tmp_path / "bad").exists()


def cli(tmp, *args, machine=True):
    command = [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, args)] + (
        ["--json"] if machine else []
    )
    p = subprocess.run(command, cwd=tmp, capture_output=True, text=True, timeout=120)
    return p, json.loads(p.stdout) if machine else p.stdout


PARAMS = [
    "--model",
    "jf12",
    "--algorithm",
    ALGORITHM,
    "--seed",
    "0",
    "--grid",
    "16",
    "--box-size",
    "1",
    "--l-min",
    ".125",
    "--l-max",
    "1",
    "--spectral-index",
    str(5 / 3),
]


def test_cli_generate_export_validate_and_dry_run(tmp_path):
    proc, r = cli(tmp_path, "generate", *PARAMS, "--output-dir", tmp_path / "generated")
    assert proc.returncode == 0 and r["result"]["products"][0]["shape"] == [16, 16, 16]
    bundle = r["result"]["bundle"]
    proc, r = cli(
        tmp_path,
        "export",
        "--bundle",
        bundle,
        "--target",
        "gt-mat",
        "--output-dir",
        tmp_path / "mat",
    )
    assert proc.returncode == 0
    proc, r = cli(tmp_path, "validate", "--bundle", r["result"]["bundle"])
    assert proc.returncode == 0 and r["result"]["passed"]
    proc, r = cli(
        tmp_path,
        "generate",
        *PARAMS,
        "--grid",
        "512",
        "--l-min",
        str(2 / 512),
        "--dry-run",
        "--output-dir",
        tmp_path / "absent",
    )
    assert (
        proc.returncode == 0
        and not r["result"]["generation_allowed"]
        and not (tmp_path / "absent").exists()
    )
    proc, text = cli(
        tmp_path, "generate", *PARAMS, "--output-dir", tmp_path / "human", machine=False
    )
    assert proc.returncode == 0 and "JF12mod:" in text and "canonical" in text


@pytest.mark.parametrize(
    "extra",
    [
        ["--seed", "-1"],
        ["--grid", "512", "--l-min", str(2 / 512)],
        ["--l-min", ".001"],
        ["--max-memory-mib", "1"],
        ["--spectral-index", "4"],
        ["--algorithm", "latest"],
    ],
)
def test_cli_refusal_has_request_code_without_output(tmp_path, extra):
    proc, r = cli(tmp_path, "generate", *PARAMS, *extra, "--output-dir", tmp_path / "absent")
    assert proc.returncode == 2 and r["error"]["code"] == 2 and not (tmp_path / "absent").exists()


@pytest.mark.parametrize(
    "source,options,filename",
    [
        ("difi", ["--model-version", "6"], "SW_TEST_MIO_SHA_2D_XXXX_0701.txt"),
        ("cm6", ["--component", "ionosphere"], "MIO_CM6.DBL"),
    ],
)
def test_previous_mio_human_output_no_rows_key_error(tmp_path, source, options, filename):
    file = Path(__file__).resolve().parents[1] / "reference/mio" / filename
    proc, text = cli(
        tmp_path,
        "convert",
        "--source",
        source,
        *options,
        "--input",
        file,
        "--output-dir",
        tmp_path / "mio",
        machine=False,
    )
    assert (
        proc.returncode == 0
        and "canonical/mio.npz" in text.replace("\\", "/")
        and "raw/canonical only" in text
    )


def test_catalog_generation_is_explicit_and_mat_is_optional():
    entry = next(x for x in api.catalog()["entries"] if x.get("model") == "jf12")
    assert (
        entry["source"] == "generated"
        and entry["status"] == "ready"
        and entry["algorithms"] == [ALGORITHM]
    )
    assert (
        entry["mat"]["extra"] == "mat"
        and entry["extra"] is None
        and not entry["large_grid_512_verified"]
    )


@pytest.mark.parametrize("operation", ["validate", "inspect", "replay", "export"])
def test_missing_mat_runtime_preserves_environment_failure(model, tmp_path, monkeypatch, operation):
    from gtdataloader.errors import EnvironmentFailure
    import gtdataloader.jf12_encoding as encoding

    mat = api.export(model["bundle"], tmp_path / "mat", target="gt-mat")

    def missing():
        raise EnvironmentFailure("JF12 requires gtdataloader[mat]")

    monkeypatch.setattr(encoding, "require_mat", missing)
    with pytest.raises(EnvironmentFailure, match=r"gtdataloader\[mat\]"):
        if operation == "validate":
            api.validate(mat["bundle"])
        elif operation == "inspect":
            api.inspect(mat["bundle"])
        elif operation == "replay":
            api.replay_bundle(mat["bundle"], tmp_path / "replayed")
        else:
            api.export(mat["bundle"], tmp_path / "canonical")
    assert not (tmp_path / "replayed").exists() and not (tmp_path / "canonical").exists()
