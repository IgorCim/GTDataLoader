"""Inspect a fixed realization or explicitly export its numeric MAT consumer file."""

from pathlib import Path
from copy import deepcopy
from gtdataloader import __version__
from gtdataloader.bundle_types import BundleFile
from gtdataloader.jf12_profiles import JF12_SCHEMA, JF12_MAT, ALGORITHM, parameters
from gtdataloader.jf12_encoding import encode_jf12_mat, require_mat
from gtdataloader.errors import RequestError, DriverDataError
from gtdataloader.services.bundles import create_bundle
from gtdataloader.validation.bundle import (
    inspect as inspect_metadata,
    bounded_bytes,
    MAX_FILE_BYTES,
)
from gtdataloader.validation.gauss import load_arrays


def jf12_content(checked):
    x = next((x for x in checked["metadata"]["files"] if x["schema"] == JF12_SCHEMA), None)
    return (
        load_arrays(bounded_bytes(Path(checked["bundle"]) / x["path"], MAX_FILE_BYTES))
        if x
        else None
    )


def describe_jf12(bundle):
    c = inspect_metadata(bundle)
    a = jf12_content(c)
    if a is None:
        raise DriverDataError("Expected a canonical JF12 unit grid")
    root = Path(c["bundle"])
    m = c["metadata"]
    target = next((x for x in m["files"] if x["schema"] == JF12_MAT), None)
    return {
        **{k: v for k, v in c.items() if k != "metadata"},
        "source": "generated",
        "model": "jf12",
        "algorithm": ALGORITHM,
        "parameters": parameters(a),
        "statistics": m["quality"][0]["statistics"],
        "products": [
            dict(
                model="JF12mod",
                shape=list(a["Gx"].shape),
                dtype="float32",
                normalization="unit_vector_rms",
                canonical_file=str(root / "canonical/jf12.npz"),
                gt_input_file=str(root / target["path"]) if target else None,
            )
        ],
        "limitations": m["gt_profile"]["limitations"],
    }


def inspect_jf12(c, rows):
    d = describe_jf12(c["bundle"])
    c.update(
        {
            k: d[k]
            for k in [
                "source",
                "model",
                "algorithm",
                "parameters",
                "statistics",
                "products",
                "limitations",
            ]
        }
    )
    a = jf12_content(c)
    n = int(a["grid"])
    c["head"] = [
        dict(
            index=[i // (n * n), (i // n) % n, i % n],
            Gx=float(a["Gx"].flat[i]),
            Gy=float(a["Gy"].flat[i]),
            Gz=float(a["Gz"].flat[i]),
        )
        for i in range(min(rows, n**3))
    ]
    return c


def export_jf12(bundle, output_dir, *, target="canonical", at=None):
    if target not in {"canonical", "gt", "gt-mat"} or at is not None:
        raise RequestError(
            "JF12 exports canonical or explicit gt-mat; no Gauss snapshot or gt-legacy NPY"
        )
    target = "gt-mat" if target == "gt" else target
    if target == "gt-mat":
        require_mat()  # Missing extra must fail before any output is created.
    c = inspect_metadata(bundle)
    a = jf12_content(c)
    if a is None:
        raise DriverDataError("Expected a canonical JF12 unit grid")
    m = c["metadata"]
    root = Path(c["bundle"])
    meta = deepcopy(
        {k: v for k, v in m.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    meta["origin"].update(mode="offline_replay", reference_bundle=m["id"])
    meta["versions"]["loader"] = __version__
    files = [
        BundleFile(x["path"], root / x["path"], x["role"], x["schema"])
        for x in m["files"]
        if x["schema"] in {JF12_SCHEMA, "raw-bytes-v1"}
    ]
    if target == "gt-mat":
        files.append(BundleFile("gt/jf12-turbulence.mat", encode_jf12_mat(a), "gt", JF12_MAT))
    meta["gt_profile"]["profile"] = "gtsimulation-0.4.1-jf12-mat-v1" if target == "gt-mat" else None
    meta["processing"].append(
        dict(operation="export_jf12", target=target, source_manifest_sha256=c["manifest_sha256"])
    )
    return describe_jf12(create_bundle(output_dir, files, meta)["bundle"])
