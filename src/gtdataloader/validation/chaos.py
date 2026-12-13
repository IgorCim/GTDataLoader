"""Cross-file CHAOS provenance, source values, snapshots and safe legacy bytes."""

from datetime import datetime, timezone
import hashlib
import numpy as np
from gtdataloader.bspline import evaluate_spline
from gtdataloader.chaos_profiles import PROFILES, SCIENCE, PUBLICATIONS, LICENSES
from gtdataloader.errors import BundleError
from gtdataloader.shc_encoding import full_vector, encode_shc_legacy
from gtdataloader.shc_types import SHC_SCHEMA, SHC_SNAPSHOT_SCHEMA, SHC_LEGACY_SCHEMA, block_indices
from gtdataloader.validation.gauss import load_arrays
from gtdataloader.validation.shc import validate_shc_arrays


def expected_values(a, time):
    parts = []
    for i in range(int(a["block_count"])):
        order = int(a[f"b{i}_parameters"][3])
        sites = a[f"b{i}_times"]
        coefficients = a[f"b{i}_spline_coefficients"]
        values = (
            coefficients[0]
            if order == 1 and len(sites) == 1
            else evaluate_spline(
                a[f"b{i}_knots"], coefficients, order, np.array([time], dtype="<f8")
            )[0]
        )
        parts.append(
            {**{k: a[f"b{i}_{k}"] for k in ["n", "m", "kind", "presence"]}, "coefficients": values}
        )
    result = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    order = np.lexsort((result["kind"], result["m"], result["n"]))
    return {k: v[order] for k, v in result.items()}


def validate_shc_snapshot(a):
    if set(a) != {
        "release",
        "component",
        "epoch_mjd",
        "n",
        "m",
        "kind",
        "coefficients",
        "presence",
    }:
        raise BundleError("SHC snapshot members mismatch")
    for key, dtype, shape in [
        ("release", "<i2", (2,)),
        ("component", "u1", ()),
        ("epoch_mjd", "<f8", ()),
    ]:
        if (
            a[key].dtype != np.dtype(dtype)
            or a[key].shape != shape
            or not np.all(np.isfinite(a[key]))
        ):
            raise BundleError("SHC snapshot scalar mismatch")
    if tuple(a["release"]) not in {(7, 18), (8, 5)} or int(a["component"]) not in {0, 1}:
        raise BundleError("SHC snapshot identity mismatch")
    nmin, nmax = (1, 20) if int(a["component"]) == 0 else (21, 185)
    n, m, k = block_indices(nmin, nmax)
    for key, dtype, expected in [
        ("n", "<i2", n),
        ("m", "<i2", m),
        ("kind", "u1", k),
        ("presence", "?", np.ones(len(n), dtype="?")),
    ]:
        if a[key].dtype != np.dtype(dtype) or not np.array_equal(a[key], expected):
            raise BundleError("SHC snapshot order/presence mismatch")
    if (
        a["coefficients"].dtype != np.dtype("<f8")
        or a["coefficients"].shape != (len(n),)
        or not np.all(np.isfinite(a["coefficients"]))
    ):
        raise BundleError("SHC snapshot coefficient mismatch")


def validate_chaos_links(manifest, payloads):
    schemas = {SHC_SCHEMA, SHC_SNAPSHOT_SCHEMA, SHC_LEGACY_SCHEMA}
    if not any(x["schema"] in schemas for x in manifest["files"]):
        return
    files = {x["path"]: x for x in manifest["files"]}
    if "canonical/chaos.npz" not in files or files["canonical/chaos.npz"]["schema"] != SHC_SCHEMA:
        raise BundleError("CHAOS requires canonical model")
    a = load_arrays(payloads["canonical/chaos.npz"])
    info = validate_shc_arrays(a)
    v, c = info["version"], info["component"]
    p = PROFILES[v, c]
    nmin, nmax = (1, 20) if c == "core" else (21, 185)
    expected_science = {
        **SCIENCE,
        "time_law": "bspline_order_6" if c == "core" else "constant",
        "source_degrees": {"min": nmin, "max": nmax},
        "exported_degrees": None,
    }
    if {**manifest["science"], "exported_degrees": None} != expected_science:
        raise BundleError("CHAOS science metadata mismatch")
    if manifest["model"] != {"name": "CHAOS", "body": "Earth", "component": c, "generation": v}:
        raise BundleError("CHAOS model metadata mismatch")
    if (
        manifest["versions"]["parser"] != "chaos-shc-text-v1"
        or manifest["versions"]["converter"] != "shc-bspline-v1"
    ):
        raise BundleError("Unknown CHAOS parser/converter profile")
    if manifest["references"] != {"publication": PUBLICATIONS[v], "license": LICENSES[v]}:
        raise BundleError("CHAOS source references mismatch")
    if manifest["coverage"] != {"requested": None, "actual": None}:
        raise BundleError("CHAOS uses explicit closed MJD validity, not driver half-open coverage")
    raw_name = f"raw/CHAOS-{v}_{c}.shc"
    if raw_name not in files or files[raw_name]["schema"] != "raw-bytes-v1":
        raise BundleError("Missing CHAOS raw source")
    raw = payloads[raw_name]
    if len(raw) != p["size"] or hashlib.sha256(raw).hexdigest() != p["sha256"]:
        raise BundleError("Exact CHAOS raw release SHA/size mismatch")
    lines = raw.decode("ascii").splitlines()
    numeric = " ".join(line for line in lines if not line.lstrip().startswith("#"))
    data = np.fromstring(numeric, sep=" ")
    cursor = 0
    for i in range(int(a["block_count"])):
        parameters = a[f"b{i}_parameters"]
        size = int(parameters[2])
        width = len(a[f"b{i}_n"])
        if not np.array_equal(data[cursor : cursor + 5], parameters):
            raise BundleError("CHAOS raw/canonical header mismatch")
        cursor += 5
        if not np.array_equal(data[cursor : cursor + size], a[f"b{i}_times"]):
            raise BundleError("CHAOS raw/canonical time mismatch")
        cursor += size
        end = cursor + width * (size + 2)
        rows = data[cursor:end].reshape(width, size + 2)
        cursor = end
        signed = np.where(a[f"b{i}_kind"] == 1, -a[f"b{i}_m"], a[f"b{i}_m"])
        if (
            not np.array_equal(rows[:, 0], a[f"b{i}_n"])
            or not np.array_equal(rows[:, 1], signed)
            or not np.array_equal(rows[:, 2:].T, a[f"b{i}_samples"])
        ):
            raise BundleError("CHAOS raw/canonical coefficients mismatch")
    if cursor != len(data):
        raise BundleError("Lost CHAOS source blocks")
    closed = (
        [
            float(max((a[f"b{i}_times"][0] - 2000) * 365.25 for i in range(int(a["block_count"])))),
            float(
                min((a[f"b{i}_times"][-1] - 2000) * 365.25 for i in range(int(a["block_count"])))
            ),
        ]
        if c == "core"
        else None
    )
    expected_coverage = {
        "version": v,
        "component": c,
        "degree_ranges": info["degree_ranges"],
        "validity_mjd2000_closed": closed,
    }
    if info["degree_ranges"] != [[nmin, nmax]]:
        raise BundleError("Exact CHAOS component degree mismatch")
    quality = manifest["quality"]
    if (
        len(quality) != 1
        or set(quality[0]) != {"source_records"}
        or len(quality[0]["source_records"]) != 1
    ):
        raise BundleError("CHAOS source record count mismatch")
    record = quality[0]["source_records"][0]
    if set(record) != {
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
        raise BundleError("CHAOS source record schema mismatch")
    if (
        record["path"] != raw_name
        or record["request_url"] != p["url"]
        or record["coverage"] != expected_coverage
        or record["sha256"] != p["sha256"]
        or record["size"] != p["size"]
        or record["version"] != f"chaos-{v}-{c}-shc-v1"
    ):
        raise BundleError("CHAOS source identity mismatch")
    if record["mode"] not in {"network", "validated_cache", "offline_replay", "local_import"}:
        raise BundleError("CHAOS source acquisition mode mismatch")
    if (record["mode"] == "local_import" and not record["final_url"].startswith("file:")) or (
        record["mode"] != "local_import" and record["final_url"] != p["url"]
    ):
        raise BundleError("CHAOS source final URL mismatch")
    origin = manifest["origin"]
    if (
        any(origin[k] != record[k] for k in ["request_url", "final_url", "retrieved_at"])
        or origin["release"] != f"CHAOS-{v}/{c}"
        or origin["mode"] not in {record["mode"], "offline_replay"}
    ):
        raise BundleError("CHAOS origin/source mismatch")
    prepare = [
        x
        for x in manifest["processing"]
        if isinstance(x, dict) and x.get("operation") == "prepare_chaos"
    ]
    if (
        len(prepare) != 1
        or prepare[0]["version"] != v
        or prepare[0]["component"] != c
        or prepare[0]["source_time_scale"] != "decimal_year_365.25_to_MJD2000"
        or prepare[0]["validity_mjd2000_closed"] != closed
        or prepare[0]["fit_atol_nt"] != 1e-5
        or prepare[0]["comments"] != [line for line in lines if line.lstrip().startswith("#")]
    ):
        raise BundleError("CHAOS preparation metadata mismatch")
    measured = []
    for i in range(int(a["block_count"])):
        times = (a[f"b{i}_times"] - 2000) * 365.25
        measured.append(
            float(
                np.max(
                    abs(
                        evaluate_spline(
                            a[f"b{i}_knots"],
                            a[f"b{i}_spline_coefficients"],
                            int(a[f"b{i}_parameters"][3]),
                            times,
                        )
                        - a[f"b{i}_samples"]
                    )
                )
            )
        )
    declared = prepare[0].get("max_snapshot_fit_error_nt")
    if (
        not isinstance(declared, list)
        or len(declared) != len(measured)
        or not np.allclose(declared, measured, rtol=0, atol=1e-9)
    ):
        raise BundleError("CHAOS reported fit residual mismatch")
    expected_paths = {raw_name, "canonical/chaos.npz"}
    exports = [
        x
        for x in manifest["processing"]
        if isinstance(x, dict) and x.get("operation") == "export_chaos"
    ]
    gt = [x for x in manifest["files"] if x["role"] == "gt"]
    if exports:
        e = exports[-1]
        target = e.get("target")
        at = e.get("at_mjd")
        if target not in {"canonical", "gt-legacy"}:
            raise BundleError("Unknown CHAOS export target")
        if at is None:
            if target != "canonical":
                raise BundleError("CHAOS legacy export needs an evaluated snapshot")
        else:
            if (
                type(at) not in {float, int}
                or not np.isfinite(at)
                or (closed is not None and not closed[0] <= at <= closed[1])
            ):
                raise BundleError("CHAOS snapshot outside closed coverage")
            if e.get("at_utc") is not None:
                stamp = datetime.fromisoformat(e["at_utc"].replace("Z", "+00:00"))
                if (
                    stamp.tzinfo is None
                    or stamp.utcoffset().total_seconds() != 0
                    or (stamp - datetime(2000, 1, 1, tzinfo=timezone.utc)).total_seconds() / 86400
                    != at
                ):
                    raise BundleError("CHAOS UTC/MJD mismatch")
            path = "canonical/snapshot.npz"
            if path not in files or files[path]["schema"] != SHC_SNAPSHOT_SCHEMA:
                raise BundleError("Missing CHAOS snapshot")
            snap = load_arrays(payloads[path])
            validate_shc_snapshot(snap)
            values = expected_values(a, at)
            if (
                not np.array_equal(snap["release"], a["release"])
                or int(snap["component"]) != int(a["component"])
                or float(snap["epoch_mjd"]) != at
                # Only float64 re-evaluation roundoff across BLAS implementations.
                # Scientific tolerances (1e-4 nT coefficients / 0.01 nT field) stay fixed.
                or not np.allclose(snap["coefficients"], values["coefficients"], rtol=0, atol=1e-9)
                or any(
                    not np.array_equal(snap[k], values[k]) for k in values if k != "coefficients"
                )
            ):
                raise BundleError("CHAOS snapshot/base mismatch")
            expected_paths.add(path)
            if target == "gt-legacy":
                path = f"gt/CHAOS-{v}_{c}-snapshot.npy"
                if (
                    path not in files
                    or files[path]["schema"] != SHC_LEGACY_SCHEMA
                    or payloads[path] != encode_shc_legacy(2000 + at / 365.25, full_vector(snap))
                ):
                    raise BundleError("CHAOS legacy bytes mismatch; pickle was not executed")
                expected_paths.add(path)
            if e.get("padded_degrees") != (
                {"min": 1, "max": 20} if c == "static" and target == "gt-legacy" else None
            ):
                raise BundleError("CHAOS padding declaration mismatch")
    if manifest["science"]["exported_degrees"] != ({"min": 1, "max": nmax} if gt else None):
        raise BundleError("CHAOS exported degree mismatch")
    if set(files) != expected_paths:
        raise BundleError("Unexpected CHAOS payload set")
