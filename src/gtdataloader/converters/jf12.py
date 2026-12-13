"""Canonical numeric arrays: keep original float32 realization and all parameters."""

import re
import numpy as np
from gtdataloader.errors import EnvironmentFailure
from gtdataloader.jf12_profiles import PARAMETERS


def convert_jf12(fields, request):
    if re.fullmatch(r"\d+\.\d+\.\d+", np.__version__) is None:
        raise EnvironmentFailure(
            "JF12 requires a stable NumPy release; recordable version expected"
        )
    return {
        **{key: value.copy() for key, value in fields.items()},
        **{
            key: np.array(
                getattr(request, key),
                dtype="<u4" if key == "seed" else "<u2" if key == "grid" else "<f8",
            )
            for key in PARAMETERS
        },
        "algorithm": np.array(1, dtype="u1"),
        "numpy_version": np.array([int(x) for x in np.__version__.split(".")], dtype="<u2"),
    }
