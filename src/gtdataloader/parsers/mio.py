"""Strict bounded Swarm ASCII MIO: retain both complete 2D Fourier tensors."""

import re
import numpy as np
from gtdataloader.errors import DriverDataError
from gtdataloader.mio_profiles import MAX_SOURCE_BYTES, indices


def parse_mio(body, profile):
    try:
        if not isinstance(body, bytes) or len(body) > MAX_SOURCE_BYTES:
            raise ValueError("MIO byte limit")
        lines = body.decode("ascii").splitlines()
        if any(len(s) > 4096 for s in lines):
            raise ValueError("MIO line limit")
        rows = [s.split() for s in lines if s.strip() and not s.lstrip().startswith("#")]
        if len(rows) != 2737 or len(rows[0]) != 10:
            raise ValueError("MIO header/row count")
        if any(re.fullmatch(r"[+-]?\d+", s) is None for s in rows[0][:6]):
            raise ValueError("MIO integer header")
        header = np.array([float(x) for x in rows[0]], dtype="<f8")
        if not np.array_equal(header, profile["header"]):
            raise ValueError("MIO release header")
        nm = indices()
        values = np.empty((2736, 50), dtype="<f8")
        for i, row in enumerate(rows[1:]):
            if len(row) != 52 or any(re.fullmatch(r"[+-]?\d+", s) is None for s in row[:2]):
                raise ValueError("MIO row width/index")
            if (int(row[0]), int(row[1])) != tuple(nm[i % 1368]):
                raise ValueError("MIO natural order/block mismatch")
            values[i] = [float(x) for x in row[2:]]
        if not np.all(np.isfinite(values)):
            raise ValueError("MIO nonfinite coefficient")
        return dict(
            header=header,
            n=nm[:, 0].copy(),
            m=nm[:, 1].copy(),
            p=np.arange(5, dtype="<i2"),
            s=np.arange(-2, 3, dtype="<i2"),
            qs=values[:1368].reshape(1368, 5, 5, 2),
            gh=values[1368:].reshape(1368, 5, 5, 2),
        )
    except (ValueError, TypeError, UnicodeError, OverflowError) as exc:
        raise DriverDataError("Invalid complete MIO product: " + str(exc)) from exc
