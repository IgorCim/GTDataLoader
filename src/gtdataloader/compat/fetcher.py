"""Compatibility facade for gt-input-addon 1.0.3. All work delegates to modules."""

import argparse
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
import re
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen, Request
import numpy as np
from gtdataloader.sources import celestrak as _celestrak
from gtdataloader.sources.celestrak import MSIS_URL, MSIS_RECENT_URL
from gtdataloader.storage import weather_cache as _weather_cache
from gtdataloader.parsers import space_weather as _space_weather
from gtdataloader.converters import msis as _msis_converter
from gtdataloader.services import atmosphere as _atmosphere_service
from gtdataloader import cli as _cli
from gtdataloader.sources.omni import OMNI_BASE_URL
from gtdataloader.sources.ta15 import TA15_BASE_URL, COMPATIBILITY
from gtdataloader.services import omni as _omni_service, ta15 as _ta15_service

from gtdataloader.validation.time import utc_hour as _utc_hour
from gtdataloader.validation.time import five_minute_boundary as _five_minute_boundary
from gtdataloader.parsers.omni import parse_year as _parse_year
from gtdataloader.parsers.ta15 import parse_ta15 as _parse_ta15
from gtdataloader.validation.inputs import load_inputs
from gtdataloader.validation.inputs import load_ta15_inputs
from gtdataloader.validation.inputs import load_atmosphere_inputs
from gtdataloader.schemas import OMNI_DTYPE, KP_CODES, TA15_DTYPE, MSIS_DTYPE
from gtdataloader.workers.msis import _WORKER
from gtdataloader.storage import transport as _transport

# OMNI INPUTS
OMNI_MAX_BYTES = 8 * 1024 * 1024


def _download(url, timeout, attempts, *, max_bytes=None, range_requests=False):
    return _transport.download(
        url,
        timeout,
        attempts,
        max_bytes=max_bytes,
        range_requests=range_requests,
        opener=urlopen,
        sleep=time.sleep,
        default_max=OMNI_MAX_BYTES,
        range_downloader=_download_ranges,
    )


def _download_ranges(url, timeout, attempts, max_bytes):
    return _transport.download_ranges(
        url,
        timeout,
        attempts,
        max_bytes,
        opener=urlopen,
        request_factory=Request,
        sleep=time.sleep,
    )


def download_tsyganenko_inputs(start, end, output_dir, *, model="96", timeout=30, attempts=3):
    """Download UTC hours in [start, end) into a new, uniquely named bundle.

    Require every hour and valid drivers for the chosen model (89 or 96).
    Keep original source bytes and SHA256 hashes. Do not interpolate gaps.
    """
    return _omni_service.download(
        start,
        end,
        output_dir,
        model=model,
        timeout=timeout,
        attempts=attempts,
        normalize_time=_utc_hour,
        download_bytes=_download,
        parse_year=_parse_year,
        base_url=OMNI_BASE_URL,
        clock=datetime,
    )


# TA15 INPUTS


def download_ta15_inputs(
    start, end, output_dir, *, allow_interpolated=False, timeout=30, attempts=3
):
    """Download [start,end), require all five-minute slots and GT B-index <=2."""
    return _ta15_service.download(
        start,
        end,
        output_dir,
        allow_interpolated=allow_interpolated,
        timeout=timeout,
        attempts=attempts,
        normalize_time=_five_minute_boundary,
        download_bytes=_download,
        parse_year=_parse_ta15,
        base_url=TA15_BASE_URL,
        validate_inputs=load_ta15_inputs,
        compatibility_note=COMPATIBILITY,
        clock=datetime,
    )


# ATMOSPHERE INPUTS


def _validated_csv(body, start, end):
    fieldnames, records = _space_weather.read_csv(body)
    return _msis_converter.select_observed_csv(fieldnames, records, start, end, clock=datetime)


def _atmosphere_source(start, dataset, now=None):
    return _celestrak.select_source(
        start, dataset, now, clock=datetime, all_url=MSIS_URL, recent_url=MSIS_RECENT_URL
    )


def _cached_weather(cache_dir, url, now):
    return _weather_cache.read(
        cache_dir, url, now, file_operation=_cache_file_operation, clock=datetime
    )


def _cache_file_operation(operation, *args, **kwargs):
    return _weather_cache.retry_file_operation(
        operation, args, kwargs, platform=sys.platform, sleep=time.sleep
    )


def _save_weather_cache(cache_dir, url, body, retrieved_at):
    return _weather_cache.write(
        cache_dir, url, body, retrieved_at, file_operation=_cache_file_operation
    )


def download_atmosphere_inputs(
    start, end, output_dir, *, timeout=30, attempts=3, dataset="auto", cache_dir=None
):
    """Prepare observed-only hourly inputs in [start,end); retain original CSV."""
    return _atmosphere_service.download(
        start,
        end,
        output_dir,
        timeout=timeout,
        attempts=attempts,
        dataset=dataset,
        cache_dir=cache_dir,
        normalize_time=_utc_hour,
        choose_source=_atmosphere_source,
        read_cache=_cached_weather,
        download_bytes=_download,
        prepare_csv=_validated_csv,
        clock=datetime,
        run_worker=_prepare_msis,
        validate_inputs=load_atmosphere_inputs,
        save_cache=_save_weather_cache,
    )


def main():
    return _cli.run(
        download_tsyganenko_inputs=download_tsyganenko_inputs,
        download_ta15_inputs=download_ta15_inputs,
        download_atmosphere_inputs=download_atmosphere_inputs,
    )


def _prepare_msis(selected_csv, start, end, output_path):
    return _msis_converter.prepare_indices(
        selected_csv,
        start,
        end,
        output_path,
        run=subprocess.run,
        executable=sys.executable,
        source=_WORKER,
    )


if __name__ == "__main__":
    main()
