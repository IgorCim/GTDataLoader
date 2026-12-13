"""Separate model request: driver windows retain their existing semantics."""

from dataclasses import dataclass, replace
import math
from pathlib import Path
from gtdataloader.errors import RequestError


@dataclass(frozen=True)
class IGRFRequest:
    generation: int | str
    output_dir: str | Path = "gtdataloader-data"
    cache_dir: str | Path | None = None
    input_file: str | Path | None = None
    offline: bool = False
    timeout: float = 30


def normalize_igrf(request):
    if not isinstance(request, IGRFRequest):
        raise RequestError("Expected IGRFRequest")
    if type(request.generation) not in {int, str} or str(request.generation) not in {"13", "14"}:
        raise RequestError("IGRF requires explicit generation 13 or 14")
    if type(request.offline) is not bool:
        raise RequestError("offline must be bool")
    if request.input_file is not None and request.offline:
        raise RequestError("Local import and offline-cache replay are distinct modes")
    if (
        type(request.timeout) not in {int, float}
        or not math.isfinite(request.timeout)
        or not 0 < request.timeout <= 300
    ):
        raise RequestError("timeout must be finite and in (0,300] seconds")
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
        raise RequestError("Invalid IGRF paths") from exc
    return replace(
        request,
        generation=int(request.generation),
        output_dir=output,
        cache_dir=cache,
        input_file=local,
    )
