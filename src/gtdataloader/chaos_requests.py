"""Explicit version/component request; independent of driver windows and IGRF."""

from dataclasses import dataclass, replace
from pathlib import Path
import math
from gtdataloader.errors import RequestError


@dataclass(frozen=True)
class CHAOSRequest:
    version: str
    component: str
    output_dir: str | Path = "gtdataloader-data"
    cache_dir: str | Path | None = None
    input_file: str | Path | None = None
    offline: bool = False
    timeout: float = 30


def normalize_chaos(request):
    if (
        not isinstance(request, CHAOSRequest)
        or type(request.version) is not str
        or request.version not in {"7.18", "8.5"}
    ):
        raise RequestError("CHAOS requires exact string version 7.18 or 8.5")
    if type(request.component) is not str or request.component not in {"core", "static"}:
        raise RequestError("CHAOS requires component core or static")
    if type(request.offline) is not bool or request.offline and request.input_file is not None:
        raise RequestError("Local import and offline-cache replay are distinct explicit modes")
    if (
        type(request.timeout) not in {int, float}
        or not math.isfinite(request.timeout)
        or not 0 < request.timeout <= 300
    ):
        raise RequestError("timeout must be finite and in (0,300]")
    try:
        output = Path(request.output_dir).expanduser().resolve()
        cache = (
            Path(request.cache_dir).expanduser().resolve()
            if request.cache_dir is not None
            else output / ".cache"
        )
        local = (
            Path(request.input_file).expanduser().absolute()
            if request.input_file is not None
            else None
        )
    except (TypeError, ValueError, OSError) as exc:
        raise RequestError("Invalid CHAOS paths") from exc
    return replace(request, output_dir=output, cache_dir=cache, input_file=local)
