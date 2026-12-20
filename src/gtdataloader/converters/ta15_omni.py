"""TA15-B diagnostics from five-minute observations with explicit frame choices."""

from collections import deque
from dataclasses import dataclass
import math

from gtdataloader.converters.ta15_geometry import GSW_VELOCITIES, gse_to_gsw
from gtdataloader.parsers.omni_hro import Observation, STEP


# TA15 archive convention for density in cm^-3, speed in km/s and 4% helium.
PRESSURE_FACTOR = 1.94e-6
WINDOW = 7  # t - 30 minutes, ..., t, with both endpoints.
B_INDEX_FRAMES = ("gsm", "gsw")


@dataclass(frozen=True)
class Sample:
    pressure: float | None = None
    source_pressure: float | None = None
    imf_gsw_yz: tuple[float, float] | None = None
    velocity_gse: tuple[float, float, float] | None = None
    tilt: float | None = None
    b_index: float | None = None
    pfn_percent_interpolated: int | None = None


def b_index(density, speed, by, bz):
    """TA15-B single-epoch coupling function, before the trailing average."""
    perpendicular = math.hypot(by, bz)
    if perpendicular == 0:
        return 0.0
    # sin(theta/2)^2 = (1 - cos(theta))/2 and cos(theta) = Bz/Bt.
    clock_term = ((1 - bz / perpendicular) / 2) ** 3
    return math.sqrt(density / 5) * (speed / 400) ** 2.5 * (perpendicular / 5) * clock_term


def _sample(stamp, record: Observation, igrf, velocity_mode, index_frame):
    pressure = index = tilt = velocity = field_gsw = None
    wind_scalars_valid = all(math.isfinite(x) and x > 0 for x in (record.density, record.speed))
    if wind_scalars_valid:
        pressure = PRESSURE_FACTOR * record.density * record.speed ** 2
    vx, vy, vz = record.velocity_gse
    if all(map(math.isfinite, (vx, vy, vz))) and vx < 0:
        velocity = (vx, vy + GSW_VELOCITIES[velocity_mode], vz)
        rotation, tilt = gse_to_gsw(stamp, igrf, velocity)
        if all(map(math.isfinite, record.imf_gse)):
            _, by, bz = rotation @ record.imf_gse
            field_gsw = float(by), float(bz)
    index_field = record.imf_gsm_yz if index_frame == "gsm" else field_gsw
    if wind_scalars_valid and index_field is not None and all(map(math.isfinite, index_field)):
        index = b_index(record.density, record.speed, *index_field)
    return Sample(
        pressure=pressure,
        source_pressure=record.source_pressure if math.isfinite(record.source_pressure) else None,
        imf_gsw_yz=field_gsw,
        velocity_gse=velocity,
        tilt=tilt,
        b_index=index,
        pfn_percent_interpolated=record.pfn_percent_interpolated,
    )


def _diagnostic_row(stamp, sample, history):
    field = [s.imf_gsw_yz for s in history if s.imf_gsw_yz is not None]
    indices = [s.b_index for s in history if s.b_index is not None]
    by = bz = None
    if len(field) == WINDOW:
        by, bz = (math.fsum(a) / WINDOW for a in zip(*field))
    index = math.fsum(indices) / WINDOW if len(indices) == WINDOW else None
    reasons = []
    if sample.pressure is None:
        reasons.append("missing-pressure-input")
    elif not 0 < sample.pressure < 99.99:
        reasons.append("pressure-outside-gt-range")
    if sample.tilt is None:
        reasons.append("missing-gsw-geometry")
    if by is None:
        reasons.append("incomplete-field-window")
    elif max(abs(by), abs(bz)) >= 999.9:
        reasons.append("field-outside-gt-range")
    if index is None:
        reasons.append("incomplete-b-index-window")
    elif not 0 <= index <= 2:
        reasons.append("b-index-outside-gt-range")
    vx, vy, vz = sample.velocity_gse or (None, None, None)
    return {
        "utc": stamp.isoformat() + "Z",
        "pdyn_npa": sample.pressure,
        "omni_pressure_npa": sample.source_pressure,
        "by_gsw_nt": by,
        "bz_gsw_nt": bz,
        "b_index": index,
        "b_index_instant": sample.b_index,
        "tilt_gsw_rad": sample.tilt,
        "vx_used_gse_km_s": vx,
        "vy_used_gse_km_s": vy,
        "vz_used_gse_km_s": vz,
        "field_window_count": len(field),
        "b_index_window_count": len(indices),
        "omni_pfn_percent_interpolated": sample.pfn_percent_interpolated,
        "status": "|".join(reasons) or "complete",
    }


def diagnostic_rows(records, igrf, start, end, velocity_mode, index_frame):
    history = deque(maxlen=WINDOW)
    stamp = start - (WINDOW - 1) * STEP
    while stamp < end:
        record = records.get(stamp)
        sample = (
            Sample()
            if record is None
            else _sample(stamp, record, igrf, velocity_mode, index_frame)
        )
        history.append(sample)
        if stamp >= start:
            yield _diagnostic_row(stamp, sample, history)
        stamp += STEP
