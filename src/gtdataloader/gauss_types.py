"""Numeric Gauss contracts shared by parsing, conversion and verification."""

import numpy as np

IGRF_SCHEMA = "gauss-igrf-v1"
SNAPSHOT_SCHEMA = "gauss-snapshot-v1"
LEGACY_GAUSS_SCHEMA = "gt-legacy-gauss-v1"
IGRF_MAX_BYTES = 128 * 1024
IGRF_GENERATIONS = {13: (2020, 2025), 14: (2025, 2030)}
IGRF_SCIENCE = {
    "units": {"coefficients": "nT", "secular_variation": "nT/year"},
    "coordinates": "geocentric spherical; longitude positive east",
    "normalization": "Schmidt semi-normalised",
    "reference_radius_km": 6371.2,
    "time_law": "linear_between_epochs_then_final_epoch_plus_dt_times_sv",
    "source_degrees": {"min": 1, "max": 13},
    "exported_degrees": None,
}


def natural_indices(nmax=13):
    """g10, g11, h11, g20, ...; kind 0=g, 1=h. No monopole."""
    triples = []
    for n in range(1, nmax + 1):
        for m in range(n + 1):
            triples.append((n, m, 0))
            if m:
                triples.append((n, m, 1))
    return (
        np.array([x[0] for x in triples], dtype="<i2"),
        np.array([x[1] for x in triples], dtype="<i2"),
        np.array([x[2] for x in triples], dtype="u1"),
    )
