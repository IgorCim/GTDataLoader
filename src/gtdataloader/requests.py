"""Explicit driver requests and UTC normalization before any acquisition/writes."""

from dataclasses import dataclass
from datetime import date as Date, datetime, timedelta
import math
from pathlib import Path

from gtdataloader.errors import RequestError
from gtdataloader.validation.time import utc_hour, five_minute_boundary

SOURCE_MODELS = {"omni": ("t89", "t96"), "ta15": ("t15b",), "celestrak": ("nrlmsis",)}
ALIASES = {
    "89": "t89",
    "96": "t96",
    "15b": "t15b",
    "t89": "t89",
    "t96": "t96",
    "t15b": "t15b",
    "nrlmsis": "nrlmsis",
    "nrlmsise-00": "nrlmsis",
}


@dataclass(frozen=True)
class FetchRequest:
    source: str
    start: str | datetime | None = None
    end: str | datetime | None = None
    date: str | Date | None = None
    models: tuple[str, ...] | None = None
    output_dir: str | Path = "gtdataloader-data"
    cache_dir: str | Path | None = None
    input_dir: str | Path | None = None
    input_file: str | Path | None = None
    offline: bool = False
    allow_provider_interpolation: bool = False
    strict_observed_window: bool = False
    include_gt: bool = True
    dataset: str = "auto"
    timeout: float = 30


@dataclass(frozen=True)
class DriverRequest:
    source: str
    start: datetime
    end: datetime
    models: tuple[str, ...]
    output_dir: Path
    cache_dir: Path
    input_dir: Path | None
    input_file: Path | None
    offline: bool
    allow_provider_interpolation: bool
    strict_observed_window: bool
    include_gt: bool
    dataset: str
    timeout: float

    def specification(self):
        return {
            "source": self.source,
            "start": self.start.isoformat() + "Z",
            "end_exclusive": self.end.isoformat() + "Z",
            "models": list(self.models),
            "allow_provider_interpolation": self.allow_provider_interpolation,
            "strict_observed_window": self.strict_observed_window,
            "include_gt": self.include_gt,
            "dataset": self.dataset,
        }


def normalize(request):
    if not isinstance(request, FetchRequest):
        raise RequestError("fetch requires FetchRequest")
    source = request.source.lower() if isinstance(request.source, str) else ""
    if source not in SOURCE_MODELS:
        raise RequestError("Supported sources: omni, ta15, celestrak")
    for key in ["offline", "allow_provider_interpolation", "strict_observed_window", "include_gt"]:
        if type(getattr(request, key)) is not bool:
            raise RequestError(f"{key} must be bool")
    if request.offline and (request.input_dir is not None or request.input_file is not None):
        raise RequestError("Choose explicit local import OR offline cache replay")
    if request.input_dir is not None and request.input_file is not None:
        raise RequestError("Choose input_file OR input_dir")
    if request.allow_provider_interpolation and source != "ta15":
        raise RequestError("Provider interpolation option applies only to TA15")
    if request.strict_observed_window and source != "celestrak":
        raise RequestError("Strict observed window applies only to CelesTrak")
    if request.dataset not in {"auto", "all", "recent"} or (
        source != "celestrak" and request.dataset != "auto"
    ):
        raise RequestError("Dataset auto/all/recent applies only to CelesTrak")
    try:
        if (
            isinstance(request.timeout, bool)
            or not math.isfinite(request.timeout)
            or not 0 < request.timeout <= 300
        ):
            raise ValueError()
        if request.date is not None:
            if (
                request.start is not None
                or request.end is not None
                or isinstance(request.date, datetime)
            ):
                raise ValueError("Use date OR start/end")
            day = (
                Date.fromisoformat(request.date) if isinstance(request.date, str) else request.date
            )
            if type(day) is not Date:
                raise ValueError("Expected YYYY-MM-DD")
            start = datetime.combine(day, datetime.min.time())
            end = start + timedelta(days=1)
        else:
            boundary = five_minute_boundary if source == "ta15" else utc_hour
            start, end = boundary(request.start), boundary(request.end)
        if start >= end or end - start > timedelta(days=366):
            raise ValueError("Require start < end and at most 366 days")
        if start.year < {"omni": 1963, "ta15": 1995, "celestrak": 1957}[source]:
            raise ValueError("Requested year precedes this source")
        requested = SOURCE_MODELS[source] if request.models is None else request.models
        if not isinstance(requested, (tuple, list)) or not requested:
            raise ValueError("Expected a nonempty model list")
        models = tuple(ALIASES[x.lower()] for x in requested)
        if len(set(models)) != len(models) or any(x not in SOURCE_MODELS[source] for x in models):
            raise ValueError("Models do not match source or contain duplicates")
        # Stable ordering independent of repeated --model flag order.
        models = tuple(x for x in SOURCE_MODELS[source] if x in models)
        output = Path(request.output_dir).expanduser().resolve()
        cache = (
            Path(request.cache_dir).expanduser().resolve()
            if request.cache_dir is not None
            else output / ".source-cache"
        )
        local = (
            Path(request.input_dir).expanduser().resolve()
            if request.input_dir is not None
            else None
        )
        local_file = (
            Path(request.input_file).expanduser().resolve()
            if request.input_file is not None
            else None
        )
        if local is not None and not local.is_dir():
            raise ValueError("Input directory does not exist")
        if local_file is not None and not local_file.is_file():
            raise ValueError("Input file does not exist")
        if (
            local_file is not None
            and source != "celestrak"
            and start.year != (end - timedelta(seconds=1)).year
        ):
            raise ValueError("A cross-year conversion requires input_dir with both annual files")
    except (ValueError, TypeError, AttributeError, KeyError, OverflowError) as exc:
        raise RequestError("Invalid driver request: " + str(exc)) from exc
    return DriverRequest(
        source,
        start,
        end,
        models,
        output,
        cache,
        local,
        local_file,
        request.offline,
        request.allow_provider_interpolation,
        request.strict_observed_window,
        request.include_gt,
        request.dataset,
        float(request.timeout),
    )
