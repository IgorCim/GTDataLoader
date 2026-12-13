"""Bounded, offline input packages; no Loader import or executable serialization."""

from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

import numpy as np

SCHEMA = "gt-external-input-v1"
MAX_FILE = 64 * 1024**2
MAX_TOTAL = 256 * 1024**2


class ExternalInputError(ValueError):
    """An explicit external input is invalid; implicit fallback is forbidden."""


def require(condition, message):
    if not condition:
        raise ExternalInputError(message)


def _pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def read_json(body):
    try:

        def nonfinite(value):
            raise ExternalInputError("Nonfinite JSON constant")

        return json.loads(body, object_pairs_hook=_pairs, parse_constant=nonfinite)
    except (ValueError, UnicodeError) as exc:
        raise ExternalInputError("Invalid external input JSON") from exc


def _relative(value):
    require(type(value) is str and value and len(value) < 400, "Invalid package path")
    require("\\" not in value and ":" not in value, "Nonportable package path")
    path = PurePosixPath(value)
    require(
        not path.is_absolute() and all(x not in {"", ".", ".."} for x in value.split("/")),
        "Unsafe package path",
    )
    require(path.as_posix() == value, "Noncanonical package path")
    return value


def _read(path, limit):
    require(not path.is_symlink() and path.is_file(), "Missing file or symlink: " + str(path))
    require(path.stat().st_size <= limit, "External input exceeds size limit")
    with path.open("rb") as stream:
        body = stream.read(limit + 1)
    require(len(body) <= limit, "External input grew beyond size limit")
    return body


def numeric_npz(body):
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            entries = z.infolist()
            names = [x.filename for x in entries]
            require(
                1 <= len(entries) <= 32 and len(names) == len(set(names)), "Invalid NPZ inventory"
            )
            require(
                all(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*\.npy", x) for x in names),
                "Unsafe NPZ member",
            )
            require(sum(x.file_size for x in entries) <= MAX_FILE, "Expanded NPZ exceeds limit")
            require(
                all(
                    not x.flag_bits & 1
                    and x.compress_type in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
                    for x in entries
                ),
                "Unsupported NPZ encoding",
            )
        with np.load(io.BytesIO(body), allow_pickle=False) as archive:
            arrays = {key: archive[key].copy() for key in archive.files}
        require(
            all(a.dtype.kind in "biufM" and not a.dtype.hasobject for a in arrays.values()),
            "Non-numeric input array",
        )
        return arrays
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        if isinstance(exc, ExternalInputError):
            raise
        raise ExternalInputError("Invalid bounded numeric NPZ") from exc


@dataclass(frozen=True)
class InputPackage:
    path: Path
    manifest: dict
    arrays: dict
    source_manifest: dict
    bodies: dict


def load_package(filename, *, family=None):
    """Verify every byte before decoding the one declared numeric payload."""
    try:
        path = Path(filename).expanduser()
        require(not path.is_symlink(), "Input manifest must not be a symlink")
        if path.is_dir():
            path = path / "gt-input.json"
        require(path.name == "gt-input.json", "Expected explicit gt-input.json")
        root = path.parent.resolve(strict=True)
        manifest = read_json(_read(path, 1024**2))
        require(
            type(manifest) is dict
            and set(manifest)
            == {"schema", "identity", "time", "payload", "source", "files", "producer"},
            "External input manifest keys mismatch",
        )
        require(manifest["schema"] == SCHEMA, "Unsupported external input schema")
        identity = manifest["identity"]
        require(
            type(identity) is dict and type(identity.get("family")) is str, "Missing model identity"
        )
        if family is not None:
            require(identity["family"] == family, "Input package is for another model family")
        producer = manifest["producer"]
        require(
            type(producer) is dict
            and producer.get("name") == "gtdataloader"
            and type(producer.get("version")) is str,
            "Invalid producer metadata",
        )
        files = manifest["files"]
        require(type(files) is list and 3 <= len(files) <= 128, "Invalid package file count")
        bodies = {}
        total = 0
        for item in files:
            require(
                type(item) is dict and set(item) == {"path", "size", "sha256"},
                "Invalid file descriptor",
            )
            name = _relative(item["path"])
            require(
                name != "gt-input.json" and name not in bodies,
                "Duplicate or recursive package file",
            )
            require(
                type(item["size"]) is int and 0 <= item["size"] <= MAX_FILE, "Invalid file size"
            )
            require(
                type(item["sha256"]) is str and re.fullmatch(r"[a-f0-9]{64}", item["sha256"]),
                "Invalid SHA256",
            )
            candidate = root / name
            require(candidate.resolve().is_relative_to(root), "File escapes package")
            require(
                not any(
                    p.is_symlink()
                    for p in [candidate, *candidate.parents]
                    if p != root.parent and p.is_relative_to(root)
                ),
                "Symlink in external input",
            )
            body = _read(candidate, MAX_FILE)
            total += len(body)
            require(total <= MAX_TOTAL, "Input package total exceeds limit")
            require(
                len(body) == item["size"] and hashlib.sha256(body).hexdigest() == item["sha256"],
                "Input file integrity failed: " + name,
            )
            bodies[name] = body
        actual = set()
        for candidate in root.rglob("*"):
            require(not candidate.is_symlink(), "Symlink in input package")
            if candidate.is_file():
                actual.add(candidate.relative_to(root).as_posix())
        require(actual == set(bodies) | {"gt-input.json"}, "Unlisted or missing input file")
        source = manifest["source"]
        require(
            type(source) is dict and set(source) == {"manifest", "validation", "manifest_sha256"},
            "Invalid source binding",
        )
        require(
            source["manifest"] == "source/manifest.json"
            and source["validation"] == "source/validation.json",
            "Invalid source locations",
        )
        original = bodies[source["manifest"]]
        require(
            hashlib.sha256(original).hexdigest() == source["manifest_sha256"],
            "Source manifest binding failed",
        )
        source_manifest = read_json(original)
        validation = read_json(bodies[source["validation"]])
        require(
            source_manifest.get("schema") == "gtdataloader-bundle-v1",
            "Invalid original bundle schema",
        )
        require(
            validation.get("schema") == "gtdataloader-validation-v1"
            and validation.get("passed") is True
            and validation.get("manifest_sha256") == source["manifest_sha256"],
            "Original validation is missing or stale",
        )
        expected_source = {"source/manifest.json", "source/validation.json"}
        for item in source_manifest["files"]:
            name = "source/" + _relative(item["path"])
            require(name not in expected_source and name in bodies, "Invalid source inventory")
            require(
                len(bodies[name]) == item["size"]
                and hashlib.sha256(bodies[name]).hexdigest() == item["sha256"],
                "Source bytes differ from original manifest",
            )
            expected_source.add(name)
        payload = manifest["payload"]
        require(
            type(payload) is dict and set(payload) == {"path", "schema"},
            "Invalid payload declaration",
        )
        require(
            payload["path"] == "input.npz" and type(payload["schema"]) is str,
            "Invalid numeric payload",
        )
        require(
            set(bodies) == expected_source | {"input.npz"}, "Unexpected external input inventory"
        )
        arrays = numeric_npz(bodies["input.npz"])
        return InputPackage(path.resolve(), manifest, arrays, source_manifest, bodies)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        if isinstance(exc, ExternalInputError):
            raise
        raise ExternalInputError("Cannot load the explicit external input package") from exc
