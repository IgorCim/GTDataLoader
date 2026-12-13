"""Dataset selection for the new acquisition path (legacy selection unchanged)."""

from datetime import datetime, timezone

from gtdataloader.sources.celestrak import MSIS_URL, MSIS_RECENT_URL, select_source


def weather_url(start, *, dataset="auto", now=None):
    """Prefer Last5Years when the requested start AND its three-day history fit."""
    now = datetime.now(timezone.utc) if now is None else now
    if isinstance(start, str):
        start = datetime.fromisoformat(start.replace("Z", "+00:00"))
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    # The preserved selector consumes naive UTC, like the legacy normalizer.
    start = start.astimezone(timezone.utc).replace(tzinfo=None)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    return select_source(
        start,
        dataset,
        now.astimezone(timezone.utc),
        clock=datetime,
        all_url=MSIS_URL,
        recent_url=MSIS_RECENT_URL,
    )
