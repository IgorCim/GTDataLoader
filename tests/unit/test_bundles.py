"""Common bundles: real filesystem failures and untrusted numeric payloads."""

import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import numpy as np
import pytest

from gtdataloader.bundle_types import BundleFile
from gtdataloader.errors import BundleError
from gtdataloader.services import bundles
from gtdataloader.validation import bundle as validation


def npy(value=None):
    output = io.BytesIO()
    np.save(output, np.array([1.25, 2.5]) if value is None else value, allow_pickle=True)
    return output.getvalue()


def metadata(mode="local_import"):
    return bundles.bundle_metadata(
        mode=mode, retrieved_at="2026-12-04T00:00:00Z", model="test-fixture"
    )


def files():
    return [
        BundleFile("raw/source.txt", b"synthetic fixture\n", "raw", "raw-bytes-v1"),
        BundleFile("canonical/data.npy", npy(), "canonical", "numeric-npy-v1"),
    ]


def make(tmp_path):
    return Path(bundles.create_bundle(tmp_path, files(), metadata())["bundle"])


def rewrite(root, manifest):
    body = json.dumps(manifest).encode()
    (root / "manifest.json").write_bytes(body)
    report = json.loads((root / "validation.json").read_text())
    report["manifest_sha256"] = hashlib.sha256(body).hexdigest()
    (root / "validation.json").write_text(json.dumps(report))


def test_publish_inspect_and_new_unique_bundle(tmp_path):
    root = make(tmp_path / "кириллица и пробелы")
    before = {
        x.relative_to(root).as_posix(): x.read_bytes() for x in root.rglob("*") if x.is_file()
    }
    result = bundles.inspect(root)
    assert result["passed"] and result["mode"] == "local_import" and not result["gt_certified"]
    assert result["metadata"]["science"]["normalization"] is None
    another = make(root.parent)
    assert another != root
    assert before == {
        x.relative_to(root).as_posix(): x.read_bytes() for x in root.rglob("*") if x.is_file()
    }


def test_replay_is_explicit_and_preserves_source_age(tmp_path):
    root = make(tmp_path / "original")
    first = bundles.inspect(root)
    replay = bundles.replay_bundle(root, tmp_path / "offline")
    second = bundles.inspect(replay["bundle"])
    assert second["mode"] == "offline_replay"
    assert second["metadata"]["origin"]["retrieved_at"] == "2026-12-04T00:00:00Z"
    assert second["metadata"]["origin"]["reference_bundle"] == first["metadata"]["id"]
    assert first["metadata"]["files"] == second["metadata"]["files"]
    (root / "raw/source.txt").write_bytes(b"tampered")
    with pytest.raises(BundleError):
        bundles.replay_bundle(root, tmp_path / "must-not-exist")
    assert not (tmp_path / "must-not-exist").exists()


@pytest.mark.parametrize(
    "name", ["raw/source.txt", "canonical/data.npy", "manifest.json", "validation.json"]
)
def test_corrupt_or_missing_each_file_refused(tmp_path, name):
    root = make(tmp_path)
    path = root / name
    original = path.read_bytes()
    path.write_bytes(original + b"!")
    with pytest.raises(BundleError):
        bundles.inspect(root)
    path.unlink()
    with pytest.raises(BundleError):
        bundles.validate(root)


@pytest.mark.parametrize(
    "name",
    [
        "../outside",
        "/absolute",
        "raw/../outside",
        "raw\\bad",
        "raw//x",
        "raw/./x",
        "raw/NUL.txt",
        "raw/a:",
        "raw/a. ",
        "unknown/x",
    ],
)
def test_unsafe_paths_never_written(tmp_path, name):
    with pytest.raises(BundleError):
        bundles.create_bundle(
            tmp_path / "out", [BundleFile(name, b"x", "raw", "raw-bytes-v1")], metadata()
        )
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(
    "change",
    [
        "schema",
        "missing",
        "duplicate",
        "traversal",
        "role",
        "size-bool",
        "digest",
        "schema-product",
        "report",
        "origin",
        "naive-time",
        "coverage",
        "gt-claim",
    ],
)
def test_mutated_manifest_rejected_even_with_updated_report(tmp_path, change):
    root = make(tmp_path)
    value = json.loads((root / "manifest.json").read_text())
    if change == "schema":
        value["schema"] = "unknown-v9"
    elif change == "missing":
        del value["science"]
    elif change == "duplicate":
        value["files"].append(value["files"][0])
    elif change == "traversal":
        value["files"][0]["path"] = "raw/../../outside"
    elif change == "role":
        value["files"][0]["role"] = "gt"
    elif change == "size-bool":
        value["files"][0]["size"] = True
    elif change == "digest":
        value["files"][0]["sha256"] = "../x"
    elif change == "schema-product":
        value["files"][1]["schema"] = "pickle-v1"
    elif change == "origin":
        value["origin"]["mode"] = "probably-downloaded"
    elif change == "naive-time":
        value["origin"]["retrieved_at"] = "2026-12-04"
    elif change == "coverage":
        value["coverage"]["requested"] = {
            "start": "2026-01-01T00:00:00Z",
            "end_exclusive": "2026-01-02T00:00:00Z",
        }
    elif change == "gt-claim":
        value["gt_profile"]["status"] = "ready"
    elif change == "report":
        (root / "validation.json").write_text("{}")
        with pytest.raises(BundleError):
            bundles.validate(root)
        return
    rewrite(root, value)
    with pytest.raises(BundleError):
        bundles.validate(root)


@pytest.mark.parametrize("body", [b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}', b"not-json"])
def test_strict_json(body):
    with pytest.raises(BundleError):
        validation.read_json(body)


@pytest.mark.parametrize(
    "value",
    [
        np.array([object()]),
        np.array([np.nan]),
        np.array([np.inf]),
        np.array(["text"]),
        np.array(["NaT"], dtype="datetime64[s]"),
    ],
)
def test_untrusted_npy_refused_and_no_partial_bundle(tmp_path, value):
    with pytest.raises(BundleError):
        bundles.create_bundle(
            tmp_path,
            [BundleFile("canonical/data.npy", npy(value), "canonical", "numeric-npy-v1")],
            metadata(),
        )
    assert list(tmp_path.iterdir()) == []


def test_npz_numeric_and_expansion_limits(tmp_path, monkeypatch):
    out = io.BytesIO()
    np.savez_compressed(out, values=np.arange(10), present=np.ones(10, dtype=bool))
    result = bundles.create_bundle(
        tmp_path,
        [BundleFile("canonical/data.npz", out.getvalue(), "canonical", "numeric-npz-v1")],
        metadata(),
    )
    assert bundles.validate(result["bundle"])["passed"]
    monkeypatch.setattr(validation, "MAX_FILE_BYTES", 16)
    with pytest.raises(BundleError):
        validation.validate_numeric(out.getvalue(), "numeric-npz-v1")


def test_npz_traversal_and_duplicate_member():
    for names in [["../a.npy"], ["a.npy", "a.npy"]]:
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as archive:
            for index, name in enumerate(names):
                # Create duplicate central-directory names without emitting a test warning.
                info = zipfile.ZipInfo(name)
                if index:
                    archive.NameToInfo.clear()
                archive.writestr(info, npy())
        with pytest.raises(BundleError):
            validation.validate_numeric(out.getvalue(), "numeric-npz-v1")


def test_unlisted_file_and_symlink_rejected(tmp_path):
    root = make(tmp_path)
    (root / "hidden.txt").write_text("not-listed")
    with pytest.raises(BundleError):
        bundles.validate(root)
    (root / "hidden.txt").unlink()
    target = root / "raw/source.txt"
    external = tmp_path / "external.txt"
    external.write_bytes(target.read_bytes())
    target.unlink()
    try:
        target.symlink_to(external)
    except OSError:
        # Windows without symlink privilege: exercise the same required refusal
        # with a real hardlink rather than declaring a skipped PASS.
        os.link(external, target)
    with pytest.raises(BundleError):
        bundles.validate(root)


@pytest.mark.parametrize(
    "failure", [PermissionError("denied"), OSError(28, "disk full"), KeyboardInterrupt()]
)
def test_write_failure_or_cancel_preserves_previous(tmp_path, monkeypatch, failure):
    root = make(tmp_path)
    before = bundles.validate(root)

    def fail(*args, **kwargs):
        raise failure

    monkeypatch.setattr(bundles, "atomic_json", fail)
    with pytest.raises(type(failure)):
        make(tmp_path)
    assert bundles.validate(root) == before
    assert [x for x in tmp_path.iterdir() if x.name.startswith(".pending-")] == []


def test_rename_failure_preserves_previous(tmp_path, monkeypatch):
    root = make(tmp_path)
    before = bundles.validate(root)
    original = Path.rename

    def rename(path, target):
        if path.name.startswith(".pending-"):
            raise PermissionError("injected publish failure")
        return original(path, target)

    monkeypatch.setattr(Path, "rename", rename)
    with pytest.raises(PermissionError):
        make(tmp_path)
    assert bundles.validate(root) == before
    assert len(list(tmp_path.iterdir())) == 1


def test_abrupt_process_exit_leaves_only_unpublished_staging(tmp_path):
    root = make(tmp_path)
    script = """import os,sys
from gtdataloader.services import bundles
from gtdataloader.bundle_types import BundleFile
bundles.validate=lambda p:os._exit(23)
bundles.create_bundle(sys.argv[1],[BundleFile('raw/a',b'x','raw','raw-bytes-v1')],bundles.bundle_metadata(mode='generated',retrieved_at='2026-12-04T00:00:00Z'))
"""
    process = subprocess.run([sys.executable, "-B", "-I", "-c", script, str(tmp_path)], timeout=20)
    assert process.returncode == 23
    assert bundles.validate(root)["passed"]
    assert [x.name for x in tmp_path.glob("bundle-*")] == [root.name]
    assert len(list(tmp_path.glob(".pending-*"))) == 1


def test_legacy_t89_keeps_unselected_t96_nan_and_checks_coverage(tmp_path):
    from gtdataloader.schemas import OMNI_DTYPE

    rows = np.zeros(1, dtype=OMNI_DTYPE)
    rows["date"] = np.datetime64("2024-01-01")
    rows["T89_input"] = 3
    rows["T96_input"] = np.nan
    meta = metadata()
    meta["coverage"]["actual"] = {
        "start": "2024-01-01T00:00:00Z",
        "end_exclusive": "2024-01-01T01:00:00Z",
    }
    declarations = [BundleFile("gt/t89.npy", npy(rows), "gt", "legacy-t89-v1")]
    result = bundles.create_bundle(tmp_path, declarations, meta)
    assert bundles.validate(result["bundle"])["passed"]
    with pytest.raises(BundleError):
        bundles.create_bundle(
            tmp_path, [BundleFile("gt/t96.npy", npy(rows), "gt", "legacy-t96-v1")], meta
        )
    meta["coverage"]["actual"]["end_exclusive"] = "2024-01-01T02:00:00Z"
    with pytest.raises(BundleError):
        bundles.create_bundle(tmp_path, declarations, meta)


@pytest.mark.parametrize(
    "section,field,value",
    [
        ("model", "name", 1),
        ("versions", "parser", {}),
        ("versions", "loader", None),
        ("science", "units", "nT"),
        ("science", "reference_radius_km", -1),
        ("science", "source_degrees", {"min": 2, "max": 1}),
        ("science", "normalization", 12),
    ],
)
def test_invalid_metadata_values_refused(tmp_path, section, field, value):
    meta = metadata()
    meta[section][field] = value
    with pytest.raises(BundleError):
        bundles.create_bundle(tmp_path, files(), meta)


def test_oversized_npy_header_rejected_without_allocating_array():
    stream = io.BytesIO()
    np.lib.format.write_array_header_1_0(
        stream, {"shape": (10**12,), "fortran_order": False, "descr": "<f8"}
    )
    with pytest.raises(BundleError):
        validation.validate_numeric(stream.getvalue(), "numeric-npy-v1")
