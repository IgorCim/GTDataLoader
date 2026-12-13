"""Closed versioned generated-field contract derived from the pinned GT script."""

import hashlib, json
import numpy as np

JF12_SCHEMA = "jf12-unit-grid-v1"
JF12_MAT = "gt-jf12-mat-v1"
ALGORITHM = "gt-randomstate-v1"
UPSTREAM_COMMIT = "be4bf16f3e699f721b26ca0c59a29e7c793ede82"
UPSTREAM_SHA256 = "5b177d3a4023c76af3d8b61a95583913eb8357d78609ab14f873635ade80b8f0"
UPSTREAM_URL = (
    "https://raw.githubusercontent.com/IgorCim/GTsimulation/"
    + UPSTREAM_COMMIT
    + "/src/gtsimulation/magnetic_field/galaxy/Scripts/generate_jf12_turbulence.py"
)
MAX_GRID = 128
FLOAT32_ATOL = 2e-6
RMS_ATOL = 5e-7
MEAN_ATOL = 2e-7
DIVERGENCE_RTOL = 2e-6
BAND_ENERGY_ATOL = 1e-12
FIELD_ATOL_NT = 1e-5
PARAMETERS = ("seed", "grid", "box_size", "l_min", "l_max", "spectral_index")


def parameters(a):
    return {k: int(a[k]) if k in {"seed", "grid"} else float(a[k]) for k in PARAMETERS}


def recipe(a):
    return dict(
        schema="jf12-generation-recipe-v1",
        algorithm=ALGORITHM,
        parameters=parameters(a),
        rng="numpy.random.RandomState/MT19937",
        numpy_version=".".join(str(int(x)) for x in a["numpy_version"]),
        dtype="float32",
        normalization="unit vector RMS; no magnetic amplitude applied",
        upstream=dict(commit=UPSTREAM_COMMIT, sha256=UPSTREAM_SHA256, url=UPSTREAM_URL),
        array_sha256={
            k: hashlib.sha256(a[k].tobytes(order="C")).hexdigest() for k in ["Gx", "Gy", "Gz"]
        },
    )


def recipe_bytes(a):
    return (json.dumps(recipe(a), sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def science():
    return dict(
        units={
            "Gx": "dimensionless",
            "Gy": "dimensionless",
            "Gz": "dimensionless",
            "length": "kpc",
        },
        coordinates="periodic Cartesian xyz grid; sample i*box_size/grid, no endpoint duplication; GT uses periodic lower-cell lookup",
        normalization="sqrt(mean(Gx**2+Gy**2+Gz**2))=1; shared vector RMS, not per-component RMS",
        reference_radius_km=None,
        time_law="static generated realization; no date or forecast",
        source_degrees=None,
        exported_degrees=None,
    )


def limitations():
    return [
        "Explicit version of the original GT random algorithm and local legacy MT19937; no substitution by default_rng",
        "Dimensionless unit-RMS grid only; JF12 applies its own regular/striated/isotropic amplitudes and 0.1 microgauss-to-nT factor",
        "Solenoidal and spectral checks apply to the periodic unit grid, not the spatially weighted full Galactic field",
        "Finite stochastic realization of a Kolmogorov-like spectrum; not an exact isotropic continuum or an observational turbulence map",
        "GT uses piecewise constant periodic cell lookup, not trilinear interpolation",
        "Generation supports only even power-of-two grids 4..128 within explicit budgets; 512**3 is not generated or certified",
        "Reproducibility is verified for pinned NumPy/platforms; persisted bundles are byte-preserved, cross-platform regeneration is checked at float32 tolerance",
        "Public turbulence_file constructor is checked separately; full old/new GT trajectories remain stage10",
    ]


def preparation(a):
    return dict(
        operation="generate_jf12",
        algorithm=ALGORITHM,
        parameters=parameters(a),
        rng="numpy.random.RandomState/MT19937",
        numpy_version=recipe(a)["numpy_version"],
        upstream_sha256=UPSTREAM_SHA256,
        output_dtype="float32",
        normalization="unit_vector_rms",
    )
