"""Prepare selected legacy drivers through the common source/cache/bundle path."""

from datetime import datetime, timedelta, timezone
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

from gtdataloader import __version__
from gtdataloader.bundle_types import BundleFile, SourceRecord
from gtdataloader.converters.driver_arrays import (
    omni_arrays,
    ta15_arrays,
    atmosphere_arrays,
    npy_bytes,
    npz_bytes,
)
from gtdataloader.converters.msis import select_observed_csv
from gtdataloader.converters.weather_quality import verify_center81, independent_indices
from gtdataloader.errors import DriverDataError, EnvironmentFailure, SourceUnavailable
from gtdataloader.parsers.omni import parse_year
from gtdataloader.parsers.ta15_full import parse_full
from gtdataloader.parsers.space_weather import read_csv
from gtdataloader.requests import normalize
from gtdataloader.services.bundles import create_bundle, bundle_metadata
from gtdataloader.sources.omni import OMNI_BASE_URL
from gtdataloader.sources.ta15 import TA15_BASE_URL
from gtdataloader.sources.policies import weather_url
from gtdataloader.storage.source_cache import SourceCache
from gtdataloader.validation.bundle import bounded_bytes
from gtdataloader.validation.inputs import load_ta15_inputs, load_atmosphere_inputs
from gtdataloader.validation.drivers import COORDINATES
from gtdataloader.workers.msis import _WORKER

SCHEMAS = {"omni": "drivers-omni-v1", "ta15": "drivers-ta15-v1", "celestrak": "drivers-msis-v1"}
LEGACY_SCHEMAS = {
    "t89": "legacy-t89-v1",
    "t96": "legacy-t96-v1",
    "t15b": "legacy-ta15-v1",
    "nrlmsis": "legacy-msis-v1",
}
UNITS = {
    "omni": {"t89": "category 1..7", "Pdyn": "nPa", "Dst": "nT", "By": "nT", "Bz": "nT"},
    "ta15": {
        "Pdyn": "nPa",
        "By_GSW": "nT",
        "Bz_GSW": "nT",
        "B_index": "dimensionless",
        "tilt_GSW": "rad",
        "velocity_GSE": "km/s",
    },
    "celestrak": {"f107": "sfu", "f107a": "sfu", "ap": "index"},
}


def ensure_environment(source):
    if source == "celestrak" and importlib.util.find_spec("pymsis") is None:
        raise EnvironmentFailure(
            "Atmosphere preparation requires gtdataloader[atmosphere] (pymsis)"
        )


def run_atmosphere(selected, start, end):
    with tempfile.TemporaryDirectory(prefix="gtdataloader-msis-") as name:
        root = Path(name)
        source = root / "selected.csv"
        target = root / "inputs.npy"
        source.write_text(selected, encoding="utf-8", newline="")
        try:
            process = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-I",
                    "-X",
                    "utf8",
                    "-c",
                    _WORKER,
                    str(source),
                    start.isoformat(),
                    end.isoformat(),
                    str(target),
                ],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise EnvironmentFailure("Atmosphere worker could not complete") from exc
        if process.returncode:
            raise EnvironmentFailure("Atmosphere worker failed: " + process.stderr[-2000:])
        try:
            rows = load_atmosphere_inputs(target)
        except (ValueError, OSError) as exc:
            raise DriverDataError("Atmosphere worker returned invalid inputs") from exc
        return rows, process.stdout.strip()


def _read_source(request, cache, url, filename, version, verifier, max_bytes):
    if request.input_dir is None and request.input_file is None:
        return cache.acquire(
            url,
            version,
            verifier=verifier,
            offline=request.offline,
            timeout=request.timeout,
            max_bytes=max_bytes,
        )
    path = request.input_file if request.input_file is not None else request.input_dir / filename
    if not path.is_file():
        raise SourceUnavailable("Missing explicit local source: " + str(path))
    body = bounded_bytes(path, max_bytes)
    coverage = verifier(body)
    import hashlib

    return SourceRecord(
        body,
        url,
        path.as_uri(),
        version,
        datetime.now(timezone.utc).isoformat(),
        "local_import",
        hashlib.sha256(body).hexdigest(),
        len(body),
        coverage,
    )


def _year_window(request, year):
    return max(request.start, datetime(year, 1, 1)), min(request.end, datetime(year + 1, 1, 1))


def _annual(request, cache):
    records = {}
    full = {}
    snapshots = []
    for year in range(request.start.year, (request.end - timedelta(seconds=1)).year + 1):
        start, end = _year_window(request, year)
        if request.source == "omni":
            filename = f"omni2_{year}.dat"
            url = OMNI_BASE_URL + "/" + filename
            maximum = 8 * 1024 * 1024

            def verify(body, year=year, start=start, end=end):
                try:
                    omni_arrays(start, end, parse_year(body, year), request.models)
                except (ValueError, KeyError, UnicodeError, OverflowError) as exc:
                    raise DriverDataError(
                        "Invalid or incomplete selected OMNI inputs: " + str(exc)
                    ) from exc
                return {
                    "source": "omni",
                    "year": year,
                    "coverage_start": start.isoformat() + "Z",
                    "coverage_end_exclusive": end.isoformat() + "Z",
                }

        else:
            filename = f"{year}_OMNI_5m_with_TA15_drivers.dat"
            url = TA15_BASE_URL + "/" + filename
            maximum = 32 * 1024 * 1024

            def verify(body, year=year, start=start, end=end):
                try:
                    parsed, extra = parse_full(body, year)
                    _, rows = ta15_arrays(
                        start, end, parsed, extra, request.allow_provider_interpolation
                    )
                    load_ta15_inputs(io.BytesIO(npy_bytes(rows)))
                except (ValueError, KeyError, UnicodeError, OverflowError) as exc:
                    raise DriverDataError("Invalid or incomplete TA15 inputs: " + str(exc)) from exc
                return {
                    "source": "ta15",
                    "year": year,
                    "coverage_start": start.isoformat() + "Z",
                    "coverage_end_exclusive": end.isoformat() + "Z",
                }

        source = _read_source(
            request,
            cache,
            url,
            filename,
            f"{request.source}-annual-text-v1/{year}",
            verify,
            maximum,
        )
        snapshots.append((filename, source))
        if request.source == "omni":
            records.update(parse_year(source.body, year))
        else:
            parsed, extra = parse_full(source.body, year)
            records.update(parsed)
            full.update(extra)
    if request.source == "omni":
        arrays, rows = omni_arrays(request.start, request.end, records, request.models)
    else:
        arrays, rows = ta15_arrays(
            request.start, request.end, records, full, request.allow_provider_interpolation
        )
    return arrays, rows, snapshots, None, {}


def _weather(request, cache):
    selection_start = (
        request.start - timedelta(days=37) if request.strict_observed_window else request.start
    )
    url = weather_url(selection_start, dataset=request.dataset, now=cache.clock())
    filename = url.rsplit("/", 1)[-1]

    def verify(body):
        try:
            fields, records = read_csv(body)
            records = list(records)
            select_observed_csv(fields, records, request.start, request.end, clock=datetime)
            window = verify_center81(
                records, request.start, request.end, request.strict_observed_window
            )
        except (ValueError, KeyError, UnicodeError, OverflowError) as exc:
            raise DriverDataError(
                "Weather quality/coverage verification failed: " + str(exc)
            ) from exc
        return {
            "source": "celestrak",
            "start": request.start.isoformat() + "Z",
            "end_exclusive": request.end.isoformat() + "Z",
            "center81": window,
        }

    source = _read_source(
        request, cache, url, filename, "celestrak-space-weather-csv-v1", verify, 16 * 1024 * 1024
    )
    fields, records = read_csv(source.body)
    records = list(records)
    selected = select_observed_csv(fields, records, request.start, request.end, clock=datetime)
    window = verify_center81(records, request.start, request.end, request.strict_observed_window)
    rows, version = run_atmosphere(selected, request.start, request.end)
    expected = independent_indices(records, request.start, request.end)
    try:
        np.testing.assert_array_equal(rows["date"], expected["date"])
        for key in ["f107", "f107a", "ap"]:
            np.testing.assert_allclose(rows[key], expected[key], rtol=0, atol=1e-12)
    except AssertionError as exc:
        raise DriverDataError(
            "Worker indices disagree with independent weather arithmetic"
        ) from exc
    return (
        atmosphere_arrays(rows, window["observed_window_verified"]),
        rows,
        [(filename, source)],
        selected,
        {
            "center81": window,
            "pymsis_version": version,
            "ap_mode_note": "Indices do not change GT geomagnetic_activity; storm-time history requires consumer mode -1",
        },
    )


def fetch(request, *, cache=None):
    request = normalize(request)
    ensure_environment(request.source)
    cache = SourceCache(request.cache_dir) if cache is None else cache
    try:
        arrays, rows, snapshots, selected, quality = (
            _weather(request, cache) if request.source == "celestrak" else _annual(request, cache)
        )
    except (ValueError, KeyError, UnicodeError, OverflowError) as exc:
        from gtdataloader.errors import DataLoaderError

        if isinstance(exc, DataLoaderError):
            raise
        raise DriverDataError("Driver conversion failed: " + str(exc)) from exc
    sources = [
        {
            "path": "raw/" + filename,
            "request_url": s.url,
            "final_url": s.final_url,
            "version": s.version,
            "mode": s.mode,
            "retrieved_at": s.retrieved_at,
            "sha256": s.sha256,
            "size": s.size,
            "coverage": s.coverage,
        }
        for filename, s in snapshots
    ]
    modes = {s.mode for _, s in snapshots}
    mode = (
        "network"
        if "network" in modes
        else ("validated_cache" if "validated_cache" in modes else next(iter(modes)))
    )
    first = snapshots[0][1]
    oldest = min(
        (s.retrieved_at for _, s in snapshots),
        key=lambda text: datetime.fromisoformat(text.replace("Z", "+00:00")),
    )
    metadata = bundle_metadata(
        mode=mode,
        retrieved_at=oldest,
        request_url=first.url,
        final_url=first.final_url,
        release=request.source + "-drivers-v1",
        model="+".join(request.models),
    )
    metadata["model"].update(
        body="Earth", component="external_drivers", generation=request.source + "-drivers-v1"
    )
    span = {
        "start": request.start.isoformat() + "Z",
        "end_exclusive": request.end.isoformat() + "Z",
    }
    metadata["coverage"] = {"requested": span, "actual": dict(span)}
    metadata["science"].update(
        units=UNITS[request.source],
        coordinates=COORDINATES[request.source],
        time_law="piecewise_constant_containing_interval",
    )
    metadata["versions"] = {
        "loader": __version__,
        "parser": request.source + "-text-v1",
        "converter": request.source + "-drivers-v1",
    }
    metadata["references"]["publication"] = {
        "omni": "https://omniweb.gsfc.nasa.gov/omniweb/html/ow_data.html",
        "ta15": "https://geo.phys.spbu.ru/~tsyganenko/TA15_Model_description.pdf",
        "celestrak": "https://celestrak.org/SpaceData/SpaceWx-format.php",
    }[request.source]
    metadata["quality"] = [{"source_records": sources, "conversion_quality": quality}]
    metadata["processing"] = [{"operation": "prepare_drivers", "request": request.specification()}]
    metadata["gt_profile"]["profile"] = "gtsimulation-0.4.1-driver-file-shapes"
    metadata["gt_profile"]["limitations"] += [
        "GT external-file integration is a separate stage",
        "Aggregate retrieval time is the oldest source; each snapshot has its own mode/time",
    ]
    if request.source == "ta15":
        metadata["gt_profile"]["limitations"] += [
            "Ancillary mask asserts finiteness only; GSW/GSE rotation is not performed"
        ]
    if request.source == "celestrak" and not request.strict_observed_window:
        metadata["gt_profile"]["limitations"] += [
            "Provider centered-81-day value retained; its complete observed window is unverified"
        ]
    declarations = [
        BundleFile("raw/" + name, s.body, "raw", "raw-bytes-v1") for name, s in snapshots
    ]
    declarations.append(
        BundleFile("canonical/drivers.npz", npz_bytes(arrays), "canonical", SCHEMAS[request.source])
    )
    if request.include_gt:
        for model in request.models:
            declarations.append(
                BundleFile(f"gt/{model}.npy", npy_bytes(rows), "gt", LEGACY_SCHEMAS[model])
            )
        if selected is not None:
            declarations.append(
                BundleFile(
                    "gt/space-weather.csv",
                    selected.encode("utf-8"),
                    "gt",
                    "space-weather-selection-v1",
                )
            )
    result = create_bundle(request.output_dir, declarations, metadata)
    from gtdataloader.services.driver_results import describe

    return describe(result["bundle"])
