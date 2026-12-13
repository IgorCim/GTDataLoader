"""Independent index arithmetic and explicit centered-81-day provenance checks."""

from datetime import datetime, timedelta
import math
import numpy as np

from gtdataloader.errors import DriverDataError
from gtdataloader.schemas import MSIS_DTYPE

CENTER81_TOLERANCE_SFU = 0.11  # daily input + published mean quantization (0.1 sfu)


def index_records(records):
    result = {}
    for row in records:
        day = datetime.fromisoformat(row["DATE"])
        if day in result:
            raise DriverDataError("Duplicate weather day")
        result[day] = row
    return result


def independent_indices(records, start, end):
    days = index_records(records)
    rows = np.empty(int((end - start).total_seconds() // 3600), dtype=MSIS_DTYPE)

    def ap_at(stamp):
        day = stamp.replace(hour=0, minute=0, second=0, microsecond=0)
        return float(days[day][f"AP{stamp.hour//3+1}"])

    for i in range(len(rows)):
        stamp = start + timedelta(hours=i)
        day = stamp.replace(hour=0)
        ap = [
            float(days[day]["AP_AVG"]),
            *[ap_at(stamp - timedelta(hours=h)) for h in [0, 3, 6, 9]],
            math.fsum(ap_at(stamp - timedelta(hours=h)) for h in range(12, 34, 3)) / 8,
            math.fsum(ap_at(stamp - timedelta(hours=h)) for h in range(36, 58, 3)) / 8,
        ]
        rows[i] = (
            stamp,
            float(days[day - timedelta(days=1)]["F10.7_OBS"]),
            float(days[day]["F10.7_OBS_CENTER81"]),
            ap,
        )
    return rows


def verify_center81(records, start, end, strict):
    if not strict:
        return {
            "policy": "provider_value_unverified_window",
            "observed_window_verified": False,
            "window_days": 81,
            "max_difference_sfu": None,
            "tolerance_sfu": None,
        }
    days = index_records(records)
    current = start.replace(hour=0)
    last = (end - timedelta(seconds=1)).replace(hour=0)
    maximum = 0.0
    while current <= last:
        values = []
        for offset in range(-40, 41):
            day = current + timedelta(days=offset)
            if day not in days or days[day]["F10.7_DATA_TYPE"] != "OBS":
                raise DriverDataError("Centered 81-day window is not fully proven observed")
            value = float(days[day]["F10.7_OBS"])
            if not math.isfinite(value) or not 0 < value <= 400:
                raise DriverDataError("Invalid daily F10.7 in centered window")
            values.append(value)
        published = float(days[current]["F10.7_OBS_CENTER81"])
        difference = abs(math.fsum(values) / 81 - published)
        if not math.isfinite(difference) or difference > CENTER81_TOLERANCE_SFU:
            raise DriverDataError(
                "Published centered mean disagrees with observed 81-day arithmetic"
            )
        maximum = max(maximum, difference)
        current += timedelta(days=1)
    return {
        "policy": "verified_observed_81day_window",
        "observed_window_verified": True,
        "window_days": 81,
        "max_difference_sfu": maximum,
        "tolerance_sfu": CENTER81_TOLERANCE_SFU,
    }
