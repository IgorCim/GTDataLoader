"""Pinned full Swarm MIO products; these are not ordinary Gauss snapshots."""

import numpy as np

MIO_SCHEMA = "ionosphere-mio-v1"
MAX_SOURCE_BYTES = 3 * 1024 * 1024
COEFFICIENT_ATOL_NT = 1e-10
FIELD_ATOL_NT = 0.01
REFERENCE_COMMIT = "fd99eec3feac1248c22079c74e4ea744925c5234"
PROFILES = {
    1: dict(
        id=1,
        model="difi6",
        name="DIFI-6",
        source="difi",
        version="6",
        filename="SW_TEST_MIO_SHA_2D_XXXX_0701.txt",
        url="https://geomag.colorado.edu/images/DIFI6/SW_TEST_MIO_SHA_2D_XXXX_0701.txt",
        size=2210846,
        sha256="52854e40c405659d0f90f1e19504a12b14b22a5df1ef2c436b120bf39918136f",
        header=[60, 12, 0, 4, -2, 2, 9.69, 287.38, 110.0, 0.01485],
        publication="https://doi.org/10.1186/s40623-016-0481-6",
        page="https://geomag.colorado.edu/difi-6",
        license="CIRES/IPGP/ESA Swarm model; source attribution retained",
        training_span="2013-12-01 through 2021-06-30; data span, not a validity/forecast interval",
    ),
    2: dict(
        id=2,
        model="cm6-mio",
        name="CM6 MIO",
        source="cm6",
        version="6",
        filename="MIO_CM6.DBL",
        url="https://www.spacecenter.dk/files/magnetic-models/CM6/MIO_CM6.DBL",
        size=2207209,
        sha256="f4986e1af50c9aeb1bcfd197ffea9bfb694e894ef59b3e3f339d8b155f5a60f2",
        header=[60, 12, 0, 4, -2, 2, 9.92, 287.78, 110.0, 0.01485],
        publication="https://doi.org/10.1186/s40623-020-01210-5",
        page="https://www.spacecenter.dk/files/magnetic-models/CM6/",
        license="NASA GSFC/DTU Space CM6; source attribution retained",
        training_span="CM6 parent model 1999 through 2019.5; no MIO forecast interval supplied",
    ),
}


def profile_for(model):
    return next((p for p in PROFILES.values() if p["model"] == model), None)


def indices():
    return np.array(
        [
            (n, m)
            for n in range(1, 61)
            for m in [0, *[v for j in range(1, min(n, 12) + 1) for v in (j, -j)]]
        ],
        dtype="<i2",
    )


def science(p):
    return dict(
        units={"coefficients": "nT", "height": "km", "angles": "degree", "F10.7": "sfu"},
        coordinates=f"geomagnetic dipole; north pole colatitude {p['header'][6]} deg, east longitude {p['header'][7]} deg; not quasi-dipole coordinates",
        normalization="Schmidt semi-normalized; signed m: nonnegative cosine, negative sine (absolute order)",
        reference_radius_km=6371.2,
        time_law="sum_s=-2..2 sum_p=0..4 [C*cos(2*pi*s*season+2*pi*p*MUT/24)+S*sin(2*pi*s*season+2*pi*p*MUT/24)] * (1+0.01485*F10.7)",
        source_degrees={"min": 1, "max": 60},
        exported_degrees=None,
    )


def limitations(p):
    return [
        "raw/canonical only; no validated GT MIO consumer; no gt or gt-legacy export",
        "Preserve independent primary q/s and induced g/h tensors; neither is a static Gauss model",
        "Primary is external below 110 km sheet and internal above; induced is internal on both sides",
        "Above-sheet primary scale: -n/(n+1)*(1+110/6371.2)**(2*n+1); sheet tangential field has a jump",
        "MUT is magnetic universal time from dipole longitude of subsolar point, not UTC hour or local solar time",
        "Season is calendar-year fraction since January 1 UTC (leap years included in independent reference)",
        "F10.7 must be supplied explicitly in sfu; no default, source substitution, or automatic solar-data download",
        "Quiet-time mid/low-latitude model; DIFI-6 advertised domain is +/-55 degrees quasi-dipole latitude; no QD validity filter implemented",
        p["training_span"],
        "No geographic field evaluator, Sun ephemeris, coordinate conversion, trajectory or public GT interface is certified here",
    ]


def preparation(p):
    return dict(
        operation="prepare_mio",
        profile=p["id"],
        shape=[1368, 5, 5, 2],
        axis_order=["spatial_n_signed_m", "seasonal_s", "diurnal_p", "cos_sin"],
        components=["primary_below_sheet_qs", "induced_gh"],
        header=p["header"],
        status="raw_canonical_only",
        consumer="pending_separate_GT_MIO_implementation",
    )
