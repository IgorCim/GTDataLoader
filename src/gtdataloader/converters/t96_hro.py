"""Join measured HRO pressure/GSM IMF with the explicitly selected OMNI2 Dst."""

from datetime import timedelta
import math
import numpy as np

from gtdataloader.errors import DriverDataError


STEP = timedelta(minutes=5)


def dst_timestamp(stamp):
    """00..30 -> current UTC hour label; 35..55 -> next UTC hour label."""
    if stamp.second or stamp.microsecond or stamp.minute % 5:
        raise ValueError("Dst assignment requires a five-minute UTC timestamp")
    hour = stamp.replace(minute=0, second=0, microsecond=0)
    return hour if stamp.minute <= 30 else hour + timedelta(hours=1)


def required_dst_hours(start, end):
    first, last = dst_timestamp(start), dst_timestamp(end - STEP)
    return tuple(first + timedelta(hours=i) for i in range((last - first) // timedelta(hours=1) + 1))


def t96_arrays(start, end, observations, omni2):
    dates, values, dst_dates = [], [], []
    stamp = start
    while stamp < end:
        record = observations.get(stamp)
        selected = dst_timestamp(stamp)
        if record is None:
            raise DriverDataError(f"Missing HRO five-minute row at {stamp.isoformat()}Z")
        if selected not in omni2:
            raise DriverDataError(f"Missing selected OMNI2 Dst at {selected.isoformat()}Z for {stamp.isoformat()}Z")
        # OMNI2 parse_year order: Kp, Pdyn, Dst, By_GSM, Bz_GSM.
        dst = omni2[selected][2]
        pressure = record.source_pressure
        by, bz = record.imf_gsm_yz
        if not all(map(math.isfinite, (pressure, dst, by, bz))) or not (
            0 < pressure < 99.99 and abs(dst) < 99999 and max(abs(by), abs(bz)) < 999.9
        ):
            raise DriverDataError(f"Missing or invalid T96 inputs at {stamp.isoformat()}Z (Dst {selected.isoformat()}Z)")
        dates.append(stamp)
        dst_dates.append(selected)
        values.append((pressure, dst, by, bz))
        stamp += STEP
    return dict(date=np.array(dates, dtype="M8[s]"), t96=np.array(values, dtype="f8"),
                t96_valid=np.ones((len(dates), 4), dtype=bool),
                dst_time=np.array(dst_dates, dtype="M8[s]"))
