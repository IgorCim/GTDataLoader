"""Version 1 deterministic OUTBOUND NumPy object-NPY encoding.

No pickle reader, pickle.loads or np.load(allow_pickle=True) exists here.
Only fixed NumPy reconstruction opcodes and validated numeric arrays are emitted.
The bundle validator regenerates these exact bytes from canonical numeric data;
it never executes the pickle stored in the export. Python/NumPy's adaptive pickle
layout is deliberately avoided so validation is stable across supported NumPy 2.x.
"""

import io
import struct
import numpy as np


def _text(value):
    raw = value.encode("utf-8")
    return b"X" + struct.pack("<I", len(raw)) + raw


def _integer(value):
    return b"J" + struct.pack("<i", int(value))


def _tuple(values):
    return b"(" + b"".join(_integer(v) for v in values) + b"t"


def _bytes(body):
    return b"B" + struct.pack("<I", len(body)) + body


def _dtype(name):
    return b"cnumpy\ndtype\n" + _text(name) + b"\x89\x88\x87R"


def _array_prefix():
    return b"cnumpy._core.multiarray\n_reconstruct\ncnumpy\nndarray\nJ\0\0\0\0\x85C\x01b\x87R"


def _numeric(array):
    values = np.ascontiguousarray(array, dtype="<f8")
    if not np.all(np.isfinite(values)):
        raise ValueError("Legacy Gauss values must be finite")
    return (
        _array_prefix()
        + b"("
        + _integer(1)
        + _tuple(values.shape)
        + _dtype("<f8")
        + b"\x89"
        + _bytes(values.tobytes(order="C"))
        + b"tb"
    )


def encode_gauss_legacy(years, gh, n, m, kind):
    """Produce only our documented years/g/h/gh dictionary in a scalar object NPY.

    Input arrays are owned numeric data, not arbitrary Python objects. Consumers
    opting into GT's legacy reader execute NumPy reconstruction when opening it.
    Loader validation only compares bytes, and never executes that reader.
    """
    years = np.asarray(years, dtype="<f8")
    gh = np.asarray(gh, dtype="<f8")
    if years.ndim != 1 or not 1 <= len(years) <= 27 or gh.shape != (len(years), 195):
        raise ValueError("Invalid legacy Gauss dimensions")
    g = np.zeros((len(years), 13, 14), dtype="<f8")
    h = np.zeros_like(g)
    for i, (degree, order, which) in enumerate(zip(n, m, kind)):
        (h if which else g)[:, int(degree) - 1, int(order)] = gh[:, i]
    content = b"}("
    for key, array in [("years", years), ("g", g), ("h", h), ("gh", gh)]:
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
