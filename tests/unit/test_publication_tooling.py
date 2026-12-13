"""Distribution boundaries, immutable external fixtures and full/core separation."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest
import publication_support as support
from check_distributions import check_archive
import check_publication as gate


def manifest(rows):
    return dict(
        schema="gtdataloader-external-test-data-v1",
        id=hashlib.sha256(
            json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        files=rows,
        historical_payload_hashes=[],
    )


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "code"
    root.mkdir()
    corpus = tmp_path / "external"
    corpus.mkdir()
    (corpus / "example.bin").write_bytes(b"synthetic external fixture")
    rows = [dict(path="example.bin", size=26, sha256=support.sha(corpus / "example.bin"))]
    assert len(b"synthetic external fixture") == 26
    (root / "test-data-manifest.json").write_text(json.dumps(manifest(rows)))
    (root / "LICENSE").write_text(
        "Fixture author grants permission for these synthetic test bytes."
    )
    (root / "example.py").write_text("VALUE = 1\n")
    proof = [dict(path="LICENSE", sha256=support.sha(root / "LICENSE"))]
    entries = [
        dict(
            path=p.name,
            sha256=support.sha(p),
            status="confirmed",
            basis="Synthetic test code",
            evidence=proof,
        )
        for p in root.iterdir()
    ]
    (root / "publication-rights.json").write_text(
        json.dumps(
            dict(
                schema="gtdataloader-publication-rights-v1", files=entries, historical_data_blobs=[]
            )
        )
    )
    return root, corpus, manifest(rows)


def test_external_manifest_and_payload_are_verified(project):
    root, corpus, data = project
    assert support.verify_data(root, corpus)["id"] == data["id"]


@pytest.mark.parametrize(
    "name", ["../escape", "/absolute", "C:/absolute", "a\\b", "a//b", ".git/config"]
)
def test_external_paths_cannot_escape_or_copy_git_metadata(name):
    with pytest.raises(support.DataError):
        support.relative_name(name)


@pytest.mark.parametrize("mutation", ["missing", "size", "bytes"])
def test_corrupt_external_data_is_refused(project, mutation):
    root, corpus, _ = project
    target = corpus / "example.bin"
    if mutation == "missing":
        target.unlink()
    elif mutation == "size":
        target.write_bytes(b"short")
    else:
        target.write_bytes(b"X" * 26)
    with pytest.raises(support.DataError):
        support.verify_data(root, corpus)


def test_manifest_identity_is_checked(project):
    root, _, _ = project
    path = root / "test-data-manifest.json"
    value = json.loads(path.read_text())
    value["id"] = "0" * 64
    path.write_text(json.dumps(value))
    with pytest.raises(support.DataError, match="identity"):
        support.load_manifest(root)


def test_private_workspace_preserves_source_and_external_bytes(project, tmp_path):
    root, corpus, data = project
    before = {p.name: p.read_bytes() for p in root.iterdir()}
    output = support.prepare_workspace(root, corpus, tmp_path / "private workspace")
    assert {p.name: p.read_bytes() for p in root.iterdir()} == before
    assert (output / "tests/reference/example.bin").read_bytes() == (
        corpus / "example.bin"
    ).read_bytes()
    assert support.verify_data(output)["id"] == data["id"]
    assert json.loads((output / ".gtdl-test-workspace.json").read_text())["publish"] is False


@pytest.mark.parametrize("where", ["existing", "inside-project", "inside-corpus"])
def test_workspace_never_overwrites_or_writes_into_inputs(project, tmp_path, where):
    root, corpus, _ = project
    output = {
        "existing": tmp_path / "existing",
        "inside-project": root / "new",
        "inside-corpus": corpus / "new",
    }[where]
    if where == "existing":
        output.mkdir()
    with pytest.raises(support.DataError):
        support.prepare_workspace(root, corpus, output)


def test_changed_project_is_not_used_for_full_tests(project, tmp_path):
    root, corpus, _ = project
    (root / "example.py").write_text("VALUE = 2\n")
    with pytest.raises(support.DataError, match="reviewed inventory"):
        support.prepare_workspace(root, corpus, tmp_path / "output")
    assert not (tmp_path / "output").exists()


@pytest.mark.parametrize(
    "name,body",
    [
        ("renamed.py", b"synthetic external fixture"),
        ("other.npz", b"x"),
        ("numbers.json", b'{"coefficients":[1,2,3]}'),
        (".gtdl-test-workspace.json", b"{}"),
    ],
)
def test_scientific_payloads_are_refused_even_when_renamed(project, name, body):
    _, _, data = project
    with pytest.raises(support.PolicyError):
        support.check_content(name, body, data)


def test_metadata_dimensions_and_hashes_are_allowed(project):
    _, _, data = project
    support.check_content(
        "metadata.json",
        b'{"shapes":{"qs":[3,4,5,2]},"source":"https://example.invalid","sha256":"abc"}',
        data,
    )


def test_wheel_archive_traversal_is_refused(project, tmp_path):
    root, _, _ = project
    archive = tmp_path / "bad.whl"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("../outside.py", b"x")
    with pytest.raises(support.DataError):
        check_archive(archive, root)


def test_wheel_scientific_member_is_refused(project, tmp_path):
    root, _, _ = project
    archive = tmp_path / "bad.whl"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("gtdataloader/hidden.npy", b"x")
    with pytest.raises(support.PolicyError):
        check_archive(archive, root)


def test_clean_wheel_with_code_only_is_allowed(project, tmp_path):
    root, _, _ = project
    archive = tmp_path / "clean.whl"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("gtdataloader/example.py", b"VALUE=1\n")
    assert check_archive(archive, root)["scientific_payloads"] == 0


def test_cli_explains_missing_external_data_without_creating_ready_workspace(project, tmp_path):
    root, _, _ = project
    script = Path(__file__).resolve().parents[2] / "scripts/prepare_test_workspace.py"
    output = tmp_path / "ready"
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-I",
            str(script),
            "--project",
            str(root),
            "--data-root",
            str(tmp_path / "missing"),
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 5 and "Missing external test file" in result.stderr
    assert not output.exists()


def test_deleted_scientific_file_in_git_history_still_blocks_publication(project):
    import os

    root, _, _ = project
    env = dict(
        os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_OPTIONAL_LOCKS="0"
    )

    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(root), *args], env=env, stderr=subprocess.STDOUT
        )

    def commit(message):
        git("add", "--all")
        git(
            "-c",
            "user.name=Synthetic test",
            "-c",
            "user.email=test@invalid",
            "commit",
            "-m",
            message,
        )

    git("init")
    (root / "hidden.npz").write_bytes(b"synthetic external fixture")
    commit("Synthetic scientific payload")
    git("rm", "hidden.npz")
    commit("Remove only from current tree")
    with pytest.raises(support.PolicyError):
        gate.verify(root)
