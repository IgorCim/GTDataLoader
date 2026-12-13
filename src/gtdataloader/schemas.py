"""Numeric input schemas preserved from gt-input-addon 1.0.3."""

import numpy as np

OMNI_DTYPE = np.dtype([("date", "datetime64[s]"), ("T89_input", "i1"), ("T96_input", "<f8", (4,))])

KP_CODES = set(range(0, 91, 10)) | set(range(3, 84, 10)) | set(range(7, 88, 10))

TA15_DTYPE = np.dtype(
    [("date", "datetime64[s]"), ("T15B_input", "f8", (4,)), ("imf_flag", "i1"), ("sw_flag", "i1")]
)

MSIS_DTYPE = np.dtype(
    [("date", "datetime64[s]"), ("f107", "f8"), ("f107a", "f8"), ("ap", "f8", (7,))]
)
