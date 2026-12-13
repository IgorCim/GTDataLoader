"""Preserved CelesTrak dataset selection; no global weather-file changes."""

from datetime import timedelta, timezone

MSIS_URL = "https://celestrak.org/SpaceData/SW-All.csv"
MSIS_RECENT_URL = "https://celestrak.org/SpaceData/SW-Last5Years.csv"


def select_source(start, dataset, now=None, *, clock, all_url, recent_url):
    if dataset not in ("auto", "all", "recent"):
        raise ValueError("dataset must be auto, all or recent.")
    now = now or clock.now(timezone.utc)
    recent = start - timedelta(days=3) >= clock(now.year - 4, 1, 1)
    return recent_url if dataset == "recent" or (dataset == "auto" and recent) else all_url
