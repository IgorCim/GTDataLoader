"""Pinned primary releases; component ranges and scientific time are explicit."""

import numpy as np
from gtdataloader.shc_types import block_indices

EARTH_SCHEMA = "gauss-earth-v1"
EARTH_SNAPSHOT = "gauss-earth-snapshot-v1"
EARTH_LEGACY = "gt-legacy-earth-v1"
MAX_SOURCE_BYTES = 2 * 1024 * 1024
COEFFICIENT_ATOL_NT = 2e-4
FIELD_ATOL_NT = 0.01

# Raw files are never rewritten to repair their headers. CM6's published
# half-year knot spacing supersedes its inconsistent N_step=4, with all 206
# rounded snapshots retained and fitted (order-4 SV integrates to order-5 MF).
PROFILES = {
    1: dict(
        source="cm6",
        component="core",
        model="CM6",
        version="6",
        filename="MCO_CM6.shc",
        directory="CM6",
        sha256="b2a3a657fe55bb4e6dcc3d485b7bbd736cac45893f93925aa9bad54c7c54953d",
        size=895456,
        header=[1, 18, 206, 5, 4],
        selected=[1, 18],
        order=5,
        closed=[1999.0, 2019.5],
        fit_atol=1e-4,
        time="source_decimal_year_only",
        publication="https://doi.org/10.1186/s40623-020-01210-5",
    ),
    2: dict(
        source="cm6",
        component="static",
        model="CM6",
        version="6",
        filename="MLI_CM6.shc",
        directory="CM6",
        sha256="16d71472b582cae91c047e40fffd542f27484b399a65a425b246eeaac1105100",
        size=317974,
        header=[14, 120, 1, 1, 1],
        selected=[14, 120],
        order=1,
        closed=None,
        fit_atol=0.0,
        time="constant",
        publication="https://doi.org/10.1186/s40623-020-01210-5",
    ),
    3: dict(
        source="cov-obs",
        component="internal",
        model="COV-OBS",
        version="x2",
        filename="COV-OBS.x2-int",
        directory="COV-OBSx2",
        sha256="6c588becf4e3896b07be80c3f24697d299432120a7f4ab1139a914395f9d2a17",
        size=438934,
        header=[14, 95, 4],
        selected=[1, 14],
        order=4,
        closed=[1840.0, 2020.0],
        fit_atol=0.0,
        time="julian_year_365.25_since_2000",
        publication="https://doi.org/10.1186/s40623-020-01194-2",
    ),
    4: dict(
        source="lcs",
        component="static",
        model="LCS",
        version="1",
        filename="LCS-1.shc",
        directory="LCS-1",
        sha256="68c0ae05641f4cc8ec339a36f2ae3a67995559e1628d638672a07001d8585986",
        size=657666,
        header=[1, 185, 1, 1, 1],
        selected=[1, 185],
        order=1,
        closed=None,
        fit_atol=0.0,
        time="constant",
        publication="https://doi.org/10.1093/gji/ggx381",
    ),
    5: dict(
        source="sifm",
        component="core",
        model="SIFM",
        version="final-01t_15",
        filename="SIFM.shc",
        directory="SIFM",
        sha256="32e9713386c494dbf0969698fa27378bc9279d5e0b041bc80a35f299e50a5719",
        size=161667,
        header=[1, 70, 2, 2, 1],
        selected=[1, 13],
        order=2,
        closed=[2013.4976, 2015.4962],
        fit_atol=1e-10,
        time="source_decimal_year_only",
        publication="https://doi.org/10.1002/2014GL062659",
    ),
    6: dict(
        source="sifm",
        component="static",
        model="SIFM",
        version="final-01t_15",
        filename="SIFM.shc",
        directory="SIFM",
        sha256="32e9713386c494dbf0969698fa27378bc9279d5e0b041bc80a35f299e50a5719",
        size=161667,
        header=[1, 70, 2, 2, 1],
        selected=[14, 70],
        order=1,
        closed=None,
        fit_atol=0.0,
        time="constant",
        publication="https://doi.org/10.1002/2014GL062659",
    ),
}
for _id, _p in PROFILES.items():
    _p["id"] = _id
    _p["url"] = (
        "https://www.spacecenter.dk/files/magnetic-models/" + _p["directory"] + "/" + _p["filename"]
    )


def profile_for(source, component):
    return next(
        (p for p in PROFILES.values() if p["source"] == source and p["component"] == component),
        None,
    )


def indices(p):
    return block_indices(*p["selected"])


def selected_slice(p):
    first = 1 if p["id"] == 3 else p["header"][0]
    return slice(p["selected"][0] ** 2 - first**2, (p["selected"][1] + 1) ** 2 - first**2)


def knots_for(p, times):
    order = p["order"]
    if p["id"] == 3:
        return times.copy()
    if order == 1:
        return np.array([times[0], times[0]], dtype="<f8")
    breaks = np.linspace(1999.0, 2019.5, 42) if p["id"] == 1 else times
    return np.r_[np.repeat(breaks[0], order - 1), breaks, np.repeat(breaks[-1], order - 1)].astype(
        "<f8"
    )


def science(p, exported=False):
    return dict(
        units={"coefficients": "nT", "time": p["time"]},
        coordinates="geocentric spherical; longitude positive east",
        normalization="Schmidt semi-normalised",
        reference_radius_km=6371.2,
        time_law="constant" if p["order"] == 1 else f"bspline_order_{p['order']}",
        source_degrees=dict(min=p["selected"][0], max=p["selected"][1]),
        exported_degrees=dict(min=1, max=p["selected"][1]) if exported else None,
    )


def limitations(p):
    result = [
        "Public GT external-file constructor integration remains stage 10",
        "Exact source release only; numeric NPZ; explicit outbound legacy NPY only",
    ]
    if p["closed"] is not None:
        result += [
            "The old GT single-epoch reader does not enforce date; Loader enforces exact exported time"
        ]
    if p["source"] == "cm6":
        result += [
            "CM6 core 1..18 and static 14..120 overlap: do not add both complete components; no automatic combination is provided",
            "CM6 MIO and tidal terms are separate products, not included here",
        ]
    if p["time"] == "source_decimal_year_only":
        result += [
            "Use an explicit source decimal year; the author SHC does not establish an unambiguous UTC conversion, so UTC requests are refused"
        ]
    if p["id"] == 1:
        result += [
            "CM6 N_step=4 conflicts with published half-year knots; published order-4 SV / integrated order-5 MF, all 206 samples, residual <=1e-4 nT"
        ]
    if p["id"] == 3:
        result += [
            "Internal ensemble mean only; no external dipole, covariance or ensemble members",
            "Scientific interval 1840..2020; support knots outside it do not authorize extrapolation",
            "Uses original author B-splines, not the separately rounded calendar-year SHC",
        ]
    if p["id"] == 4:
        result += [
            "Preserves all author SHC degrees 1..185; the published anomaly grid 14..185 is a different product"
        ]
    return result
