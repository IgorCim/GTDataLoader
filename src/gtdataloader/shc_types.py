"""Bounded SHC v1 contracts, preserving complete multi-block time laws."""

import numpy as np
from gtdataloader.gauss_types import natural_indices

SHC_SCHEMA = "gauss-shc-v1"
SHC_SNAPSHOT_SCHEMA = "gauss-shc-snapshot-v1"
SHC_LEGACY_SCHEMA = "gt-legacy-shc-v1"
MAX_SHC_BYTES = 8 * 1024 * 1024
MAX_SHC_BLOCKS = 6
MAX_SHC_ELEMENTS = 2_000_000
MAX_SHC_TOTAL_ELEMENTS = 4_000_000
FIT_ATOL_NT = 1e-5
COEFFICIENT_ATOL_NT = 1e-4
FIELD_ATOL_NT = 0.01
BLOCK_FIELDS = {
    "parameters",
    "n",
    "m",
    "kind",
    "times",
    "samples",
    "presence",
    "knots",
    "spline_coefficients",
}


def block_indices(nmin, nmax):
    n, m, kind = natural_indices(nmax)
    select = n >= nmin
    return n[select], m[select], kind[select]


def clamped_knots(times, order, step):
    """Use every N_step snapshot as a break; never drop a tail silently."""
    time = np.asarray(times, dtype="<f8")
    if order == 1:
        return np.append(time, time[-1])
    breaks = time[::step]
    return np.concatenate([np.repeat(breaks[0], order), breaks[1:-1], np.repeat(breaks[-1], order)])
