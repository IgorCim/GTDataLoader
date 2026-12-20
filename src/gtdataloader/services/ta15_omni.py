"""Write a local TA15-B comparison report from explicit NASA and IGRF inputs."""

from collections import Counter
import csv
import hashlib
from itertools import chain
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from gtdataloader.converters.igrf import coefficients_at
from gtdataloader.converters.ta15_geometry import GSW_VELOCITIES
from gtdataloader.converters.ta15_omni import B_INDEX_FRAMES, PRESSURE_FACTOR, WINDOW, diagnostic_rows
from gtdataloader.errors import DriverDataError, RequestError
from gtdataloader.gauss_types import IGRF_MAX_BYTES
from gtdataloader.parsers.igrf import parse_igrf
from gtdataloader.parsers.omni_hro import STEP, read_hro
from gtdataloader.storage.primitives import retry_file
from gtdataloader.validation.bundle import MAX_FILE_BYTES, bounded_bytes
from gtdataloader.validation.time import five_minute_boundary


def _source(path, limit):
    path = Path(path)
    body = bounded_bytes(path, limit)
    return body, {"name": path.name, "size": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def derive_ta15(omni_paths, igrf_path, start, end, gsw_velocity, b_index_frame, output_dir, *, for_gt=False):
    if not omni_paths or gsw_velocity not in GSW_VELOCITIES or b_index_frame not in B_INDEX_FRAMES:
        raise RequestError("Choose local OMNI input, GSW velocity mode and B-index frame")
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

    igrf_body, igrf_source = _source(igrf_path, IGRF_MAX_BYTES)
    igrf = parse_igrf(igrf_body, 14)
    # Validate the time domain even if the corresponding HRO slots are missing.
    coefficients_at(igrf, history_start)
    coefficients_at(igrf, end - STEP)
    sources = []
    raw_files = []
    observations = {}
    for path in omni_paths:
        body, source = _source(path, MAX_FILE_BYTES)
        read_hro(body, source["name"], history_start, end, observations)
        sources.append(source)
        if for_gt:
            raw_files.append((Path(path), body, source))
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
        "igrf14_source": igrf_source,
    }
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
                staging, arrays, raw_files, (Path(igrf_path), igrf_body, igrf_source), result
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
