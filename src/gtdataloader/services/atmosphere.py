"""Orchestrate the original atmosphere request, cache and isolated conversion."""

from datetime import timedelta, timezone
import numpy as np
from gtdataloader.exporters.legacy import write_msis


def download(
    start,
    end,
    output_dir,
    *,
    timeout=30,
    attempts=3,
    dataset="auto",
    cache_dir=None,
    normalize_time,
    choose_source,
    read_cache,
    download_bytes,
    prepare_csv,
    clock,
    run_worker,
    validate_inputs,
    save_cache,
):
    """Prepare observed-only hourly inputs in [start,end); retain original CSV."""
    start, end = (normalize_time(start), normalize_time(end))
    if start >= end or end - start > timedelta(days=366):
        raise ValueError("Require start < end and at most 366 days.")
    if isinstance(attempts, bool) or not isinstance(attempts, int) or (not 1 <= attempts <= 5):
        raise ValueError("attempts must be an integer from 1 to 5.")
    if not np.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be positive and finite.")
    url = choose_source(start, dataset)
    now = clock.now(timezone.utc)
    cached = read_cache(cache_dir, url, now)
    if cached is None:
        body = download_bytes(url, timeout, attempts, range_requests=True)
        source_retrieved_at = clock.now(timezone.utc).isoformat()
        source_mode = "network"
    else:
        body, source_retrieved_at = cached
        source_mode = "validated_cache"
    prepared = prepare_csv(body, start, end)
    return write_msis(
        output_dir,
        body,
        url,
        prepared,
        start,
        end,
        source_mode,
        source_retrieved_at,
        cache_dir,
        clock=clock,
        run_worker=run_worker,
        validate_inputs=validate_inputs,
        save_cache=save_cache,
    )
