"""Deterministic outbound single-epoch legacy Gauss NPY; never a pickle reader."""

import io, math
import numpy as np
from gtdataloader.gauss_encoding import _text, _numeric, _array_prefix, _integer, _dtype
from gtdataloader.gauss_types import natural_indices


def full_vector(values):
    n, m, k = values["n"], values["m"], values["kind"]
    nmax = int(np.max(n))
    indices = n.astype("i8") ** 2 - 1 + np.where(m == 0, 0, 2 * m - 1 + k)
    gh = np.zeros(nmax * (nmax + 2), dtype="<f8")
    gh[indices] = values["coefficients"]
    return gh


def encode_shc_legacy(epoch, gh):
    gh = np.asarray(gh, dtype="<f8")
    nmax = math.isqrt(len(gh) + 1) - 1
    if gh.ndim != 1 or not 1 <= nmax <= 185 or len(gh) != nmax * (nmax + 2):
        raise ValueError("Invalid SHC legacy vector")
    n, m, k = natural_indices(nmax)
    g = np.zeros((1, nmax, nmax + 1), dtype="<f8")
    h = np.zeros_like(g)
    for i, (degree, order, which) in enumerate(zip(n, m, k)):
        (h if which else g)[0, int(degree) - 1, int(order)] = gh[i]
    content = b"}("
    for key, array in [
        ("years", np.array([epoch], dtype="<f8")),
        ("g", g),
        ("h", h),
        ("gh", gh[None, :]),
    ]:
        content += _text(key) + _numeric(array)
    content += b"u"
    payload = (
        b"\x80\x03"
        + _array_prefix()
        + b"("
        + _integer(1)
        + b")"
        + _dtype("|O8")
        + b"\x89]"
        + content
        + b"atb."
    )
    stream = io.BytesIO()
    np.lib.format.write_array_header_1_0(
        stream, {"descr": "|O", "fortran_order": False, "shape": ()}
    )
    return stream.getvalue() + payload
