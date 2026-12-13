"""Create immutable common bundles and explicitly labelled offline copies."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import uuid

from gtdataloader import __version__
from gtdataloader.bundle_types import BUNDLE_SCHEMA, VALIDATION_SCHEMA, BundleFile
from gtdataloader.errors import BundleError
from gtdataloader.storage.primitives import atomic_json, retry_file
from gtdataloader.validation.bundle import (
    MAX_FILE_BYTES,
    bounded_bytes,
    relative_name,
    validate,
    inspect,
)


def bundle_metadata(
    *, mode, retrieved_at, request_url=None, final_url=None, release=None, model=None
):
    """Explicit unknowns stay null; storage never invents scientific metadata."""
    return {
        "origin": {
            "mode": mode,
            "retrieved_at": retrieved_at,
            "request_url": request_url,
            "final_url": final_url,
            "release": release,
            "reference_bundle": None,
        },
        "model": {"name": model, "body": None, "component": None, "generation": None},
        "coverage": {"requested": None, "actual": None},
        "science": {
            "units": None,
            "coordinates": None,
            "normalization": None,
            "reference_radius_km": None,
            "time_law": None,
            "source_degrees": None,
            "exported_degrees": None,
        },
        "versions": {"loader": __version__, "parser": None, "converter": None},
        "quality": [],
        "processing": [],
        "references": {"publication": None, "license": None},
        "gt_profile": {
            "status": "not_certified",
            "profile": None,
            "limitations": ["Storage integrity is not independent scientific validation"],
        },
    }


def create_bundle(output_dir, files, metadata):
    """Publish only after full validation. Existing bundles are never replaced.

    Atomic visibility is guaranteed on one local filesystem. This does not claim
    power-loss durability of a directory rename on every OS/filesystem.
    """
    if not isinstance(metadata, dict) or set(metadata) != {
        "origin",
        "model",
        "coverage",
        "science",
        "versions",
        "quality",
        "processing",
        "references",
        "gt_profile",
    }:
        raise BundleError("Pass complete metadata from bundle_metadata()")
    # Freeze and reject non-JSON/nonfinite values before touching the output.
    try:
        metadata = json.loads(json.dumps(metadata, allow_nan=False))
    except (ValueError, TypeError) as exc:
        raise BundleError("Metadata must be finite JSON") from exc
    files = list(files)
    from gtdataloader.validation.bundle import MAX_FILES, MAX_BUNDLE_BYTES

    if not 1 <= len(files) <= MAX_FILES:
        raise BundleError("Invalid file count")
    names = set()
    for item in files:
        if not isinstance(item, BundleFile):
            raise BundleError("Expected BundleFile declarations")
        relative_name(item.path)
        if item.path.casefold() in names:
            raise BundleError("Duplicate or case-colliding file")
        names.add(item.path.casefold())
    parent = Path(output_dir).expanduser().resolve()
    parent.mkdir(parents=True, exist_ok=True)
    identifier = uuid.uuid4().hex
    target = parent / ("bundle-" + identifier)
    if target.exists():
        raise BundleError("Bundle identifier collision; existing output preserved")
    staging = Path(tempfile.mkdtemp(prefix=".pending-", dir=parent))
    published = False
    try:
        for name in ["raw", "canonical"]:
            (staging / name).mkdir()
        records = []
        total = 0
        for item in files:
            body = (
                bounded_bytes(item.content, MAX_FILE_BYTES)
                if isinstance(item.content, Path)
                else item.content
            )
            if not isinstance(body, bytes) or len(body) > MAX_FILE_BYTES:
                raise BundleError("Bundle contents must be bounded bytes or a regular Path")
            total += len(body)
            if total > MAX_BUNDLE_BYTES:
                raise BundleError("Bundle size limit exceeded")
            path = staging / item.path
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(body)
                stream.flush()
                import os

                os.fsync(stream.fileno())
            records.append(
                {
                    "path": item.path,
                    "role": item.role,
                    "schema": item.schema,
                    "size": len(body),
                    "sha256": hashlib.sha256(body).hexdigest(),
                }
            )
        manifest = {
            "schema": BUNDLE_SCHEMA,
            "id": identifier,
            "created_at": datetime.now(timezone.utc).isoformat(),
            **metadata,
            "files": records,
        }
        atomic_json(staging / "manifest.json", manifest)
        digest = hashlib.sha256((staging / "manifest.json").read_bytes()).hexdigest()
        atomic_json(
            staging / "validation.json",
            {
                "schema": VALIDATION_SCHEMA,
                "passed": True,
                "manifest_sha256": digest,
                "scope": "integrity_and_declared_numeric_schemas",
                "files": len(records),
            },
        )
        validate(staging)
        # Destination is a fresh UUID directory; never replace a previous bundle.
        retry_file(staging.rename, target)
        published = True
    finally:
        if not published:
            if staging.parent != parent or not staging.name.startswith(".pending-"):
                raise RuntimeError("Unexpected staging directory")
            shutil.rmtree(staging)
    return validate(target)


def replay_bundle(bundle, output_dir):
    """Explicit offline replay preserves source retrieval time and original bytes."""
    checked = inspect(bundle)
    manifest = checked["metadata"]
    root = Path(checked["bundle"])
    metadata = {
        key: value
        for key, value in manifest.items()
        if key not in {"schema", "id", "created_at", "files"}
    }
    metadata["origin"] = {
        **metadata["origin"],
        "mode": "offline_replay",
        "reference_bundle": manifest["id"],
    }
    metadata["processing"] = [
        *metadata["processing"],
        {"operation": "verified_offline_replay", "manifest_sha256": checked["manifest_sha256"]},
    ]
    files = [
        BundleFile(x["path"], root / x["path"], x["role"], x["schema"]) for x in manifest["files"]
    ]
    return create_bundle(output_dir, files, metadata)
