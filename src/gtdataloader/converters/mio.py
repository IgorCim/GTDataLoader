"""Lossless numeric canonicalization: no column selection, fit, radial or time evaluation."""

import numpy as np


def convert_mio(parsed, profile):
    return {
        "profile": np.array(profile["id"], dtype="<i2"),
        **{k: v.copy() for k, v in parsed.items()},
    }
