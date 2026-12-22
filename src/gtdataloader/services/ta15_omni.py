"""Compute TA15-B drivers from local inputs or verified NASA/NOAA downloads."""

from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
from itertools import chain
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from gtdataloader.bundle_types import SourceRecord
from gtdataloader.converters.igrf import coefficients_at
from gtdataloader.converters.ta15_geometry import GSW_VELOCITIES
from gtdataloader.converters.ta15_omni import B_INDEX_FRAMES, PRESSURE_FACTOR, WINDOW, diagnostic_rows
from gtdataloader.errors import DriverDataError, RequestError
from gtdataloader.gauss_requests import IGRFRequest, normalize_igrf
from gtdataloader.gauss_types import IGRF_MAX_BYTES
from gtdataloader.parsers.igrf import parse_igrf
from gtdataloader.parsers.omni_hro import STEP, read_hro
from gtdataloader.services.igrf_fetch import acquire_igrf_source
from gtdataloader.sources.omni_hro import BASE_URL, DATASET_DIRECTORY
from gtdataloader.storage.primitives import retry_file
from gtdataloader.storage.source_cache import SourceCache
from gtdataloader.validation.bundle import MAX_FILE_BYTES, bounded_bytes
from gtdataloader.validation.time import five_minute_boundary


def _local_source(path, limit, version):
    path = Path(path)
    body = bounded_bytes(path, limit)
    return path.name, SourceRecord(
        body=body, url=None, final_url=path.absolute().as_uri(), version=version,
        retrieved_at=datetime.now(timezone.utc).isoformat(), mode="local_import",
        sha256=hashlib.sha256(body).hexdigest(), size=len(body), coverage={},
    )


def _describe_source(filename, record):
    result = {"name": filename, "size": record.size, "sha256": record.sha256}
    if record.mode != "local_import":
        result.update(
            request_url=record.url, final_url=record.final_url, retrieved_at=record.retrieved_at,
            mode=record.mode, version=record.version, coverage=record.coverage,
        )
    return result


def _acquire_omni_hro(cache, dataset, year, start, end, observations, *, offline, timeout):
    filename = f"omni_5min{year}.asc"
    url = f"{BASE_URL}{DATASET_DIRECTORY[dataset]}/{filename}"
    selected = {}

    def verify(body):
        read_hro(body, filename, start, end, selected, expected_year=year)
        if not selected:
            raise DriverDataError(
                f"NASA OMNI {dataset.upper()} {year} has no slots in the requested interval"
            )
        return {"dataset": dataset, "year": year, "selected_slots": len(selected)}

    record = cache.acquire(
        url,
        f"nasa-omni-{dataset}-5min-ascii-v1/{year}",
        verifier=verify,
        offline=offline,
        timeout=timeout,
        max_bytes=MAX_FILE_BYTES,
    )
    observations.update(selected)
    return filename, record


def derive_ta15(
    omni_paths, igrf_path, start, end, gsw_velocity, b_index_frame, output_dir,
    *, for_gt=False, omni_dataset=None, cache_dir=None, offline=False, timeout=120,
):
    if bool(omni_paths) == (omni_dataset is not None) or (
        omni_dataset is not None and omni_dataset not in DATASET_DIRECTORY
    ):
        raise RequestError("Choose local OMNI input or one NASA OMNI dataset")
    if gsw_velocity not in GSW_VELOCITIES or b_index_frame not in B_INDEX_FRAMES:
        raise RequestError("Choose a GSW velocity mode and B-index frame")
    if omni_dataset is None and igrf_path is None:
        raise RequestError("Local OMNI input requires an IGRF14 file")
    if for_gt and b_index_frame != "gsw":
        raise RequestError("T15B simulation export requires --b-index-frame gsw")
    try:
        start, end = map(five_minute_boundary, (start, end))
        history_start = start - (WINDOW - 1) * STEP
    except (ValueError, OverflowError) as exc:
        raise RequestError(f"Invalid UTC interval: {exc}") from exc
    if end <= start:
        raise RequestError("End must be after start")
    count = (end - start) // STEP
    if for_gt and count > 366 * 24 * 12:
        raise RequestError("T15B simulation export exceeds the GT protocol limit of 366 days")

    if omni_dataset is not None:
        request = normalize_igrf(
            IGRFRequest(14, output_dir=output_dir, cache_dir=cache_dir, offline=offline, timeout=timeout)
        )
        cache = SourceCache(request.cache_dir)
    if igrf_path is None:
        igrf_input = (
            "igrf14coeffs.txt", acquire_igrf_source(cache, 14, offline=offline, timeout=timeout)
        )
    else:
        igrf_input = _local_source(igrf_path, IGRF_MAX_BYTES, "igrf14-table-v1")
    igrf = parse_igrf(igrf_input[1].body, 14)
    # Validate the time domain even if the corresponding HRO slots are missing.
    coefficients_at(igrf, history_start)
    coefficients_at(igrf, end - STEP)
    sources = []
    raw_files = []
    observations = {}
    if omni_dataset is None:
        for path in omni_paths:
            filename, record = _local_source(path, MAX_FILE_BYTES, "omni-hro-5min-ascii-v1")
            read_hro(record.body, filename, history_start, end, observations)
            sources.append(_describe_source(filename, record))
            if for_gt:
                raw_files.append((filename, record))
    else:
        for year in range(history_start.year, (end - STEP).year + 1):
            filename, record = _acquire_omni_hro(
                cache, omni_dataset, year, history_start, end, observations,
                offline=offline, timeout=timeout,
            )
            sources.append(_describe_source(filename, record))
            if for_gt:
                raw_files.append((filename, record))
    if not observations:
        raise DriverDataError("No OMNI observations in the requested interval and its history")

    root = Path(output_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    output = root / f"ta15-diagnostics-{uuid4().hex}"
    status_counts = Counter()
    result = {
        "schema": "ta15-omni-diagnostics-v1",
        "scope": "scientific comparison; diagnostic CSV, not a GT input bundle",
        "gsw_velocity": gsw_velocity,
        "gsw_vy_added_km_s": GSW_VELOCITIES[gsw_velocity],
        "b_index_frame": b_index_frame,
        "start": start.isoformat() + "Z",
        "end_exclusive": end.isoformat() + "Z",
        "history_start": history_start.isoformat() + "Z",
        "source_time_label": "OMNIWeb HRO ASCII UTC at start of five-minute bin",
        "window_samples_required": WINDOW,
        "field_order": "rotate every sample to its own GSW, then mean",
        "b_index_order": "evaluate every sample, then mean",
        "gap_policy": "strict complete window; no local interpolation",
        "pdyn_npa_coefficient": PRESSURE_FACTOR,
        "pdyn_speed": "OMNI scalar flow speed, independent of GSW rotation",
        "omni_sources": sources,
        "igrf14_source": _describe_source(*igrf_input),
    }
    if omni_dataset is not None:
        result["omni_dataset"] = omni_dataset
    if for_gt:
        from .ta15_omni_bundle import simulation_arrays, add_simulation_row, create_simulation_bundle

        arrays = simulation_arrays(count)
    with TemporaryDirectory(prefix=".ta15-", dir=root) as work:
        staging = Path(work) / "report"
        staging.mkdir()
        rows = diagnostic_rows(observations, igrf, start, end, gsw_velocity, b_index_frame)
        first = next(rows)
        with (staging / "drivers.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=first.keys())
            writer.writeheader()
            for index, row in enumerate(chain((first,), rows)):
                if for_gt:
                    add_simulation_row(arrays, index, row)
                writer.writerow(row)
                status_counts[row["status"]] += 1
        with (staging / "drivers.csv").open("rb") as stream:
            csv_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
        result.update(
            rows=sum(status_counts.values()),
            status_counts=dict(status_counts),
            csv=str(output / "drivers.csv"),
            csv_sha256=csv_sha256,
            manifest=str(output / "manifest.json"),
        )
        if for_gt:
            source_bundle = create_simulation_bundle(
                staging, arrays, raw_files, igrf_input, result
            )
            result.update(
                scope="diagnostic CSV and complete T15B source bundle for prepare-gt",
                bundle=str(output / source_bundle.name),
            )
        (staging / "manifest.json").write_text(
            json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        retry_file(staging.rename, output)
    return result
