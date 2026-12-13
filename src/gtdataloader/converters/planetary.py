"""NumPy-only conversion preserving full internal and separate external values."""

import numpy as np
from gtdataloader.planetary_profiles import indices


def convert_planetary(parsed, p):
    n, m, k = indices(p)
    return dict(
        profile=np.array(p["id"], dtype="<i2"),
        source_values=parsed["source_values"].copy(),
        external_values=parsed["external_values"].copy(),
        n=n,
        m=m,
        kind=k,
        presence=np.ones(len(n), dtype="?"),
        coefficients=parsed["source_values"][: len(n)].copy(),
    )
