"""Orchestrate the preserved OMNI request, source, conversion and export."""

from datetime import timedelta
import hashlib
import numpy as np
from gtdataloader.sources import omni as omni_source
from gtdataloader.converters.tsyganenko import allocate_omni, populate_omni
from gtdataloader.exporters.legacy import write_omni


def download(
    start,
    end,
    output_dir,
    *,
    model="96",
    timeout=30,
    attempts=3,
    normalize_time,
    download_bytes,
    parse_year,
    base_url,
    clock,
):
    """Download UTC hours in [start, end) into a new, uniquely named bundle.

    Require every hour and valid drivers for the chosen model (89 or 96).
    Keep original source bytes and SHA256 hashes. Do not interpolate gaps.
    """
    start, end = (normalize_time(start), normalize_time(end))
    model = str(model)
    if model not in ("89", "96"):
        raise ValueError("Supported models are 89 and 96.")
    if start >= end or start.year < 1963 or end - start > timedelta(days=366):
        raise ValueError("Require 1963 or later, start < end, and at most 366 days.")
    if not isinstance(attempts, int) or isinstance(attempts, bool) or (not 1 <= attempts <= 5):
        raise ValueError("attempts must be an integer from 1 to 5.")
    if not np.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be positive and finite.")
    count = int((end - start).total_seconds() // 3600)
    rows = allocate_omni(count)
    records, sources, raw = ({}, [], {})
    for source in omni_source.iter_annual(
        start, end, download_bytes, base_url=base_url, timeout=timeout, attempts=attempts
    ):
        records.update(parse_year(source.body, source.year))
        raw[source.filename] = source.body
        sources.append(
            {
                "url": source.url,
                "file": source.filename,
                "sha256": hashlib.sha256(source.body).hexdigest(),
            }
        )
    populate_omni(rows, count, start, records, model)
    return write_omni(output_dir, rows, raw, sources, start, end, model, count, clock=clock)
