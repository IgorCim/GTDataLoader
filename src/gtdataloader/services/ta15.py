"""Orchestrate the preserved TA15 request without changing provider rules."""

from datetime import timedelta
import hashlib
import numpy as np
from gtdataloader.sources import ta15 as ta15_source
from gtdataloader.converters.tsyganenko import assemble_ta15
from gtdataloader.exporters.legacy import write_ta15


def download(
    start,
    end,
    output_dir,
    *,
    allow_interpolated=False,
    timeout=30,
    attempts=3,
    normalize_time,
    download_bytes,
    parse_year,
    base_url,
    validate_inputs,
    compatibility_note,
    clock,
):
    """Download [start,end), require all five-minute slots and GT B-index <=2."""
    start, end = (normalize_time(start), normalize_time(end))
    if start >= end or start.year < 1995 or end - start > timedelta(days=366):
        raise ValueError("Require 1995 or later, start < end, at most 366 days.")
    if type(allow_interpolated) is not bool:
        raise ValueError("allow_interpolated must be boolean.")
    if type(attempts) is not int or not 1 <= attempts <= 5:
        raise ValueError("attempts must be 1..5.")
    if not np.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be positive and finite.")
    records, raw, sources = ({}, {}, [])
    for source in ta15_source.iter_annual(
        start, end, download_bytes, base_url=base_url, timeout=timeout, attempts=attempts
    ):
        records.update(parse_year(source.body, source.year))
        raw[source.filename] = source.body
        sources.append({"url": source.url, "sha256": hashlib.sha256(source.body).hexdigest()})
    rows = assemble_ta15(start, end, records, allow_interpolated)
    return write_ta15(
        output_dir,
        rows,
        raw,
        sources,
        start,
        end,
        allow_interpolated,
        validate_inputs=validate_inputs,
        compatibility_note=compatibility_note,
        clock=clock,
    )
