"""Project tooling only: external fixtures and data-free distributions."""

import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import stat
import uuid


class DataError(ValueError):
    pass


class PolicyError(ValueError):
    pass


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def relative_name(name):
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise DataError("Invalid relative file name")
    if PurePosixPath(name).is_absolute() or PureWindowsPath(name).is_absolute():
        raise DataError("Absolute path is not allowed")
    if any(p in {"", ".", ".."} for p in name.split("/")):
        raise DataError("Unsafe relative file name")
    if ".git" in name.split("/"):
        raise DataError("Git metadata is not project source")
    return name


def load_manifest(project):
    data = json.loads((project / "test-data-manifest.json").read_text(encoding="utf-8"))
    if data.get("schema") != "gtdataloader-external-test-data-v1":
        raise DataError("Unsupported external test-data manifest")
    paths = set()
    total = 0
    for row in data["files"]:
        name = relative_name(row["path"])
        if name in paths:
            raise DataError("Duplicate external file")
        paths.add(name)
        if type(row["size"]) is not int or not 0 < row["size"] <= 16 * 1024 * 1024:
            raise DataError("Invalid external file size")
        if len(row["sha256"]) != 64 or any(c not in "0123456789abcdef" for c in row["sha256"]):
            raise DataError("Invalid external SHA256")
        total += row["size"]
    if not paths or len(paths) > 1024 or total > 128 * 1024 * 1024:
        raise DataError("External test-data limits exceeded")
    identity = hashlib.sha256(
        json.dumps(data["files"], sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if data.get("id") != identity:
        raise DataError("External test-data identity mismatch")
    return data


def checked_file(root, row):
    name = relative_name(row["path"])
    path = root / name
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise DataError("External data path escapes its root: " + name)
    if not path.is_file() or not stat.S_ISREG(path.stat().st_mode):
        raise DataError("Missing external test file: " + name)
    if path.stat().st_size != row["size"] or sha(path) != row["sha256"]:
        raise DataError("External test file changed: " + name)
    return path


def verify_data(project, reference_root=None):
    root = Path(reference_root) if reference_root else project / "tests/reference"
    data = load_manifest(project)
    for row in data["files"]:
        checked_file(root, row)
    return data


def prepare_workspace(project, source, output):
    """Copy reviewed project files and verified external data into a private tree."""
    project, source, output = (Path(p).resolve() for p in (project, source, output))
    if (
        output.exists()
        or output == project
        or output.is_relative_to(project)
        or output.is_relative_to(source)
    ):
        raise DataError("Use a new output directory outside the project")
    data = verify_data(project, source)
    rights = json.loads((project / "publication-rights.json").read_text(encoding="utf-8"))
    names = [relative_name(row["path"]) for row in rights["files"]]
    if len(set(names)) != len(names):
        raise DataError("Duplicate source inventory")
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = output.parent / (".gtdl-tests-" + uuid.uuid4().hex)
    stage.mkdir(exist_ok=False)
    # Failed stages remain available for diagnosis; an incomplete directory is
    # never renamed to the requested ready workspace. Original data is read-only.
    for row in rights["files"]:
        path = project / row["path"]
        if path.is_symlink() or not path.resolve().is_relative_to(project):
            raise DataError("Unsafe project source")
        if path.stat().st_size > 16 * 1024 * 1024:
            raise DataError("Project source file is too large")
        if sha(path) != row["sha256"]:
            raise DataError("Project differs from its reviewed inventory: " + row["path"])
        target = stage / row["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    shutil.copyfile(project / "publication-rights.json", stage / "publication-rights.json")
    for row in data["files"]:
        path = checked_file(source, row)
        target = stage / "tests/reference" / row["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256()
        size = 0
        with path.open("rb") as incoming, target.open("xb") as outgoing:
            while chunk := incoming.read(min(1024 * 1024, row["size"] + 1 - size)):
                size += len(chunk)
                if size > row["size"]:
                    raise DataError("External file grew while copying")
                digest.update(chunk)
                outgoing.write(chunk)
        if size != row["size"] or digest.hexdigest() != row["sha256"]:
            raise DataError("External test file changed during copy")
    verify_data(stage)
    (stage / ".gtdl-test-workspace.json").write_text(
        json.dumps(
            {"external_test_data": True, "corpus_id": data["id"], "publish": False}, indent=2
        )
        + "\n",
        encoding="utf-8",
    )
    stage.rename(output)
    return output


FORBIDDEN_SUFFIXES = {
    ".npy",
    ".npz",
    ".mat",
    ".shc",
    ".dbl",
    ".mod",
    ".gz",
    ".zip",
    ".bundle",
    ".csv",
    ".dat",
    ".h5",
    ".hdf5",
    ".nc",
    ".so",
    ".dll",
    ".pyd",
    ".whl",
    ".tar",
    ".tgz",
    ".bz2",
    ".xz",
    ".7z",
    ".bin",
}
OUTPUT_PARTS = {"gtdataloader-data", "external-data", "test-data", "corpus", "inputs", "results"}


def check_content(name, body, data):
    """Reject stored datasets; hashes, URLs, recipes and synthetic test code stay."""
    name = relative_name(name)
    path = PurePosixPath(name)
    if path.suffix.lower() in FORBIDDEN_SUFFIXES or set(path.parts) & OUTPUT_PARTS:
        raise PolicyError("Scientific/output payload is not distributable: " + name)
    if name == ".gtdl-test-workspace.json":
        raise PolicyError("Private test workspace marker in distribution")
    known_names = {"tests/reference/" + r["path"] for r in data["files"]}
    if name in known_names:
        raise PolicyError("External scientific fixture in distribution: " + name)
    known_hashes = {r["sha256"] for r in data["files"]}
    known_hashes.update(r["sha256"] for r in data.get("historical_payload_hashes", []))
    if hashlib.sha256(body).hexdigest() in known_hashes:
        raise PolicyError("Scientific payload renamed to another path: " + name)
    if name.startswith("tests/reference/") and path.suffix == ".txt" and "LICENCE" not in name:
        raise PolicyError("Coefficient-like text file under tests/reference: " + name)
    if path.suffix == ".patch" and b"GIT binary patch" in body:
        raise PolicyError("Binary payload in integration patch")
    if path.suffix == ".json":
        value = json.loads(body)

        def walk(x, parents=()):
            if isinstance(x, dict):
                for key, child in x.items():
                    if (
                        key
                        in {
                            "coefficients",
                            "fields",
                            "xyz_nt",
                            "qs",
                            "gh",
                            "field_primary",
                            "field_induced",
                        }
                        and isinstance(child, list)
                        and "shapes" not in parents
                    ):
                        raise PolicyError("Numeric scientific results in JSON: " + name)
                    walk(child, (*parents, key))
            elif isinstance(x, list):
                if len(x) > 40 and all(isinstance(y, (float, int)) for y in x):
                    raise PolicyError("Large numeric array in JSON: " + name)
                for child in x:
                    if isinstance(child, (dict, list)):
                        walk(child, parents)

        walk(value)


def source_fingerprint(project):
    """Bind numerical/full tests to code, packaging and their declared scope."""
    rights = json.loads((project / "publication-rights.json").read_text(encoding="utf-8"))
    fixed = {
        "pyproject.toml",
        "MANIFEST.in",
        "requirements-test.txt",
        "requirements-release.txt",
        "test-data-manifest.json",
        "tests/core-profile.json",
        "tests/suite-counts.json",
    }
    rows = []
    for row in rights["files"]:
        name = row["path"]
        if (
            name in fixed
            or name.endswith(".py")
            and name.startswith(("src/", "tests/", "scripts/"))
        ):
            rows.append((name, sha(project / name)))
    return hashlib.sha256(json.dumps(sorted(rows), separators=(",", ":")).encode()).hexdigest()
