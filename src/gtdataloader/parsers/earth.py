"""Read bounded pinned SHC or original COV-OBS B-spline coefficient text."""

import re
import numpy as np
from gtdataloader.errors import DriverDataError
from gtdataloader.earth_profiles import MAX_SOURCE_BYTES
from gtdataloader.shc_types import block_indices


def parse_earth(body, p):
    if not isinstance(body, bytes) or not 0 < len(body) <= MAX_SOURCE_BYTES:
        raise DriverDataError("Invalid bounded Earth source")
    try:
        text = body.decode("utf-8")
        comments = [x for x in text.splitlines() if x.lstrip().startswith("#")]
        lines = [x for x in text.splitlines() if x.strip() and not x.lstrip().startswith("#")]
        if p["id"] == 3:
            if lines.pop(0).strip() != "mod014":
                raise ValueError("Unknown COV-OBS model")
            header = lines.pop(0).split()
            if [int(x) for x in header[:3]] != p["header"] or len(header) != 102:
                raise ValueError("COV-OBS header")
            times = np.array(header[3:], dtype="<f8")
            cells = " ".join(lines).split()
            shape = (95, 224)
            if len(cells) != 95 * 224:
                raise ValueError("COV-OBS spline count")
        else:
            header = lines.pop(0).split()
            if [int(x) for x in header] != p["header"] or any(str(int(x)) != x for x in header):
                raise ValueError("Exact SHC header")
            count = p["header"][2]
            times = np.array(lines.pop(0).split(), dtype="<f8")
            n, m, k = block_indices(p["header"][0], p["header"][1])
            if len(lines) != len(n):
                raise ValueError("SHC rows missing or duplicated")
            cells = []
            for i, line in enumerate(lines):
                row = line.split()
                if len(row) != count + 2 or row[:2] != [
                    str(int(n[i])),
                    str(int(-m[i] if k[i] else m[i])),
                ]:
                    raise ValueError("SHC natural order or column count")
                cells.extend(row[2:])
            shape = (len(n), count)
        if any(
            re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", x) is None for x in cells
        ):
            raise ValueError("Invalid numeric token")
        values = np.array(cells, dtype="<f8").reshape(shape)
        if p["id"] != 3:
            values = values.T.copy()
        if (
            len(times) != (99 if p["id"] == 3 else p["header"][2])
            or not np.all(np.isfinite(times))
            or not np.all(np.isfinite(values))
            or np.any(np.diff(times) <= 0)
        ):
            raise ValueError("Invalid time or coefficients")
        if p["source"] == "sifm" and not np.array_equal(values[0, 195:], values[1, 195:]):
            raise ValueError("SIFM declared static degrees vary")
        return dict(times=times, values=values, comments=comments)
    except (ValueError, UnicodeError, IndexError, OverflowError) as exc:
        raise DriverDataError("Invalid exact Earth coefficient format: " + str(exc)) from exc
