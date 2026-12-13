"""Read-only validation of common bundles, including bounded numeric payloads."""

from datetime import datetime, timezone
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import zipfile

import numpy as np

from gtdataloader.bundle_types import (
    BUNDLE_SCHEMA,
    NUMERIC_SCHEMAS,
    ORIGIN_MODES,
    VALIDATION_SCHEMA,
)
from gtdataloader.errors import BundleError, EnvironmentFailure
from gtdataloader.validation.drivers import (
    DRIVER_SCHEMAS,
    CSV_SCHEMA,
    validate_arrays,
    validate_weather_csv,
    validate_links,
)
from gtdataloader.validation.inputs import load_inputs, load_ta15_inputs, load_atmosphere_inputs

from gtdataloader.gauss_types import IGRF_SCHEMA, SNAPSHOT_SCHEMA, LEGACY_GAUSS_SCHEMA
from gtdataloader.validation.gauss import (
    load_arrays,
    validate_igrf_arrays,
    validate_snapshot_arrays,
    validate_gauss_links,
)

from gtdataloader.shc_types import SHC_SCHEMA, SHC_SNAPSHOT_SCHEMA, SHC_LEGACY_SCHEMA
from gtdataloader.validation.shc import validate_shc_arrays
from gtdataloader.validation.chaos import validate_shc_snapshot, validate_chaos_links

from gtdataloader.jf12_profiles import JF12_SCHEMA, JF12_MAT
from gtdataloader.validation.jf12 import validate_jf12_arrays, validate_jf12_links
from gtdataloader.mio_profiles import MIO_SCHEMA
from gtdataloader.validation.mio import validate_mio_arrays, validate_mio_links
from gtdataloader.planetary_profiles import PLANETARY_SCHEMA, PLANETARY_LEGACY
from gtdataloader.validation.planetary import validate_planetary_arrays, validate_planetary_links
from gtdataloader.earth_profiles import EARTH_SCHEMA, EARTH_SNAPSHOT, EARTH_LEGACY
from gtdataloader.validation.earth import (
    validate_earth_arrays,
    validate_earth_snapshot,
    validate_earth_links,
)

MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_BUNDLE_BYTES = 256 * 1024 * 1024
MAX_FILES = 64
MAX_JSON_BYTES = 1024 * 1024


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise BundleError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(body):
    if len(body) > MAX_JSON_BYTES:
        raise BundleError("JSON exceeds the size limit")
    try:
        return json.loads(body, object_pairs_hook=_unique_object, parse_constant=lambda x: _bad(x))
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise BundleError("Invalid JSON") from exc


def _bad(value):
    raise BundleError(f"Nonfinite JSON number: {value}")


def utc(value):
    if not isinstance(value, str):
        raise BundleError("UTC timestamp must be a string")
    try:
        date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise BundleError("Invalid UTC timestamp") from exc
    if date.tzinfo is None or date.utcoffset().total_seconds() != 0:
        raise BundleError("Explicit UTC offset required")
    return date.astimezone(timezone.utc)


def relative_name(name):
    if not isinstance(name, str) or len(name) > 240:
        raise BundleError("Invalid bundle path")
    path = PurePosixPath(name)
    if path.is_absolute() or str(path) != name or len(path.parts) < 2:
        raise BundleError("Bundle paths must be normalized relative POSIX paths")
    if path.parts[0] not in {"raw", "canonical", "gt"}:
        raise BundleError("File outside raw/canonical/gt")
    for part in path.parts:
        if (
            part in {".", ".."}
            or re.search(r'[<>:"\\|?*\x00-\x1f]', part)
            or part.endswith((" ", "."))
        ):
            raise BundleError("Unsafe or nonportable bundle path")
        if part.split(".")[0].upper() in {
            "CON",
            "PRN",
            "AUX",
            "NUL",
            *(f"COM{i}" for i in range(1, 10)),
            *(f"LPT{i}" for i in range(1, 10)),
        }:
            raise BundleError("Reserved Windows filename")
    return path


def bounded_bytes(path, limit):
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise BundleError(f"Expected an independent regular file: {path}")
    with path.open("rb") as stream:
        body = stream.read(limit + 1)
    if len(body) > limit:
        raise BundleError(f"File exceeds size limit: {path}")
    return body


def _header(body):
    stream = io.BytesIO(body)
    version = np.lib.format.read_magic(stream)
    if version == (1, 0):
        shape, _, dtype = np.lib.format.read_array_header_1_0(stream)
    elif version == (2, 0):
        shape, _, dtype = np.lib.format.read_array_header_2_0(stream)
    else:
        raise BundleError("Only bounded NPY 1.0/2.0 payloads are supported")
    if dtype.hasobject or math.prod(shape) * dtype.itemsize > MAX_FILE_BYTES:
        raise BundleError("Unsafe object array or oversized declared array")
    if stream.tell() + math.prod(shape) * dtype.itemsize != len(body):
        raise BundleError("NPY payload length does not match its header")


def _numeric(array):
    if array.dtype.names:
        for name in array.dtype.names:
            _numeric(array[name])
    elif array.dtype.kind in "biufc":
        if not np.all(np.isfinite(array)):
            raise BundleError("Nonfinite numeric payload")
    elif array.dtype.kind in "Mm":
        if np.any(np.isnat(array)):
            raise BundleError("Invalid numeric time payload")
    else:
        raise BundleError("Only numeric, boolean and time arrays are supported")


def validate_numeric(body, schema):
    try:
        if (
            schema == "numeric-npz-v1"
            or schema in DRIVER_SCHEMAS
            or schema
            in {
                IGRF_SCHEMA,
                SNAPSHOT_SCHEMA,
                SHC_SCHEMA,
                SHC_SNAPSHOT_SCHEMA,
                EARTH_SCHEMA,
                EARTH_SNAPSHOT,
                PLANETARY_SCHEMA,
                MIO_SCHEMA,
                JF12_SCHEMA,
            }
        ):
            with zipfile.ZipFile(io.BytesIO(body)) as archive:
                members = archive.infolist()
                if (
                    not 1 <= len(members) <= MAX_FILES
                    or sum(x.file_size for x in members) > MAX_FILE_BYTES
                ):
                    raise BundleError("NPZ expansion limit exceeded")
                names = set()
                for item in members:
                    if (
                        not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*\.npy", item.filename)
                        or item.filename in names
                    ):
                        raise BundleError("Invalid or duplicate NPZ member")
                    names.add(item.filename)
                    raw = archive.read(item)
                    _header(raw)
                    _numeric(np.load(io.BytesIO(raw), allow_pickle=False))
            if schema in DRIVER_SCHEMAS:
                return validate_arrays(body, schema)
            if schema == IGRF_SCHEMA:
                validate_igrf_arrays(load_arrays(body))
            elif schema == SNAPSHOT_SCHEMA:
                validate_snapshot_arrays(load_arrays(body))
            elif schema == JF12_SCHEMA:
                validate_jf12_arrays(load_arrays(body))
            elif schema == MIO_SCHEMA:
                validate_mio_arrays(load_arrays(body))
            elif schema == PLANETARY_SCHEMA:
                validate_planetary_arrays(load_arrays(body))
            elif schema == EARTH_SCHEMA:
                validate_earth_arrays(load_arrays(body))
            elif schema == EARTH_SNAPSHOT:
                validate_earth_snapshot(load_arrays(body))
            elif schema == SHC_SCHEMA:
                validate_shc_arrays(load_arrays(body))
            elif schema == SHC_SNAPSHOT_SCHEMA:
                validate_shc_snapshot(load_arrays(body))
        else:
            _header(body)
            source = io.BytesIO(body)
            rows = None
            if schema in {"legacy-t89-v1", "legacy-t96-v1"}:
                rows = load_inputs(source, "89" if schema == "legacy-t89-v1" else "96")
            elif schema == "legacy-ta15-v1":
                rows = load_ta15_inputs(source)
            elif schema == "legacy-msis-v1":
                rows = load_atmosphere_inputs(source)
            else:
                _numeric(np.load(source, allow_pickle=False))
            if rows is not None:
                step = (
                    np.timedelta64(5, "m") if schema == "legacy-ta15-v1" else np.timedelta64(1, "h")
                )
                return {
                    "start": np.datetime_as_string(rows["date"][0], unit="s", timezone="UTC"),
                    "end_exclusive": np.datetime_as_string(
                        rows["date"][-1] + step, unit="s", timezone="UTC"
                    ),
                }
    except (ValueError, KeyError, OSError, EOFError, zipfile.BadZipFile, OverflowError) as exc:
        raise BundleError(f"Invalid {schema} payload") from exc


def _metadata(manifest):
    required = {
        "schema",
        "id",
        "created_at",
        "origin",
        "model",
        "coverage",
        "science",
        "versions",
        "quality",
        "processing",
        "references",
        "gt_profile",
        "files",
    }
    if (
        not isinstance(manifest, dict)
        or set(manifest) != required
        or manifest["schema"] != BUNDLE_SCHEMA
    ):
        raise BundleError("Unknown or incomplete manifest schema")
    if not re.fullmatch(r"[0-9a-f]{32}", str(manifest["id"])):
        raise BundleError("Invalid bundle identifier")
    utc(manifest["created_at"])
    origin = manifest["origin"]
    if not isinstance(origin, dict) or set(origin) != {
        "mode",
        "retrieved_at",
        "request_url",
        "final_url",
        "release",
        "reference_bundle",
    }:
        raise BundleError("Invalid provenance schema")
    if origin["mode"] not in ORIGIN_MODES:
        raise BundleError("Unknown provenance mode")
    if utc(origin["retrieved_at"]) > utc(manifest["created_at"]):
        raise BundleError("Source retrieval time cannot follow bundle creation")
    if any(
        origin[k] is not None and not isinstance(origin[k], str)
        for k in ["request_url", "final_url", "release", "reference_bundle"]
    ):
        raise BundleError("Invalid provenance values")
    if origin["mode"] in {"network", "validated_cache"} and not all(
        origin[k] for k in ["request_url", "final_url"]
    ):
        raise BundleError("Network provenance requires request and final URLs")
    sections = {
        "model": {"name", "body", "component", "generation"},
        "science": {
            "units",
            "coordinates",
            "normalization",
            "reference_radius_km",
            "time_law",
            "source_degrees",
            "exported_degrees",
        },
        "versions": {"loader", "parser", "converter"},
        "references": {"publication", "license"},
        "gt_profile": {"status", "profile", "limitations"},
    }
    for key, fields in sections.items():
        if not isinstance(manifest[key], dict) or set(manifest[key]) != fields:
            raise BundleError(f"Invalid {key} metadata schema")
    for section in ["model", "versions", "references"]:
        if any(
            value is not None and not isinstance(value, str) for value in manifest[section].values()
        ):
            raise BundleError(f"Invalid text metadata in {section}")
    if not manifest["versions"]["loader"]:
        raise BundleError("Loader version required")
    science = manifest["science"]
    for field in ["coordinates", "normalization", "time_law"]:
        if science[field] is not None and not isinstance(science[field], str):
            raise BundleError("Invalid scientific text metadata")
    units = science["units"]
    if units is not None and (
        not isinstance(units, dict)
        or not all(isinstance(k, str) and isinstance(v, str) for k, v in units.items())
    ):
        raise BundleError("Units must be an explicit text mapping or null")
    radius = science["reference_radius_km"]
    if radius is not None and (
        type(radius) not in (int, float) or not math.isfinite(radius) or radius <= 0
    ):
        raise BundleError("Invalid positive reference radius")
    for field in ["source_degrees", "exported_degrees"]:
        degrees = science[field]
        if degrees is not None and (
            not isinstance(degrees, dict)
            or set(degrees) != {"min", "max"}
            or any(type(v) is not int for v in degrees.values())
            or not 0 <= degrees["min"] <= degrees["max"]
        ):
            raise BundleError("Invalid degree range")
    if manifest["gt_profile"]["status"] != "not_certified":
        raise BundleError("Stage 2 storage cannot certify GT scientific compatibility")
    if not isinstance(manifest["gt_profile"]["limitations"], list):
        raise BundleError("Explicit GT limitations required")
    for key in ["quality", "processing"]:
        if not isinstance(manifest[key], list):
            raise BundleError(f"Invalid {key} metadata")
    coverage = manifest["coverage"]
    if not isinstance(coverage, dict) or set(coverage) != {"requested", "actual"}:
        raise BundleError("Invalid coverage metadata")
    spans = []
    for kind in ["requested", "actual"]:
        span = coverage[kind]
        if span is None:
            spans.append(None)
        elif isinstance(span, dict) and set(span) == {"start", "end_exclusive"}:
            start, end = utc(span["start"]), utc(span["end_exclusive"])
            if not start < end:
                raise BundleError("Invalid half-open coverage interval")
            spans.append((start, end))
        else:
            raise BundleError("Invalid coverage interval")
    if spans[0] is not None and (
        spans[1] is None or spans[1][0] > spans[0][0] or spans[1][1] < spans[0][1]
    ):
        raise BundleError("Actual coverage does not contain the request")


def validate(bundle):
    """Verify structure, hashes and declared numeric schemas; never write files."""
    candidate = Path(bundle).expanduser()
    if candidate.is_symlink() or not candidate.is_dir():
        raise BundleError("A bundle root must be an existing independent directory")
    root = candidate.resolve(strict=True)
    try:
        manifest_body = bounded_bytes(root / "manifest.json", MAX_JSON_BYTES)
        manifest = read_json(manifest_body)
        _metadata(manifest)
        files = manifest["files"]
        if not isinstance(files, list) or not 1 <= len(files) <= MAX_FILES:
            raise BundleError("Invalid manifest file count")
        seen = set()
        total = 0
        driver_payloads = {}
        gauss_payloads = {}
        for item in files:
            if not isinstance(item, dict) or set(item) != {
                "path",
                "role",
                "schema",
                "size",
                "sha256",
            }:
                raise BundleError("Invalid file record")
            relative = relative_name(item["path"])
            folded = item["path"].casefold()
            if folded in seen or item["role"] != relative.parts[0]:
                raise BundleError("Duplicate/case-colliding path or role mismatch")
            seen.add(folded)
            if type(item["size"]) is not int or not 0 <= item["size"] <= MAX_FILE_BYTES:
                raise BundleError("Invalid file size")
            total += item["size"]
            if (
                total > MAX_BUNDLE_BYTES
                or not isinstance(item["sha256"], str)
                or not re.fullmatch("[0-9a-f]{64}", item["sha256"])
            ):
                raise BundleError("Invalid bundle size or digest")
            for parent in relative.parents:
                if parent != PurePosixPath(".") and (root / str(parent)).is_symlink():
                    raise BundleError("Symlink parent in bundle")
            body = bounded_bytes(root / str(relative), MAX_FILE_BYTES)
            if len(body) != item["size"] or hashlib.sha256(body).hexdigest() != item["sha256"]:
                raise BundleError(f"Size/SHA256 mismatch: {relative}")
            gauss_payloads[item["path"]] = body
            if item["role"] != "raw":
                driver_payloads[item["path"]] = body
            if item["schema"] in NUMERIC_SCHEMAS:
                if item["role"] == "raw":
                    raise BundleError("Numeric products must be canonical or gt")
                actual = validate_numeric(body, item["schema"])
                if actual is not None:
                    declared = manifest["coverage"]["actual"]
                    if declared is None or any(utc(declared[k]) != utc(actual[k]) for k in actual):
                        raise BundleError(
                            "Declared coverage does not match legacy product timestamps"
                        )
            elif (
                item["schema"]
                in {
                    LEGACY_GAUSS_SCHEMA,
                    SHC_LEGACY_SCHEMA,
                    EARTH_LEGACY,
                    PLANETARY_LEGACY,
                    JF12_MAT,
                }
                and item["role"] == "gt"
            ):
                pass  # Compared against deterministic canonical-derived bytes below; never unpickle.
            elif item["schema"] == CSV_SCHEMA and item["role"] == "gt":
                validate_weather_csv(body)
            elif item["schema"] != "raw-bytes-v1" or item["role"] != "raw":
                raise BundleError("Unknown product schema")
        validate_links(manifest, driver_payloads)
        validate_gauss_links(manifest, gauss_payloads)
        validate_chaos_links(manifest, gauss_payloads)
        validate_earth_links(manifest, gauss_payloads)
        validate_planetary_links(manifest, gauss_payloads)
        validate_mio_links(manifest, gauss_payloads)
        validate_jf12_links(manifest, gauss_payloads)
        expected = {item["path"] for item in files} | {"manifest.json", "validation.json"}
        for entry in root.rglob("*"):
            if entry.is_symlink():
                raise BundleError("Symlink in bundle")
            name = entry.relative_to(root).as_posix()
            if entry.is_file() and name not in expected:
                raise BundleError(f"Unlisted file: {name}")
            if (
                entry.is_dir()
                and name not in {"raw", "canonical", "gt"}
                and not any(x.startswith(name + "/") for x in expected)
            ):
                raise BundleError(f"Unlisted directory: {name}")
        if not all((root / name).is_dir() for name in ["raw", "canonical"]):
            raise BundleError("Missing raw/canonical directory")
        recorded = read_json(bounded_bytes(root / "validation.json", MAX_JSON_BYTES))
        digest = hashlib.sha256(manifest_body).hexdigest()
        if recorded != {
            "schema": VALIDATION_SCHEMA,
            "passed": True,
            "manifest_sha256": digest,
            "scope": "integrity_and_declared_numeric_schemas",
            "files": len(files),
        }:
            raise BundleError("Invalid or stale validation report")
        return {
            "passed": True,
            "bundle": str(root),
            "manifest": str(root / "manifest.json"),
            "schema": BUNDLE_SCHEMA,
            "manifest_sha256": digest,
            "files": len(files),
            "bytes": total,
            "mode": manifest["origin"]["mode"],
            "scope": "integrity_and_declared_numeric_schemas",
            "gt_certified": False,
        }
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        if isinstance(exc, (BundleError, EnvironmentFailure)):
            raise
        raise BundleError(f"Bundle validation failed: {root}") from exc


def inspect(bundle):
    """Return verified metadata only. Invalid bundles never get a success view."""
    result = validate(bundle)
    body = bounded_bytes(Path(result["manifest"]), MAX_JSON_BYTES)
    if hashlib.sha256(body).hexdigest() != result["manifest_sha256"]:
        raise BundleError("Manifest changed during inspection")
    result["metadata"] = read_json(body)
    return result
