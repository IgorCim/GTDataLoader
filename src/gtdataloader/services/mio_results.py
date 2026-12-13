"""Full MIO inspection and canonical replay; explicitly refuse ordinary GT export."""

from copy import deepcopy
from pathlib import Path
from gtdataloader import __version__
from gtdataloader.bundle_types import BundleFile
from gtdataloader.mio_profiles import PROFILES, MIO_SCHEMA
from gtdataloader.mio_math import phase_coefficients
from gtdataloader.errors import DriverDataError, RequestError
from gtdataloader.services.bundles import create_bundle
from gtdataloader.validation.bundle import (
    inspect as inspect_metadata,
    bounded_bytes,
    MAX_FILE_BYTES,
)
from gtdataloader.validation.gauss import load_arrays


def mio_content(checked):
    item = next((x for x in checked["metadata"]["files"] if x["schema"] == MIO_SCHEMA), None)
    return (
        load_arrays(bounded_bytes(Path(checked["bundle"]) / item["path"], MAX_FILE_BYTES))
        if item
        else None
    )


def describe_mio(bundle):
    checked = inspect_metadata(bundle)
    a = mio_content(checked)
    if a is None:
        raise DriverDataError("Expected canonical MIO product")
    p = PROFILES[int(a["profile"])]
    m = checked["metadata"]
    root = Path(checked["bundle"])
    return {
        **{k: v for k, v in checked.items() if k != "metadata"},
        "source": p["source"],
        "model": p["model"],
        "model_version": "6",
        "status": "raw_canonical_only",
        "products": [
            dict(
                model=p["name"],
                spatial_coefficients=1368,
                fourier_pairs=25,
                component_count=2,
                total_values=136800,
                canonical_file=str(root / "canonical/mio.npz"),
                gt_input_file=None,
            )
        ],
        "limitations": m["gt_profile"]["limitations"],
        "source_records": m["quality"][0]["source_records"],
    }


def inspect_mio(checked, rows):
    d = describe_mio(checked["bundle"])
    checked.update(
        {
            k: d[k]
            for k in [
                "source",
                "model",
                "model_version",
                "status",
                "products",
                "limitations",
                "source_records",
            ]
        }
    )
    a = mio_content(checked)
    checked["head"] = [
        dict(
            n=int(a["n"][i]),
            signed_m=int(a["m"][i]),
            primary_below_sheet=a["qs"][i].tolist(),
            induced=a["gh"][i].tolist(),
        )
        for i in range(min(rows, 1368))
    ]
    return checked


def export_mio(bundle, output_dir, *, target="canonical", at=None):
    if target != "canonical" or at is not None:
        raise RequestError(
            "MIO is raw/canonical only: no validated GT MIO consumer; ordinary gh/gt/gt-legacy/date snapshot export is forbidden"
        )
    checked = inspect_metadata(bundle)
    if mio_content(checked) is None:
        raise DriverDataError("Expected canonical MIO product")
    m = checked["metadata"]
    root = Path(checked["bundle"])
    meta = deepcopy(
        {k: v for k, v in m.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    meta["origin"].update(mode="offline_replay", reference_bundle=m["id"])
    meta["versions"]["loader"] = __version__
    meta["processing"].append(
        dict(
            operation="export_mio",
            target="canonical",
            profile=int(mio_content(checked)["profile"]),
            source_manifest_sha256=checked["manifest_sha256"],
        )
    )
    result = create_bundle(
        output_dir,
        [BundleFile(x["path"], root / x["path"], x["role"], x["schema"]) for x in m["files"]],
        meta,
    )
    return describe_mio(result["bundle"])


def select_mio_coefficients(bundle, *, season, mut, f107, component, region):
    """Diagnostic in the source dipole frame; all phases/solar flux must be explicit."""
    checked = inspect_metadata(bundle)
    a = mio_content(checked)
    if a is None:
        raise DriverDataError("Expected canonical MIO product")
    values = phase_coefficients(
        a, season=season, mut=mut, f107=f107, component=component, region=region
    )
    return dict(
        model=PROFILES[int(a["profile"])]["name"],
        n=a["n"].tolist(),
        signed_m=a["m"].tolist(),
        coefficients=values.tolist(),
        units="nT",
        component=component,
        region=region,
        is_internal=component == "induced" or region == "above",
        season=season,
        mut_hours=mut,
        f107_sfu=f107,
        status="diagnostic_coefficients_only",
        gt_certified=False,
    )
