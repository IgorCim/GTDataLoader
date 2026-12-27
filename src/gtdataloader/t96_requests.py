"""Explicit five-minute T96 requests; hourly OMNI2 requests remain unchanged."""

from dataclasses import dataclass, replace
from datetime import date as Date, datetime, timedelta
import math
from pathlib import Path

from gtdataloader.errors import RequestError
from gtdataloader.validation.time import five_minute_boundary
from gtdataloader.integrations.gt_t96_hro import DST_POLICY, DST_ASSIGNMENT


@dataclass(frozen=True)
class T96HRORequest:
    dataset: str
    start: str | datetime | None = None
    end: str | datetime | None = None
    date: str | Date | None = None
    output_dir: str | Path = "gtdataloader-data"
    cache_dir: str | Path | None = None
    input_dir: str | Path | None = None
    offline: bool = False
    timeout: float = 120

    @property
    def input_file(self):
        return None

    def specification(self):
        return dict(
            source="omni-hro", models=["t96"], dataset=self.dataset,
            start=self.start.isoformat() + "Z", end_exclusive=self.end.isoformat() + "Z",
            dst_policy=DST_POLICY, dst_assignment=dict(DST_ASSIGNMENT), include_gt=False,
        )


def normalize_t96(request):
    if not isinstance(request, T96HRORequest):
        raise RequestError("Expected T96HRORequest")
    try:
        if request.dataset not in {"hro", "hro2"}:
            raise ValueError("T96 dataset must be hro or hro2")
        if type(request.offline) is not bool:
            raise ValueError("offline must be bool")
        if request.offline and request.input_dir is not None:
            raise ValueError("Choose local import OR offline cache replay")
        if (isinstance(request.timeout, bool) or not math.isfinite(request.timeout)
                or not 0 < request.timeout <= 300):
            raise ValueError("timeout must be finite, positive and at most 300 seconds")
        if request.date is not None:
            if request.start is not None or request.end is not None:
                raise ValueError("Use date OR start/end")
            day = Date.fromisoformat(request.date) if isinstance(request.date, str) else request.date
            if type(day) is not Date:
                raise ValueError("Expected YYYY-MM-DD")
            start = datetime.combine(day, datetime.min.time())
            end = start + timedelta(days=1)
        else:
            start, end = map(five_minute_boundary, (request.start, request.end))
        if start.year < 1981 or not start < end or end - start > timedelta(days=366):
            raise ValueError("Require year >= 1981, start < end and at most 366 days")
        # Make the next-hour dependency explicit and detect calendar overflow before I/O.
        from gtdataloader.converters.t96_hro import dst_timestamp
        dst_timestamp(end - timedelta(minutes=5))
        output = Path(request.output_dir).expanduser().resolve()
        cache = (Path(request.cache_dir).expanduser().resolve()
                 if request.cache_dir is not None else output / ".source-cache")
        local = Path(request.input_dir).expanduser().resolve() if request.input_dir is not None else None
        if local is not None and not local.is_dir():
            raise ValueError("Local T96 conversion requires a directory with both source datasets")
        return replace(request, start=start, end=end, date=None, output_dir=output,
                       cache_dir=cache, input_dir=local, timeout=float(request.timeout))
    except (ValueError, TypeError, AttributeError, OverflowError) as exc:
        raise RequestError("Invalid five-minute T96 request: " + str(exc)) from exc
