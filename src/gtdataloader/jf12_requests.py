"""Explicit bounded generation and allocation-free resource planning."""

from dataclasses import dataclass, replace
from pathlib import Path
import math
from gtdataloader.errors import RequestError
from gtdataloader.jf12_profiles import ALGORITHM, MAX_GRID


@dataclass(frozen=True)
class JF12Request:
    seed: int
    grid: int
    box_size: float
    l_min: float
    l_max: float
    spectral_index: float
    algorithm: str
    output_dir: str | Path = "gtdataloader-data"
    max_memory_mib: int = 512
    max_disk_mib: int = 256


def validate_parameters(r):
    if not isinstance(r, JF12Request) or type(r.algorithm) is not str or r.algorithm != ALGORITHM:
        raise RequestError("Require explicit JF12 algorithm gt-randomstate-v1")
    if type(r.seed) is not int or not 0 <= r.seed < 2**32:
        raise RequestError("seed must be an unsigned 32-bit integer; bool is invalid")
    if type(r.grid) is not int or not 4 <= r.grid <= 8192 or r.grid & (r.grid - 1):
        raise RequestError(
            "grid must be a power of two in 4..8192; generation is further resource bounded"
        )
    for key in ["box_size", "l_min", "l_max", "spectral_index"]:
        value = getattr(r, key)
        try:
            valid = type(value) in {int, float} and value > 0 and math.isfinite(value)
        except OverflowError:
            valid = False
        if not valid:
            raise RequestError(key + " must be an explicit positive finite scalar")
    if not 0 < r.spectral_index < 4:
        raise RequestError("Supported spectral_index range is (0,4)")
    if not 2 / r.grid <= r.l_min / r.box_size <= r.l_max / r.box_size <= 1:
        raise RequestError(
            "Require 2*box_size/grid <= l_min <= l_max <= box_size (Nyquist and box bounds)"
        )
    if r.box_size / r.grid == 0:
        raise RequestError("box_size/grid must be representable as a positive float64 spacing")
    for key in ["max_memory_mib", "max_disk_mib"]:
        value = getattr(r, key)
        if type(value) is not int or not 1 <= value <= 16384:
            raise RequestError(key + " must be an integer in 1..16384")
    return r


def normalize_jf12(r, *, planning=False):
    validate_parameters(r)
    try:
        output = Path(r.output_dir).expanduser().resolve()
    except (ValueError, TypeError, OSError) as exc:
        raise RequestError("Invalid JF12 output path") from exc
    result = replace(
        r,
        output_dir=output,
        box_size=float(r.box_size),
        l_min=float(r.l_min),
        l_max=float(r.l_max),
        spectral_index=float(r.spectral_index),
    )
    if not planning:
        estimate = resource_estimate(result)
        if not estimate["generation_allowed"]:
            raise RequestError(
                "JF12 generation refused before allocation: " + "; ".join(estimate["reasons"])
            )
    return result


def resource_estimate(r):
    cells = r.grid**3
    output = 12 * cells
    # Conservative work-space bound: FFT/polarization arrays, validation regeneration,
    # serialization copies and fixed overhead; this is not a measured RAM reading.
    peak = 512 * cells + 32 * 1024**2
    disk = 80 * cells + 1024**2
    reasons = []
    if r.grid > MAX_GRID:
        reasons.append(
            "grid exceeds tested release limit 128; large grids including 512**3 are not supported"
        )
    if output + 65536 > 64 * 1024**2:
        reasons.append("canonical/MAT file would exceed the 64 MiB common file limit")
    if peak > r.max_memory_mib * 1024**2:
        reasons.append("conservative peak memory exceeds requested budget")
    if disk > r.max_disk_mib * 1024**2:
        reasons.append("conservative retained-output disk estimate exceeds requested budget")
    return dict(
        algorithm=ALGORITHM,
        parameters={
            key: getattr(r, key)
            for key in ["seed", "grid", "box_size", "l_min", "l_max", "spectral_index"]
        },
        grid=r.grid,
        cells=cells,
        field_float32_bytes=output,
        estimated_peak_memory_bytes=peak,
        estimated_disk_bytes=disk,
        max_memory_mib=r.max_memory_mib,
        max_disk_mib=r.max_disk_mib,
        generation_allowed=not reasons,
        reasons=reasons,
        estimate_kind="conservative allocation/serialization bound, not a measurement",
        large_grid_512_verified=False,
    )


def estimate_jf12(request):
    return resource_estimate(normalize_jf12(request, planning=True))
