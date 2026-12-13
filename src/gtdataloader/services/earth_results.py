"""Exact snapshots and explicit GT export for six independently pinned products."""

from copy import deepcopy
from pathlib import Path
from gtdataloader import __version__
from gtdataloader.bundle_types import BundleFile
from gtdataloader.earth_profiles import (
    PROFILES,
    EARTH_SCHEMA,
    EARTH_SNAPSHOT,
    EARTH_LEGACY,
    science,
)
from gtdataloader.converters.earth import coefficients_at
from gtdataloader.converters.igrf import npz_bytes
from gtdataloader.errors import DriverDataError, RequestError
from gtdataloader.services.bundles import create_bundle
from gtdataloader.shc_encoding import encode_shc_legacy, full_vector
from gtdataloader.validation.bundle import (
    inspect as inspect_metadata,
    bounded_bytes,
    MAX_FILE_BYTES,
)
from gtdataloader.validation.gauss import load_arrays


def earth_content(checked):
    item = next((x for x in checked["metadata"]["files"] if x["schema"] == EARTH_SCHEMA), None)
    return (
        load_arrays(bounded_bytes(Path(checked["bundle"]) / item["path"], MAX_FILE_BYTES))
        if item
        else None
    )


def describe_earth(bundle):
    checked = inspect_metadata(bundle)
    a = earth_content(checked)
    if a is None:
        raise DriverDataError("Expected canonical Earth model")
    p = PROFILES[int(a["profile"])]
    m = checked["metadata"]
    root = Path(checked["bundle"])
    snap = next((x for x in m["files"] if x["schema"] == EARTH_SNAPSHOT), None)
    gt = next((x for x in m["files"] if x["schema"] == EARTH_LEGACY), None)
    return {
        **{k: v for k, v in checked.items() if k != "metadata"},
        "source": p["source"],
        "version": p["version"],
        "component": p["component"],
        "profile": p["id"],
        "products": [
            dict(
                model=f"{p['model']}-{p['version']}/{p['component']}",
                rows=1 if snap else len(a["source_times"]),
                coefficient_count=len(a["n"]),
                canonical_file=str(root / (snap["path"] if snap else "canonical/earth.npz")),
                gt_input_file=str(root / gt["path"]) if gt else None,
            )
        ],
        "validity_source_year_closed": p["closed"],
        "source_time_scale": p["time"],
        "limitations": m["gt_profile"]["limitations"],
        "source_records": m["quality"][0]["source_records"],
    }


def select_earth_coefficients(bundle, at):
    checked = inspect_metadata(bundle)
    a = earth_content(checked)
    if a is None:
        raise DriverDataError("Expected canonical Earth model")
    p = PROFILES[int(a["profile"])]
    snap, year, stamp = coefficients_at(a, p, at)
    exports = [x for x in checked["metadata"]["processing"] if x.get("operation") == "export_earth"]
    if (
        p["closed"] is not None
        and exports
        and exports[-1]["at_source_year"] is not None
        and (
            year != exports[-1]["at_source_year"]
            or stamp is not None
            and exports[-1]["at_utc"] is not None
            and stamp != exports[-1]["at_utc"]
        )
    ):
        raise DriverDataError(
            "Snapshot is valid only at its exact exported time; create a new export"
        )
    return dict(
        model=p["model"],
        version=p["version"],
        component=p["component"],
        source_decimal_year=year,
        at_utc=stamp,
        **{k: snap[k].tolist() for k in ["n", "m", "kind", "presence", "coefficients"]},
        units="nT",
        normalization="Schmidt semi-normalised",
        reference_radius_km=6371.2,
        gt_certified=False,
    )


def export_earth(bundle, output_dir, *, target="canonical", at=None):
    if target not in {"canonical", "gt-legacy"}:
        raise RequestError("Earth target must be canonical or explicit gt-legacy")
    checked = inspect_metadata(bundle)
    a = earth_content(checked)
    if a is None:
        raise DriverDataError("Expected canonical Earth model")
    p = PROFILES[int(a["profile"])]
    m = checked["metadata"]
    root = Path(checked["bundle"])
    if target == "gt-legacy" and at is None:
        if p["closed"] is not None:
            raise RequestError(
                "Time-dependent Earth export requires explicit --at source decimal year"
            )
        at = float(a["source_times"][0])
    metadata = deepcopy(
        {k: v for k, v in m.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    metadata["origin"].update(mode="offline_replay", reference_bundle=m["id"])
    metadata["versions"]["loader"] = __version__
    files = [
        BundleFile(x["path"], root / x["path"], x["role"], x["schema"])
        for x in m["files"]
        if x["schema"] in {EARTH_SCHEMA, "raw-bytes-v1"}
    ]
    year = stamp = None
    if at is not None:
        snap, year, stamp = coefficients_at(a, p, at)
        files.append(
            BundleFile("canonical/snapshot.npz", npz_bytes(snap), "canonical", EARTH_SNAPSHOT)
        )
        if target == "gt-legacy":
            files.append(
                BundleFile(
                    f"gt/earth-{p['id']}-snapshot.npy",
                    encode_shc_legacy(year, full_vector(snap)),
                    "gt",
                    EARTH_LEGACY,
                )
            )
    metadata["science"] = science(p, target == "gt-legacy")
    metadata["gt_profile"]["profile"] = (
        "gtsimulation-0.4.1-single-epoch-gauss-snapshot-v1" if target == "gt-legacy" else None
    )
    metadata["processing"].append(
        dict(
            operation="export_earth",
            target=target,
            at_source_year=year,
            at_utc=stamp,
            source_manifest_sha256=checked["manifest_sha256"],
            padded_degrees=(
                [1, p["selected"][0] - 1]
                if target == "gt-legacy" and p["selected"][0] > 1
                else None
            ),
        )
    )
    result = create_bundle(output_dir, files, metadata)
    return describe_earth(result["bundle"])


def inspect_earth(checked, rows):
    a = earth_content(checked)
    if a is None:
        return checked
    p = PROFILES[int(a["profile"])]
    description = describe_earth(checked["bundle"])
    checked.update(
        {
            k: description[k]
            for k in [
                "source",
                "version",
                "component",
                "profile",
                "products",
                "validity_source_year_closed",
                "source_time_scale",
            ]
        }
    )
    checked["head"] = [
        dict(
            n=int(a["n"][i]),
            m=int(a["m"][i]),
            kind="h" if a["kind"][i] else "g",
            first_spline_coefficient_nt=float(a["coefficients"][0, i]),
        )
        for i in range(min(rows, len(a["n"])))
    ]
    return checked
