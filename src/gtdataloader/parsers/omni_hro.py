"""NASA OMNIWeb standard five-minute HRO ASCII, with bin-start UTC labels."""

from dataclasses import dataclass
from datetime import datetime, timedelta
import math
import re

from gtdataloader.errors import DriverDataError


STEP = timedelta(minutes=5)
DECIMAL = re.compile(rb"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")


@dataclass(frozen=True)
class Observation:
    imf_gse: tuple[float, float, float]
    imf_gsm_yz: tuple[float, float]
    speed: float
    velocity_gse: tuple[float, float, float]
    density: float
    source_pressure: float
    pfn_percent_interpolated: int | None


def _number(text, fill):
    if len(text) > 8 or DECIMAL.fullmatch(text) is None:
        raise ValueError(f"invalid fixed-format decimal {text!r}")
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("nonfinite numeric token")
    return math.nan if value == fill else value


def read_hro(body, label, start, end, rows, *, expected_year=None):
    """Collect requested rows, rejecting duplicates within the analysis window."""
    for line_number, line in enumerate(body.splitlines(), 1):
        columns = line.split()
        if not columns:
            continue
        try:
            if len(columns) != 49:
                raise ValueError("expected 49 columns of standard OMNIWeb 5-min ASCII")
            year, day, hour, minute = map(int, columns[:4])
            if expected_year is not None and year != expected_year:
                raise ValueError(f"record year {year} does not match source year {expected_year}")
            if not (
                1 <= day <= 366 and 0 <= hour < 24 and 0 <= minute < 60 and minute % 5 == 0
            ):
                raise ValueError("invalid year/day/hour/five-minute slot")
            stamp = datetime(year, 1, 1, hour, minute) + timedelta(days=day - 1)
            if stamp.year != year:
                raise ValueError("day is outside the stated UTC year")
            if not start <= stamp < end:
                continue
            if stamp in rows:
                raise ValueError(f"duplicate UTC slot {stamp.isoformat()}Z")
            pfn = int(columns[8])
            if pfn != 999 and not 0 <= pfn <= 100:
                raise ValueError("invalid phase-front-normal interpolation percentage")
            rows[stamp] = Observation(
                imf_gse=tuple(_number(value, 9999.99) for value in columns[14:17]),
                imf_gsm_yz=tuple(_number(value, 9999.99) for value in columns[17:19]),
                speed=_number(columns[21], 99999.9),
                velocity_gse=tuple(_number(value, 99999.9) for value in columns[22:25]),
                density=_number(columns[25], 999.99),
                source_pressure=_number(columns[27], 99.99),
                pfn_percent_interpolated=None if pfn == 999 else pfn,
            )
        except (ValueError, OverflowError) as exc:
            raise DriverDataError(f"{label}:{line_number}: {exc}") from exc
