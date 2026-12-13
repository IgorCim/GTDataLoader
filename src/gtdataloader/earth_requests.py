"""Requests for six fixed Earth components, without a GT dependency."""

from dataclasses import dataclass, replace
from pathlib import Path
import math
from gtdataloader.errors import RequestError
from gtdataloader.earth_profiles import profile_for


@dataclass(frozen=True)
class EarthModelRequest:
    source: str
    component: str
    output_dir: str | Path = "gtdataloader-data"
    cache_dir: str | Path | None = None
    input_file: str | Path | None = None
    offline: bool = False
    timeout: float = 30


def normalize_earth(r):
    if (
        not isinstance(r, EarthModelRequest)
        or type(r.source) is not str
        or type(r.component) is not str
        or profile_for(r.source, r.component) is None
    ):
        raise RequestError(
            "Require exact cm6/core|static, cov-obs/internal, lcs/static or sifm/core|static"
        )
    if type(r.offline) is not bool or r.offline and r.input_file is not None:
        raise RequestError("Local import and offline replay are distinct modes")
    if (
        type(r.timeout) not in {int, float}
        or not 0 < r.timeout <= 300
        or not math.isfinite(r.timeout)
    ):
        raise RequestError("timeout must be finite and in (0,300]")
    try:
        output = Path(r.output_dir).expanduser().resolve()
        cache = (
            Path(r.cache_dir).expanduser().resolve()
            if r.cache_dir is not None
            else output / ".cache"
        )
        local = Path(r.input_file).expanduser().absolute() if r.input_file is not None else None
    except (ValueError, TypeError, OSError) as exc:
        raise RequestError("Invalid Earth model paths") from exc
    return replace(r, output_dir=output, cache_dir=cache, input_file=local)
