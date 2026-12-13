"""Full primary/induced MIO input. Never an ordinary Gauss snapshot."""

import numpy as np
from .gt_io import load_package, require

PROFILES = {
    1: ("DIFI-6", [60, 12, 0, 4, -2, 2, 9.69, 287.38, 110.0, 0.01485]),
    2: ("CM6 MIO", [60, 12, 0, 4, -2, 2, 9.92, 287.78, 110.0, 0.01485]),
}


def mio_identity(arrays, source_manifest):
    profile = int(arrays["profile"])
    require(profile in PROFILES, "Unsupported MIO release")
    return dict(
        family="mio",
        model=PROFILES[profile][0],
        component="primary_and_induced",
        version=6,
        body="Earth",
        radius_km=6371.2,
        normalization="Schmidt semi-normalised",
        frame=source_manifest["science"]["coordinates"],
    )


def checked_mio(package):
    a = package.arrays
    require(
        set(a) == {"profile", "header", "n", "m", "p", "s", "qs", "gh"},
        "Incomplete full MIO payload",
    )
    require(
        a["profile"].shape == ()
        and a["profile"].dtype == np.dtype("<i2")
        and int(a["profile"]) in PROFILES,
        "Invalid MIO profile",
    )
    name, header = PROFILES[int(a["profile"])]
    require(
        a["header"].dtype == np.dtype("<f8") and np.array_equal(a["header"], header),
        "MIO release header mismatch",
    )
    nm = np.array(
        [
            (n, m)
            for n in range(1, 61)
            for m in [0, *[v for k in range(1, min(n, 12) + 1) for v in (k, -k)]]
        ],
        dtype="<i2",
    )
    for key, expected in [
        ("n", nm[:, 0]),
        ("m", nm[:, 1]),
        ("p", np.arange(5, dtype="<i2")),
        ("s", np.arange(-2, 3, dtype="<i2")),
    ]:
        require(
            a[key].dtype == expected.dtype and np.array_equal(a[key], expected),
            "Invalid MIO Fourier/spatial order",
        )
    for key in ["qs", "gh"]:
        require(
            a[key].dtype == np.dtype("<f8")
            and a[key].shape == (1368, 5, 5, 2)
            and np.isfinite(a[key]).all(),
            "Invalid full MIO tensor",
        )
    require(
        package.manifest["identity"] == mio_identity(a, package.source_manifest),
        "MIO identity mismatch",
    )
    require(
        package.manifest["payload"]["schema"] == "ionosphere-mio-v1", "Wrong MIO payload schema"
    )
    require(
        package.manifest["time"] == dict(kind="mio-fourier", at_utc=None, epoch=None),
        "MIO is a two-dimensional periodic law",
    )
    candidates = [
        x
        for x in package.source_manifest["files"]
        if x["role"] == "canonical" and x["schema"] == "ionosphere-mio-v1"
    ]
    require(
        len(candidates) == 1
        and package.bodies["input.npz"] == package.bodies["source/" + candidates[0]["path"]],
        "MIO payload differs from original full canonical source",
    )
    for v in a.values():
        v.setflags(write=False)
    return package


def load_mio(filename):
    return checked_mio(load_package(filename, family="mio"))
