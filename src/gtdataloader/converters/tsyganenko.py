"""Legacy driver conversion: original Kp bins, ordering, limits and flags."""

from datetime import timedelta
import numpy as np
from gtdataloader.schemas import OMNI_DTYPE, TA15_DTYPE, KP_CODES


def allocate_omni(count):
    rows = np.zeros(count, dtype=OMNI_DTYPE)
    rows["T89_input"] = -1
    rows["T96_input"] = np.nan
    return rows


def populate_omni(rows, count, start, records, model):
    for i in range(count):
        timestamp = start + timedelta(hours=i)
        if timestamp not in records:
            raise ValueError(f"Missing OMNI hour: {timestamp.isoformat()}Z.")
        kp, pressure, dst, by, bz = records[timestamp]
        valid_kp = np.isfinite(kp) and kp in KP_CODES
        valid_t96 = (
            np.all(np.isfinite([pressure, dst, by, bz]))
            and 0 < pressure < 99.99
            and (abs(dst) < 99999)
            and (abs(by) < 999.9)
            and (abs(bz) < 999.9)
        )
        if model == "89" and (not valid_kp) or (model == "96" and (not valid_t96)):
            raise ValueError(f"Missing or invalid T{model} drivers at {timestamp.isoformat()}Z.")
        rows["date"][i] = np.datetime64(timestamp, "s")
        if valid_kp:
            rows["T89_input"][i] = min(7, int((kp + 3) // 10) + 1)
        if valid_t96:
            rows["T96_input"][i] = [pressure, dst, by, bz]
    return rows


def assemble_ta15(start, end, records, allow_interpolated):
    rows = np.empty(int((end - start).total_seconds() // 300), dtype=TA15_DTYPE)
    for i in range(len(rows)):
        stamp = start + timedelta(minutes=5 * i)
        if stamp not in records:
            raise ValueError(f"Missing TA15 slot: {stamp.isoformat()}Z.")
        values, flags = records[stamp]
        if not allow_interpolated and flags != [1, 1]:
            raise ValueError(f"Interpolated or invalid TA15 inputs at {stamp.isoformat()}Z.")
        rows[i] = (stamp, values, *flags)
    return rows
