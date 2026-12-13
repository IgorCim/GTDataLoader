"""Verified IGRF previews, time-bound selections and explicit legacy exports."""

from copy import deepcopy
import numpy as np
from pathlib import Path

from gtdataloader import __version__
from gtdataloader.bundle_types import BundleFile
from gtdataloader.converters.igrf import coefficients_at, npz_bytes
from gtdataloader.errors import DriverDataError, RequestError
from gtdataloader.gauss_encoding import encode_gauss_legacy
from gtdataloader.gauss_types import IGRF_SCHEMA, SNAPSHOT_SCHEMA, LEGACY_GAUSS_SCHEMA
from gtdataloader.services.bundles import create_bundle
from gtdataloader.validation.bundle import (
    inspect as inspect_metadata,
    bounded_bytes,
    MAX_FILE_BYTES,
)
from gtdataloader.validation.gauss import load_arrays


def igrf_content(checked):
    items = [x for x in checked["metadata"]["files"] if x["schema"] == IGRF_SCHEMA]
    if not items:
        return None
    return load_arrays(bounded_bytes(Path(checked["bundle"]) / items[0]["path"], MAX_FILE_BYTES))


def describe_igrf(bundle):
    checked = inspect_metadata(bundle)
    a = igrf_content(checked)
    if a is None:
        raise DriverDataError("Bundle is not a canonical IGRF model")
    manifest = checked["metadata"]
    root = Path(checked["bundle"])
    gt = next((x for x in manifest["files"] if x["schema"] == LEGACY_GAUSS_SCHEMA), None)
    snapshot = next((x for x in manifest["files"] if x["schema"] == SNAPSHOT_SCHEMA), None)
    return {
        **{k: v for k, v in checked.items() if k != "metadata"},
        "source": "igrf",
        "products": [
            {
                "model": f"IGRF-{int(a['generation'])}",
                "rows": 1 if snapshot else len(a["epochs"]),
                "coefficient_count": 195,
                "canonical_file": str(
                    root / (snapshot["path"] if snapshot else "canonical/igrf.npz")
                ),
                "gt_input_file": str(root / gt["path"]) if gt else None,
            }
        ],
        "validity_decimal_year_closed": [1900.0, float(a["sv_interval"][1])],
        "limitations": manifest["gt_profile"]["limitations"],
        "source_records": manifest["quality"][0]["source_records"],
    }


def select_coefficients(bundle, at):
    checked = inspect_metadata(bundle)
    a = igrf_content(checked)
    if a is None:
        raise DriverDataError("Coefficient selection requires canonical IGRF")
    values = coefficients_at(a, at)
    exports = [
        p
        for p in checked["metadata"]["processing"]
        if isinstance(p, dict) and p.get("operation") == "export_igrf"
    ]
    if (
        exports
        and exports[-1]["at_decimal_year"] is not None
        and (
            values["decimal_year"] != exports[-1]["at_decimal_year"]
            or (
                values["at_utc"] is not None
                and exports[-1].get("at_utc") is not None
                and values["at_utc"] != exports[-1]["at_utc"]
            )
        )
    ):
        raise DriverDataError(
            "Snapshot is valid only at its exact exported date; create a new export for another date"
        )
    return {
        "model": f"IGRF-{values['generation']}",
        "decimal_year": values["decimal_year"],
        "at_utc": values["at_utc"],
        "n": a["n"].tolist(),
        "m": a["m"].tolist(),
        "kind": a["kind"].tolist(),
        "coefficients": values["coefficients"].tolist(),
        "presence": values["presence"].tolist(),
        "units": "nT",
        "normalization": "Schmidt semi-normalised",
        "reference_radius_km": 6371.2,
        "gt_certified": False,
    }


def export_igrf(bundle, output_dir, *, target="canonical", at=None):
    if target not in {"canonical", "gt-legacy"}:
        raise RequestError("IGRF export target must be canonical or explicit gt-legacy")
    checked = inspect_metadata(bundle)
    a = igrf_content(checked)
    if a is None:
        raise DriverDataError("Export requires a canonical IGRF model")
    root = Path(checked["bundle"])
    manifest = checked["metadata"]
    snapshot = coefficients_at(a, at) if at is not None else None
    metadata = deepcopy(
        {k: v for k, v in manifest.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    metadata["origin"].update(mode="offline_replay", reference_bundle=manifest["id"])
    metadata["versions"]["loader"] = __version__
    metadata["processing"].append(
        {
            "operation": "export_igrf",
            "target": target,
            "at_decimal_year": snapshot["decimal_year"] if snapshot else None,
            "at_utc": snapshot["at_utc"] if snapshot else None,
            "source_manifest_sha256": checked["manifest_sha256"],
            "encoding": "fixed-numpy-object-npy-v1" if target == "gt-legacy" else "numeric-npz-v1",
            "sv_representation": (
                "computed_endpoint_coefficients" if snapshot is None else "evaluated_exact_date"
            ),
        }
    )
    declarations = [
        BundleFile(x["path"], root / x["path"], x["role"], x["schema"])
        for x in manifest["files"]
        if x["schema"] in {"raw-bytes-v1", IGRF_SCHEMA}
    ]
    if snapshot:
        arrays = {
            "generation": a["generation"],
            "epoch": np.array(snapshot["decimal_year"], dtype="<f8"),
            **{k: a[k] for k in ["n", "m", "kind"]},
            "coefficients": snapshot["coefficients"],
            "presence": snapshot["presence"],
        }
        declarations.append(
            BundleFile("canonical/snapshot.npz", npz_bytes(arrays), "canonical", SNAPSHOT_SCHEMA)
        )
        years = np.array([snapshot["decimal_year"]], dtype="<f8")
        gh = snapshot["coefficients"][None, :]
        limitation = "Single-date snapshot: GT legacy reader itself does not enforce its date; Loader selection does. Do not reuse for another date"
        if limitation not in metadata["gt_profile"]["limitations"]:
            metadata["gt_profile"]["limitations"].append(limitation)
    else:
        years = np.append(a["epochs"], a["sv_interval"][1])
        gh = np.vstack(
            [a["coefficients"], coefficients_at(a, float(a["sv_interval"][1]))["coefficients"]]
        )
    if target == "gt-legacy":
        metadata["science"]["exported_degrees"] = {"min": 1, "max": 13}
        metadata["gt_profile"]["profile"] = "gtsimulation-0.4.1-gauss-years-g-h-gh-endpoint-v1"
        limitation = "GT 0.4.1 full-series reader discards sub-day time; use an exact-date snapshot for sub-day inputs"
        if limitation not in metadata["gt_profile"]["limitations"]:
            metadata["gt_profile"]["limitations"].append(limitation)
        filename = (
            f"gt/igrf{int(a['generation'])}" + ("-snapshot" if snapshot else "coeffs") + ".npy"
        )
        body = encode_gauss_legacy(years, gh, a["n"], a["m"], a["kind"])
        declarations.append(BundleFile(filename, body, "gt", LEGACY_GAUSS_SCHEMA))
        limitation = "Explicit legacy object NPY: only GT consumers opting into pickle should open this trusted generated export; Loader never unpickles it"
        if limitation not in metadata["gt_profile"]["limitations"]:
            metadata["gt_profile"]["limitations"].append(limitation)
    else:
        metadata["science"]["exported_degrees"] = None
        metadata["gt_profile"]["profile"] = None
    result = create_bundle(output_dir, declarations, metadata)
    return describe_igrf(result["bundle"])


def inspect_igrf(checked, rows):
    a = igrf_content(checked)
    if a is None:
        return checked
    checked["products"] = describe_igrf(checked["bundle"])["products"]
    checked["validity_decimal_year_closed"] = [1900.0, float(a["sv_interval"][1])]
    checked["head"] = [
        {
            "n": int(a["n"][i]),
            "m": int(a["m"][i]),
            "kind": "h" if a["kind"][i] else "g",
            "epoch": float(a["epochs"][-1]),
            "coefficient_nt": float(a["coefficients"][-1, i]),
            "sv_nt_per_year": float(a["sv"][i]),
            "sv_present": bool(a["sv_presence"][i]),
        }
        for i in range(min(rows, 195))
    ]
    snapshot = next(
        (x for x in checked["metadata"]["files"] if x["schema"] == SNAPSHOT_SCHEMA), None
    )
    if snapshot:
        s = load_arrays(bounded_bytes(Path(checked["bundle"]) / snapshot["path"], MAX_FILE_BYTES))
        checked["snapshot"] = {
            "decimal_year": float(s["epoch"]),
            "head": [float(v) for v in s["coefficients"][:rows]],
        }
    return checked
