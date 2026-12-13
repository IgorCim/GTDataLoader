"""Immutable identities taken from exact official author release links."""

PROFILES = {
    ("7.18", "core"): {
        "url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-7/CHAOS-7.18_core.shc",
        "sha256": "7747b104cc52632395dd3241963058ad67cf935e006695043b074d14270b2e66",
        "size": 1951112,
    },
    ("7.18", "static"): {
        "url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-7/CHAOS-7.18_static.shc",
        "sha256": "4bb96e1a72b26eea336c1ed92c00ce13df3f3aad034c441100943f0c05de2149",
        "size": 823652,
    },
    ("8.5", "core"): {
        "url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-8/_downloads/d879cc3e7ac1bd7ee92e31a67a8d27d1/CHAOS-8.5_core.shc",
        "sha256": "dac335cd429bb6f7010a00603b4b6e939c714c3b2172c176b3fc611bd4e97402",
        "size": 2186115,
    },
    ("8.5", "static"): {
        "url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-8/_downloads/6d7237367d68b5363a9c630e157d9542/CHAOS-8.5_static.shc",
        "sha256": "1a3f44527a3a91a2a2d9d6db623f7954bb2a32d3cbff7234db529cf3f53523b1",
        "size": 922298,
    },
}
PUBLICATIONS = {
    "7.18": "https://doi.org/10.1186/s40623-020-01252-9",
    "8.5": "https://doi.org/10.5281/zenodo.18432111",
}
LICENSES = {"7.18": None, "8.5": "https://creativecommons.org/licenses/by/4.0/"}
SCIENCE = {
    "units": {
        "coefficients": "nT",
        "time": "MJD2000 days",
        "source_time": "decimal year with 365.25 days/year",
    },
    "coordinates": "geocentric spherical; longitude positive east",
    "normalization": "Schmidt semi-normalised",
    "reference_radius_km": 6371.2,
    "time_law": None,
    "source_degrees": None,
    "exported_degrees": None,
}
