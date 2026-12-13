"""Exact-date CHAOS selections; explicit safe legacy export of evaluated snapshots."""

from copy import deepcopy
from pathlib import Path
import numpy as np
from gtdataloader import __version__
from gtdataloader.bundle_types import BundleFile
from gtdataloader.converters.igrf import npz_bytes
from gtdataloader.converters.shc import shc_coefficients_at
from gtdataloader.errors import RequestError, DriverDataError
from gtdataloader.services.bundles import create_bundle
from gtdataloader.shc_encoding import full_vector, encode_shc_legacy
from gtdataloader.shc_types import SHC_SCHEMA, SHC_SNAPSHOT_SCHEMA, SHC_LEGACY_SCHEMA
from gtdataloader.validation.bundle import (
    inspect as inspect_metadata,
    bounded_bytes,
    MAX_FILE_BYTES,
)
from gtdataloader.validation.gauss import load_arrays


def chaos_content(checked):
    items = [x for x in checked["metadata"]["files"] if x["schema"] == SHC_SCHEMA]
    return (
        load_arrays(bounded_bytes(Path(checked["bundle"]) / items[0]["path"], MAX_FILE_BYTES))
        if items
        else None
    )


def describe_chaos(bundle):
    checked = inspect_metadata(bundle)
    a = chaos_content(checked)
    if a is None:
        raise DriverDataError("Bundle is not a canonical CHAOS model")
    m = checked["metadata"]
    root = Path(checked["bundle"])
    v = m["model"]["generation"]
    c = m["model"]["component"]
    gt = next((x for x in m["files"] if x["schema"] == SHC_LEGACY_SCHEMA), None)
    snap = next((x for x in m["files"] if x["schema"] == SHC_SNAPSHOT_SCHEMA), None)
    return {
        **{k: v for k, v in checked.items() if k != "metadata"},
        "source": "chaos",
        "version": v,
        "component": c,
        "products": [
            {
                "model": f"CHAOS-{v}/{c}",
                "rows": (
                    1 if snap else sum(len(a[f"b{i}_times"]) for i in range(int(a["block_count"])))
                ),
                "coefficient_count": sum(len(a[f"b{i}_n"]) for i in range(int(a["block_count"]))),
                "canonical_file": str(root / (snap["path"] if snap else "canonical/chaos.npz")),
                "gt_input_file": str(root / gt["path"]) if gt else None,
            }
        ],
        "validity_mjd2000_closed": next(
            x["validity_mjd2000_closed"]
            for x in m["processing"]
            if x.get("operation") == "prepare_chaos"
        ),
        "limitations": m["gt_profile"]["limitations"],
        "source_records": m["quality"][0]["source_records"],
    }


def select_chaos_coefficients(bundle, at):
    checked = inspect_metadata(bundle)
    a = chaos_content(checked)
    if a is None:
        raise DriverDataError("Selection requires canonical CHAOS")
    values, time, stamp = shc_coefficients_at(a, at)
    exports = [
        x
        for x in checked["metadata"]["processing"]
        if isinstance(x, dict) and x.get("operation") == "export_chaos"
    ]
    if int(a["component"]) == 0 and exports and exports[-1]["at_mjd"] is not None:
        if time != exports[-1]["at_mjd"] or (
            stamp is not None
            and exports[-1].get("at_utc") is not None
            and stamp != exports[-1]["at_utc"]
        ):
            raise DriverDataError(
                "Core snapshot is valid only at its exact exported date; create a new export"
            )
    return {
        "model": "CHAOS-" + checked["metadata"]["model"]["generation"],
        "component": checked["metadata"]["model"]["component"],
        "mjd2000": time,
        "at_utc": stamp,
        **{k: v.tolist() for k, v in values.items()},
        "units": "nT",
        "normalization": "Schmidt semi-normalised",
        "reference_radius_km": 6371.2,
        "gt_certified": False,
    }


def export_chaos(bundle, output_dir, *, target="canonical", at=None):
    if target not in {"canonical", "gt-legacy"}:
        raise RequestError("CHAOS export target must be canonical or explicit gt-legacy")
    checked = inspect_metadata(bundle)
    a = chaos_content(checked)
    if a is None:
        raise DriverDataError("Export requires canonical CHAOS")
    root = Path(checked["bundle"])
    m = checked["metadata"]
    v = m["model"]["generation"]
    c = m["model"]["component"]
    if at is None and target == "gt-legacy":
        if c == "core":
            raise RequestError("CHAOS core spline requires --at; no implicit linear GT time series")
        at = float(a["b0_times"][0])
    metadata = deepcopy(
        {k: v for k, v in m.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    metadata["origin"].update(mode="offline_replay", reference_bundle=m["id"])
    metadata["versions"]["loader"] = __version__
    declarations = [
        BundleFile(x["path"], root / x["path"], x["role"], x["schema"])
        for x in m["files"]
        if x["schema"] in {"raw-bytes-v1", SHC_SCHEMA}
    ]
    time = stamp = None
    if at is not None:
        values, time, stamp = shc_coefficients_at(a, at)
        snap = {
            "release": a["release"],
            "component": a["component"],
            "epoch_mjd": np.array(time, dtype="<f8"),
            **values,
        }
        declarations.append(
            BundleFile("canonical/snapshot.npz", npz_bytes(snap), "canonical", SHC_SNAPSHOT_SCHEMA)
        )
        if target == "gt-legacy":
            name = f"gt/CHAOS-{v}_{c}-snapshot.npy"
            declarations.append(
                BundleFile(
                    name,
                    encode_shc_legacy(2000 + time / 365.25, full_vector(values)),
                    "gt",
                    SHC_LEGACY_SCHEMA,
                )
            )
    metadata["science"]["exported_degrees"] = (
        {"min": 1, "max": 20 if c == "core" else 185} if target == "gt-legacy" else None
    )
    metadata["gt_profile"]["profile"] = (
        "gtsimulation-0.4.1-single-epoch-gauss-snapshot-v1" if target == "gt-legacy" else None
    )
    if target == "gt-legacy":
        metadata["gt_profile"]["limitations"] += [
            "Explicit object NPY for a trusted legacy consumer; Loader never executes its pickle",
            "The old GT one-epoch reader does not enforce date; Loader enforces exact-date core selection",
        ]
    metadata["processing"].append(
        {
            "operation": "export_chaos",
            "target": target,
            "at_mjd": time,
            "at_utc": stamp,
            "source_manifest_sha256": checked["manifest_sha256"],
            "padded_degrees": (
                {"min": 1, "max": 20} if c == "static" and target == "gt-legacy" else None
            ),
        }
    )
    result = create_bundle(output_dir, declarations, metadata)
    return describe_chaos(result["bundle"])


def inspect_chaos(checked, rows):
    a = chaos_content(checked)
    if a is None:
        return checked
    description = describe_chaos(checked["bundle"])
    checked.update(
        {
            k: description[k]
            for k in ["source", "version", "component", "products", "validity_mjd2000_closed"]
        }
    )
    checked["blocks"] = [
        {
            "parameters": a[f"b{i}_parameters"].tolist(),
            "source_decimal_year_start": float(a[f"b{i}_times"][0]),
            "source_decimal_year_end": float(a[f"b{i}_times"][-1]),
            "coefficient_count": len(a[f"b{i}_n"]),
        }
        for i in range(int(a["block_count"]))
    ]
    checked["head"] = [
        {
            "n": int(a["b0_n"][i]),
            "m": int(a["b0_m"][i]),
            "kind": "h" if a["b0_kind"][i] else "g",
            "first_sample_nt": float(a["b0_samples"][0, i]),
        }
        for i in range(min(rows, len(a["b0_n"])))
    ]
    if any(x["schema"] == SHC_SNAPSHOT_SCHEMA for x in checked["metadata"]["files"]):
        snap = load_arrays(
            bounded_bytes(Path(checked["bundle"]) / "canonical/snapshot.npz", MAX_FILE_BYTES)
        )
        checked["snapshot"] = {
            "mjd2000": float(snap["epoch_mjd"]),
            "head": snap["coefficients"][:rows].tolist(),
        }
    return checked
