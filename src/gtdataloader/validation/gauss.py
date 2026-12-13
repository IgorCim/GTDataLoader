"""Numeric Gauss invariants. No source/parser/converter or pickle execution."""

import io
import numpy as np
from gtdataloader.errors import BundleError
from gtdataloader.gauss_types import IGRF_GENERATIONS, natural_indices

KEYS = {
    "generation",
    "epochs",
    "n",
    "m",
    "kind",
    "coefficients",
    "presence",
    "sv",
    "sv_presence",
    "sv_interval",
}


def load_arrays(body):
    """Read numeric members only, after the bundle NPZ envelope size checks."""
    try:
        with np.load(io.BytesIO(body), allow_pickle=False) as archive:
            return {key: archive[key] for key in archive.files}
    except (OSError, ValueError, KeyError) as exc:
        raise BundleError("Invalid numeric Gauss NPZ") from exc


def validate_igrf_arrays(arrays):
    if not isinstance(arrays, dict) or set(arrays) != KEYS:
        raise BundleError("IGRF canonical members mismatch")

    def need(key, dtype, shape):
        a = arrays[key]
        if not isinstance(a, np.ndarray) or a.dtype != np.dtype(dtype) or a.shape != shape:
            raise BundleError(f"IGRF {key}: dtype/shape mismatch")
        if not np.all(np.isfinite(a)):
            raise BundleError(f"IGRF {key}: nonfinite values")

    need("generation", "<i2", ())
    generation = int(arrays["generation"])
    if generation not in IGRF_GENERATIONS:
        raise BundleError("Unsupported canonical IGRF generation")
    last, end = IGRF_GENERATIONS[generation]
    epochs = np.arange(1900, last + 1, 5, dtype="<f8")
    for key, dtype, shape in [
        ("epochs", "<f8", (len(epochs),)),
        ("n", "<i2", (195,)),
        ("m", "<i2", (195,)),
        ("kind", "u1", (195,)),
        ("coefficients", "<f8", (len(epochs), 195)),
        ("presence", "?", (len(epochs), 195)),
        ("sv", "<f8", (195,)),
        ("sv_presence", "?", (195,)),
        ("sv_interval", "<f8", (2,)),
    ]:
        need(key, dtype, shape)
    if not np.array_equal(arrays["epochs"], epochs) or not np.array_equal(
        arrays["sv_interval"], [last, end]
    ):
        raise BundleError("IGRF time axis/closed validity mismatch")
    n, m, kind = natural_indices()
    if any(
        not np.array_equal(arrays[key], expected)
        for key, expected in [("n", n), ("m", m), ("kind", kind)]
    ):
        raise BundleError("IGRF natural coefficient order mismatch")
    present = n[None, :] <= np.where(epochs < 2000, 10, 13)[:, None]
    if not np.array_equal(arrays["presence"], present) or not np.array_equal(
        arrays["sv_presence"], n <= 8
    ):
        raise BundleError("IGRF presence/truncation mismatch")
    if np.any(arrays["coefficients"][~present] != 0) or np.any(arrays["sv"][n > 8] != 0):
        raise BundleError("IGRF undefined degrees must contain explicit zeros")
    return generation


def validate_snapshot_arrays(a):
    required = {"generation", "epoch", "n", "m", "kind", "coefficients", "presence"}
    if set(a) != required:
        raise BundleError("Gauss snapshot members mismatch")
    for key, dtype, shape in [
        ("generation", "<i2", ()),
        ("epoch", "<f8", ()),
        ("n", "<i2", (195,)),
        ("m", "<i2", (195,)),
        ("kind", "u1", (195,)),
        ("coefficients", "<f8", (195,)),
        ("presence", "?", (195,)),
    ]:
        if (
            not isinstance(a[key], np.ndarray)
            or a[key].dtype != np.dtype(dtype)
            or a[key].shape != shape
            or not np.all(np.isfinite(a[key]))
        ):
            raise BundleError("Gauss snapshot dtype/shape/finite mismatch: " + key)
    if int(a["generation"]) not in IGRF_GENERATIONS:
        raise BundleError("Snapshot generation mismatch")
    for key, expected in zip(["n", "m", "kind"], natural_indices()):
        if not np.array_equal(a[key], expected):
            raise BundleError("Snapshot natural order mismatch")


def _expected_at(a, year):
    """Independent time validation; intentionally no converter dependency."""
    epochs = a["epochs"]
    if not epochs[0] <= year <= a["sv_interval"][1]:
        raise BundleError("Snapshot outside closed validity")
    if year >= epochs[-1]:
        return a["coefficients"][-1] + a["sv"] * (year - epochs[-1]), a["presence"][-1]
    values = np.array(
        [np.interp(year, epochs, column) for column in a["coefficients"].T], dtype="<f8"
    )
    exact = np.where(epochs == year)[0]
    if len(exact):
        present = a["presence"][int(exact[0])]
    else:
        right = int(np.searchsorted(epochs, year))
        present = a["presence"][right - 1] | a["presence"][right]
    return values, present


def validate_gauss_links(manifest, payloads):
    from datetime import datetime
    import hashlib
    from gtdataloader.gauss_types import (
        IGRF_SCHEMA,
        SNAPSHOT_SCHEMA,
        LEGACY_GAUSS_SCHEMA,
        IGRF_SCIENCE,
    )
    from gtdataloader.gauss_encoding import encode_gauss_legacy

    schemas = {IGRF_SCHEMA, SNAPSHOT_SCHEMA, LEGACY_GAUSS_SCHEMA}
    gauss = [x for x in manifest["files"] if x["schema"] in schemas]
    if not gauss:
        return
    records = {x["path"]: x for x in manifest["files"]}
    canonical = [x for x in gauss if x["schema"] == IGRF_SCHEMA]
    if len(canonical) != 1 or canonical[0]["path"] != "canonical/igrf.npz":
        raise BundleError("Expected one canonical IGRF table")
    a = load_arrays(payloads[canonical[0]["path"]])
    generation = validate_igrf_arrays(a)
    expected_model = {
        "name": "IGRF",
        "body": "Earth",
        "component": "core",
        "generation": str(generation),
    }
    if manifest["model"] != expected_model:
        raise BundleError("IGRF model metadata mismatch")
    if (
        manifest["versions"]["parser"] != "igrf-noaa-text-v1"
        or manifest["versions"]["converter"] != "igrf-linear-sv-v1"
    ):
        raise BundleError("Unknown IGRF parser/converter profile")
    science = {**manifest["science"], "exported_degrees": None}
    if science != IGRF_SCIENCE:
        raise BundleError("IGRF scientific metadata mismatch")
    if manifest["coverage"] != {"requested": None, "actual": None}:
        raise BundleError(
            "Closed IGRF validity is declared explicitly, not half-open driver coverage"
        )
    raw_name = f"raw/igrf{generation}coeffs.txt"
    expected_url = f"https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf{generation}coeffs.txt"
    if raw_name not in records or records[raw_name]["schema"] != "raw-bytes-v1":
        raise BundleError("Missing IGRF source")
    raw = payloads[raw_name]
    # Recheck every raw value against canonical data without using the parser.
    try:
        lines = raw.decode("ascii").splitlines()
        if len(lines) != 199:
            raise ValueError("Source row count")
        expected_first = f"# {generation}th Generation International Geomagnetic Reference Field Schmidt semi-normalised spherical harmonic coefficients, degree n=1,13"
        expected_units = "# in units nanoTesla for IGRF and definitive DGRF main-field models (degree n=1,8 nanoTesla/year for secular variation (SV))"
        last, end = IGRF_GENERATIONS[generation]
        expected_epochs = [
            "g/h",
            "n",
            "m",
            *[f"{y:.1f}" for y in a["epochs"]],
            f"{last}-{str(end)[-2:]}",
        ]
        labels = [
            "c/s",
            "deg",
            "ord",
            *["DGRF" if 1945 <= y < last else "IGRF" for y in a["epochs"]],
            "SV",
        ]
        if (
            lines[0].strip() != expected_first
            or lines[1].strip() != expected_units
            or lines[2].split() != labels
            or lines[3].split() != expected_epochs
        ):
            raise ValueError("Source header metadata")
        observed = {}
        for line in lines[4:]:
            cells = line.split()
            key = (int(cells[1]), int(cells[2]), {"g": 0, "h": 1}[cells[0]])
            if key in observed or len(cells) != len(a["epochs"]) + 4:
                raise ValueError("Source keys/columns")
            observed[key] = np.array([float(x) for x in cells[3:]], dtype="<f8")
        if set(observed) != set(zip(a["n"], a["m"], a["kind"])):
            raise ValueError("Source indices")
        for i, key in enumerate(zip(a["n"], a["m"], a["kind"])):
            if not np.array_equal(observed[key], np.append(a["coefficients"][:, i], a["sv"][i])):
                raise ValueError("Source/canonical values disagree")
    except (ValueError, KeyError, UnicodeError, IndexError) as exc:
        raise BundleError("IGRF raw/canonical mismatch") from exc
    try:
        quality = manifest["quality"]
        if (
            len(quality) != 1
            or set(quality[0]) != {"source_records"}
            or len(quality[0]["source_records"]) != 1
        ):
            raise ValueError("Source count")
        s = quality[0]["source_records"][0]
        if set(s) != {
            "path",
            "request_url",
            "final_url",
            "version",
            "retrieved_at",
            "mode",
            "sha256",
            "size",
            "coverage",
        }:
            raise ValueError("Source fields")
        origin = manifest["origin"]
        coverage = {
            "generation": generation,
            "validity_decimal_year_closed": [1900.0, float(a["sv_interval"][1])],
            "coefficient_count": 195,
        }
        if (
            s["path"] != raw_name
            or s["request_url"] != expected_url
            or s["coverage"] != coverage
            or s["version"] != f"igrf{generation}-table-v1"
        ):
            raise ValueError("Source identity")
        if s["sha256"] != hashlib.sha256(raw).hexdigest() or s["size"] != len(raw):
            raise ValueError("Source integrity")
        if s["mode"] not in {"network", "validated_cache", "offline_replay", "local_import"}:
            raise ValueError("Source acquisition mode")
        if s["mode"] == "local_import":
            if not s["final_url"].startswith("file:"):
                raise ValueError("Local import identity")
        elif s["final_url"] != expected_url:
            raise ValueError("Remote final URL")
        if (
            origin["request_url"] != s["request_url"]
            or origin["final_url"] != s["final_url"]
            or origin["retrieved_at"] != s["retrieved_at"]
            or origin["release"] != f"IGRF-{generation}"
        ):
            raise ValueError("Origin/source mismatch")
        if origin["mode"] not in {s["mode"], "offline_replay"}:
            raise ValueError("Origin mode mismatch")
        retrieved = datetime.fromisoformat(s["retrieved_at"].replace("Z", "+00:00"))
        if retrieved.tzinfo is None or retrieved.utcoffset().total_seconds() != 0:
            raise ValueError("Retrieval must be UTC")
        prepare = [
            p
            for p in manifest["processing"]
            if isinstance(p, dict) and p.get("operation") == "prepare_igrf"
        ]
        if (
            len(prepare) != 1
            or prepare[0]["generation"] != generation
            or prepare[0]["validity_decimal_year_closed"]
            != coverage["validity_decimal_year_closed"]
        ):
            raise ValueError("Preparation profile")
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise BundleError("IGRF provenance mismatch") from exc
    exports = [
        p
        for p in manifest["processing"]
        if isinstance(p, dict) and p.get("operation") == "export_igrf"
    ]
    snapshots = [x for x in gauss if x["schema"] == SNAPSHOT_SCHEMA]
    gt = [x for x in manifest["files"] if x["role"] == "gt"]
    expected_paths = {raw_name, "canonical/igrf.npz"}
    if not exports:
        if snapshots or gt:
            raise BundleError("Undeclared IGRF export")
    else:
        p = exports[-1]
        if p.get("target") not in {"canonical", "gt-legacy"}:
            raise BundleError("Unknown IGRF export target")
        at = p.get("at_decimal_year")
        if at is None:
            if snapshots:
                raise BundleError("Unexpected full-model snapshot")
            years = np.append(a["epochs"], a["sv_interval"][1])
            gh = np.vstack(
                [
                    a["coefficients"],
                    a["coefficients"][-1] + (a["sv_interval"][1] - a["sv_interval"][0]) * a["sv"],
                ]
            )
        else:
            if type(at) not in {float, int} or not np.isfinite(at):
                raise BundleError("Invalid snapshot time")
            if len(snapshots) != 1 or snapshots[0]["path"] != "canonical/snapshot.npz":
                raise BundleError("Expected one snapshot")
            snap = load_arrays(payloads["canonical/snapshot.npz"])
            validate_snapshot_arrays(snap)
            expected, present = _expected_at(a, at)
            if (
                int(snap["generation"]) != generation
                or float(snap["epoch"]) != at
                or not np.array_equal(snap["presence"], present)
                or not np.allclose(snap["coefficients"], expected, rtol=0, atol=1e-10)
            ):
                raise BundleError("Snapshot/base coefficients or time disagree")
            if p.get("at_utc") is not None:
                stamp = datetime.fromisoformat(p["at_utc"].replace("Z", "+00:00"))
                if stamp.tzinfo is None or stamp.utcoffset().total_seconds() != 0:
                    raise BundleError("Snapshot UTC required")
                if (
                    not datetime(1900, 1, 1, tzinfo=stamp.tzinfo)
                    <= stamp
                    <= datetime(int(a["sv_interval"][1]), 1, 1, tzinfo=stamp.tzinfo)
                ):
                    raise BundleError("Snapshot UTC outside closed validity")
                start = stamp.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
                end = start.replace(year=start.year + 1)
                if (
                    stamp.year + (stamp - start).total_seconds() / (end - start).total_seconds()
                    != at
                ):
                    raise BundleError("Snapshot UTC/decimal year mismatch")
            years = np.array([at], dtype="<f8")
            gh = snap["coefficients"][None, :]
            expected_paths.add("canonical/snapshot.npz")
        if p["target"] == "gt-legacy":
            filename = (
                f"gt/igrf{generation}" + ("-snapshot" if at is not None else "coeffs") + ".npy"
            )
            if len(gt) != 1 or gt[0]["path"] != filename or gt[0]["schema"] != LEGACY_GAUSS_SCHEMA:
                raise BundleError("IGRF legacy export declaration mismatch")
            expected_bytes = encode_gauss_legacy(years, gh, a["n"], a["m"], a["kind"])
            if payloads[filename] != expected_bytes:
                raise BundleError(
                    "Legacy Gauss bytes differ from canonical-derived safe encoding; pickle was not executed"
                )
            expected_paths.add(filename)
        elif gt:
            raise BundleError("Unexpected pickle export in canonical target")
    if manifest["science"]["exported_degrees"] != ({"min": 1, "max": 13} if gt else None):
        raise BundleError("IGRF exported degree metadata mismatch")
    if set(records) != expected_paths:
        raise BundleError("Unexpected IGRF payload set")
