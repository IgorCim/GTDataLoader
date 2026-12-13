"""Manifest-bound, dimensionless unit-vector-RMS JF12 realization."""

import numpy as np
from .gt_io import load_package, require


def jf12_identity(source_manifest):
    return dict(
        family="jf12",
        model="JF12mod",
        component="turbulence",
        version=12,
        body="Galaxy",
        radius_km=None,
        normalization="unit vector RMS; no magnetic amplitude applied",
        frame=source_manifest["science"]["coordinates"],
    )


def checked_jf12(package):
    require(
        package.manifest["identity"] == jf12_identity(package.source_manifest),
        "JF12 identity mismatch",
    )
    require(
        package.manifest["payload"]["schema"] == "jf12-unit-grid-v1", "Wrong JF12 payload schema"
    )
    require(
        package.manifest["time"] == dict(kind="static", at_utc=None, epoch=None),
        "JF12 realization is static",
    )
    rows = [
        x
        for x in package.source_manifest["files"]
        if x["role"] == "canonical" and x["schema"] == "jf12-unit-grid-v1"
    ]
    require(
        len(rows) == 1
        and package.bodies["input.npz"] == package.bodies["source/" + rows[0]["path"]],
        "JF12 grid differs from source realization",
    )
    a = package.arrays
    require(
        set(a)
        == {
            "Gx",
            "Gy",
            "Gz",
            "algorithm",
            "numpy_version",
            "seed",
            "grid",
            "box_size",
            "l_min",
            "l_max",
            "spectral_index",
        },
        "Incomplete JF12 grid",
    )
    for k, t in [
        ("algorithm", "u1"),
        ("seed", "<u4"),
        ("grid", "<u2"),
        ("box_size", "<f8"),
        ("l_min", "<f8"),
        ("l_max", "<f8"),
        ("spectral_index", "<f8"),
    ]:
        require(
            a[k].dtype == np.dtype(t) and a[k].shape == () and np.isfinite(a[k]).all(),
            "Invalid JF12 scalar: " + k,
        )
    n = int(a["grid"])
    box = float(a["box_size"])
    low = float(a["l_min"])
    high = float(a["l_max"])
    require(
        int(a["algorithm"]) == 1 and 4 <= n <= 128 and not n & (n - 1),
        "Unknown algorithm or unsupported grid",
    )
    # The source records the positive 1D shell exponent s; its Fourier variance
    # exponent is -(s+2). Preserve the stage9 generation contract exactly.
    require(
        box > 0
        and box / n > 0
        and 2 / n <= low / box <= high / box <= 1
        and 0 < float(a["spectral_index"]) < 4,
        "Invalid JF12 spectrum/length parameters",
    )
    require(
        a["numpy_version"].dtype == np.dtype("<u2") and a["numpy_version"].shape == (3,),
        "Invalid generation version",
    )
    energy = 0.0
    for k in ["Gx", "Gy", "Gz"]:
        v = a[k]
        require(
            v.dtype == np.dtype("<f4") and v.shape == (n, n, n) and np.isfinite(v).all(),
            "Invalid JF12 vector cube",
        )
        energy += np.mean(v.astype("f8") ** 2)
        require(abs(float(np.mean(v, dtype="f8"))) <= 2e-7, "Nonzero grid mean")
    require(abs(np.sqrt(energy) - 1) <= 5e-7, "JF12 shared vector RMS is not one")
    for v in a.values():
        v.setflags(write=False)
    return package


def load_jf12(filename):
    return checked_jf12(load_package(filename, family="jf12"))
