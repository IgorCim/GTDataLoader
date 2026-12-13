"""Deterministic numeric MAT-v5 only; SciPy is an explicit optional dependency."""

import io
import numpy as np
from gtdataloader.errors import EnvironmentFailure


def require_mat():
    try:
        from scipy.io import savemat
    except (ImportError, OSError) as exc:
        raise EnvironmentFailure(
            "JF12 MAT operations require working gtdataloader[mat] (SciPy); canonical generation needs only NumPy"
        ) from exc
    return savemat


def encode_jf12_mat(a):
    savemat = require_mat()
    stream = io.BytesIO()
    values = {key: a[key] for key in ["Gx", "Gy", "Gz"]}
    values.update(
        boxSize=np.array([[float(a["box_size"])]], dtype="<f8"),
        lMin=np.array([[float(a["l_min"])]], dtype="<f8"),
        lMax=np.array([[float(a["l_max"])]], dtype="<f8"),
        seed=np.array([[int(a["seed"])]], dtype="<u4"),
        grid=np.array([[int(a["grid"])]], dtype="<u2"),
        spectralIndex=np.array([[float(a["spectral_index"])]], dtype="<f8"),
        algorithmCode=np.array([[1]], dtype="u1"),
        vectorRMS=np.array([[1.0]], dtype="<f8"),
    )
    savemat(stream, values, appendmat=False, format="5", do_compression=False, oned_as="row")
    body = stream.getvalue()
    # SciPy writes creation time in the 116-byte MAT descriptive header.
    # Numeric matrix records and MAT version/endian bytes stay untouched.
    return (
        b"GTDataLoader jf12-grid-mat-v1; dimensionless unit-vector-RMS realization".ljust(116, b" ")
        + body[116:]
    )
