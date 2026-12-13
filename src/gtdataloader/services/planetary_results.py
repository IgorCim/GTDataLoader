"""Static resolved coefficient selection and explicit outbound GT serialization."""

from copy import deepcopy
from pathlib import Path
from gtdataloader import __version__
from gtdataloader.bundle_types import BundleFile
from gtdataloader.planetary_profiles import PROFILES, PLANETARY_SCHEMA, PLANETARY_LEGACY, science
from gtdataloader.errors import DriverDataError, RequestError
from gtdataloader.services.bundles import create_bundle
from gtdataloader.shc_encoding import encode_shc_legacy
from gtdataloader.validation.bundle import (
    inspect as inspect_metadata,
    bounded_bytes,
    MAX_FILE_BYTES,
)
from gtdataloader.validation.gauss import load_arrays


def planetary_content(checked):
    item = next((x for x in checked["metadata"]["files"] if x["schema"] == PLANETARY_SCHEMA), None)
    return (
        load_arrays(bounded_bytes(Path(checked["bundle"]) / item["path"], MAX_FILE_BYTES))
        if item
        else None
    )


def describe_planetary(bundle):
    checked = inspect_metadata(bundle)
    a = planetary_content(checked)
    if a is None:
        raise DriverDataError("Expected canonical planetary model")
    p = PROFILES[int(a["profile"])]
    m = checked["metadata"]
    root = Path(checked["bundle"])
    gt = next((x for x in m["files"] if x["schema"] == PLANETARY_LEGACY), None)
    return {
        **{k: v for k, v in checked.items() if k != "metadata"},
        "source": "planetary",
        "model": p["model"],
        "body": p["body"],
        "profile": p["id"],
        "source_degree": p["source_degree"],
        "gt_degree": p["gt_degree"],
        "reference_radius_km": p["reference_radius_km"],
        "source_origin": p["origin"],
        "products": [
            dict(
                model=p["name"],
                rows=1,
                coefficient_count=len(a["coefficients"]),
                source_coefficient_count=len(a["source_values"]),
                canonical_file=str(root / "canonical/planetary.npz"),
                gt_input_file=str(root / gt["path"]) if gt else None,
            )
        ],
        "limitations": m["gt_profile"]["limitations"],
        "source_records": m["quality"][0]["source_records"],
    }


def select_planetary_coefficients(bundle, at):
    if at is not None:
        raise RequestError(
            "Planetary models are static; --at would imply an unsupported epoch/validity claim"
        )
    checked = inspect_metadata(bundle)
    a = planetary_content(checked)
    if a is None:
        raise DriverDataError("Expected canonical planetary model")
    p = PROFILES[int(a["profile"])]
    return dict(
        model=p["name"],
        body=p["body"],
        component="internal",
        at_utc=None,
        **{k: a[k].tolist() for k in ["n", "m", "kind", "presence", "coefficients"]},
        source_degree=p["source_degree"],
        selected_degree=p["gt_degree"],
        units="nT",
        normalization=science(p)["normalization"],
        reference_radius_km=p["reference_radius_km"],
        coordinates=p["frame"],
        gt_certified=False,
    )


def export_planetary(bundle, output_dir, *, target="canonical", at=None):
    if target not in {"canonical", "gt-legacy"} or at is not None:
        raise RequestError(
            "Planetary export requires canonical or explicit gt-legacy, without --at; static coefficients only"
        )
    checked = inspect_metadata(bundle)
    a = planetary_content(checked)
    if a is None:
        raise DriverDataError("Expected canonical planetary model")
    p = PROFILES[int(a["profile"])]
    m = checked["metadata"]
    root = Path(checked["bundle"])
    meta = deepcopy(
        {k: v for k, v in m.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    meta["origin"].update(mode="offline_replay", reference_bundle=m["id"])
    meta["versions"]["loader"] = __version__
    files = [
        BundleFile(x["path"], root / x["path"], x["role"], x["schema"])
        for x in m["files"]
        if x["schema"] in {PLANETARY_SCHEMA, "raw-bytes-v1"}
    ]
    if target == "gt-legacy":
        files.append(
            BundleFile(
                f"gt/{p['model']}-internal.npy",
                encode_shc_legacy(p["gt_epoch_label"], a["coefficients"]),
                "gt",
                PLANETARY_LEGACY,
            )
        )
    meta["science"] = science(p, target == "gt-legacy")
    meta["gt_profile"]["profile"] = (
        "gtsimulation-0.4.1-planetary-static-resolved-v1" if target == "gt-legacy" else None
    )
    meta["processing"].append(
        dict(
            operation="export_planetary",
            target=target,
            profile=p["id"],
            source_manifest_sha256=checked["manifest_sha256"],
            gt_epoch_label=p["gt_epoch_label"] if target == "gt-legacy" else None,
            truncated_degrees=(
                [p["gt_degree"] + 1, p["source_degree"]]
                if target == "gt-legacy" and p["source_degree"] > p["gt_degree"]
                else None
            ),
        )
    )
    result = create_bundle(output_dir, files, meta)
    return describe_planetary(result["bundle"])


def inspect_planetary(checked, rows):
    a = planetary_content(checked)
    if a is None:
        return checked
    description = describe_planetary(checked["bundle"])
    checked.update(
        {
            k: description[k]
            for k in [
                "source",
                "model",
                "body",
                "profile",
                "source_degree",
                "gt_degree",
                "reference_radius_km",
                "source_origin",
                "products",
            ]
        }
    )
    checked["head"] = [
        dict(
            n=int(a["n"][i]),
            m=int(a["m"][i]),
            kind="h" if a["kind"][i] else "g",
            coefficient_nt=float(a["coefficients"][i]),
        )
        for i in range(min(rows, len(a["n"])))
    ]
    return checked
