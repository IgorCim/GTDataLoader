"""Preserved legacy validation/parsing rules; no I/O beyond explicit file reads."""

from datetime import datetime, timedelta, timezone


def utc_hour(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not isinstance(value, datetime):
        raise ValueError("Expected an ISO date/time or datetime.")
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    if value.minute or value.second or value.microsecond:
        raise ValueError("Interval boundaries must be whole UTC hours.")
    return value


def five_minute_boundary(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not isinstance(value, datetime):
        raise ValueError("Expected ISO time or datetime.")
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    if value.minute % 5 or value.second or value.microsecond:
        raise ValueError("TA15 boundaries must be whole five-minute UTC slots.")
    return value
