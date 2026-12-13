"""Concrete source acquisition using accepted scientific selection checks."""

from datetime import datetime, timedelta

from gtdataloader.converters.msis import select_observed_csv
from gtdataloader.parsers.space_weather import read_csv
from gtdataloader.sources.policies import weather_url
from gtdataloader.validation.time import utc_hour


def acquire_weather_source(start, end, cache, *, dataset="auto", offline=False, timeout=30):
    """Return verified raw weather bytes, not GT-ready atmosphere inputs.

    SourceCache supplies the shared root, client, clock and CelesTrak policy.
    The accepted converter verifies observed data and the required Ap history.
    No pymsis import or subprocess is needed for this source-only operation.
    """
    start, end = utc_hour(start), utc_hour(end)
    if start >= end or end - start > timedelta(days=366):
        raise ValueError("Require start < end and at most 366 days")
    url = weather_url(start, dataset=dataset, now=cache.clock())

    def verifier(body):
        names, records = read_csv(body)
        select_observed_csv(names, records, start, end, clock=datetime)
        return {
            "requested_start": start.isoformat() + "Z",
            "requested_end_exclusive": end.isoformat() + "Z",
            "required_ap_history_hours": 57,
            "quality": "observed_only",
            "scope": "source_coverage_not_gt_preparation",
        }

    return cache.acquire(
        url, "celestrak-space-weather-csv-v1", verifier=verifier, offline=offline, timeout=timeout
    )
