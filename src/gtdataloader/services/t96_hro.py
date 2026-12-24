"""Verified acquisition and preparation of T96 HRO/HRO2 + hourly OMNI2 Dst."""

from datetime import datetime
from pathlib import Path

from gtdataloader import __version__
from gtdataloader.bundle_types import BundleFile
from gtdataloader.converters.driver_arrays import npz_bytes
from gtdataloader.converters.t96_hro import STEP, required_dst_hours, t96_arrays
from gtdataloader.errors import DriverDataError
from gtdataloader.integrations.gt_t96_hro import DST_ASSIGNMENT, SCHEMA, UNITS
from gtdataloader.parsers.omni import parse_year
from gtdataloader.parsers.omni_hro import read_hro
from gtdataloader.services.bundles import bundle_metadata, create_bundle
from gtdataloader.services.driver_fetch import _read_source
from gtdataloader.services.driver_results import describe
from gtdataloader.sources.omni import OMNI_BASE_URL
from gtdataloader.sources.omni_hro import BASE_URL, DATASET_DIRECTORY
from gtdataloader.storage.source_cache import SourceCache
from gtdataloader.t96_requests import normalize_t96
from gtdataloader.validation.bundle import MAX_FILE_BYTES


def fetch_t96_hro(request, *, cache=None):
    request = normalize_t96(request)
    cache = SourceCache(request.cache_dir) if cache is None else cache
    observations, hourly, snapshots = {}, {}, []
    for year in range(request.start.year, (request.end - STEP).year + 1):
        filename = f"omni_5min{year}.asc"
        url = f"{BASE_URL}{DATASET_DIRECTORY[request.dataset]}/{filename}"

        def verify_hro(body, year=year, filename=filename):
            selected = {}
            read_hro(body, filename, request.start, request.end, selected, expected_year=year)
            if not selected:
                raise DriverDataError(f"No requested HRO rows in {filename}")
            return dict(dataset=request.dataset, year=year, selected_slots=len(selected))

        record = _read_source(request, cache, url, filename,
                              f"nasa-omni-{request.dataset}-5min-ascii-v1/{year}", verify_hro, MAX_FILE_BYTES)
        read_hro(record.body, filename, request.start, request.end, observations, expected_year=year)
        snapshots.append((filename, record))

    required = required_dst_hours(request.start, request.end)
    for year in sorted({stamp.year for stamp in required}):
        filename = f"omni2_{year}.dat"
        url = f"{OMNI_BASE_URL}/{filename}"
        selected_hours = [stamp for stamp in required if stamp.year == year]

        def verify_dst(body, year=year, selected_hours=selected_hours):
            try:
                parsed = parse_year(body, year)
                for stamp in selected_hours:
                    if stamp not in parsed:
                        raise ValueError(f"Missing selected Dst at {stamp.isoformat()}Z")
                    # Enforce exact selected-hour availability, never a farther substitute.
                    value = parsed[stamp][2]
                    if not -99999 < value < 99999:
                        raise ValueError(f"Invalid selected Dst at {stamp.isoformat()}Z")
            except (ValueError, UnicodeError, OverflowError) as exc:
                raise DriverDataError("Invalid OMNI2 Dst source: " + str(exc)) from exc
            return dict(dataset="omni2", year=year, selected_dst_hours=len(selected_hours))

        record = _read_source(request, cache, url, filename, f"omni-annual-text-v1/{year}",
                              verify_dst, 8 * 1024 * 1024)
        hourly.update(parse_year(record.body, year))
        snapshots.append((filename, record))
    arrays = t96_arrays(request.start, request.end, observations, hourly)
    source_records = [dict(path="raw/" + name, request_url=r.url, final_url=r.final_url,
                           version=r.version, mode=r.mode, retrieved_at=r.retrieved_at,
                           sha256=r.sha256, size=r.size, coverage=r.coverage)
                      for name, r in snapshots]
    modes = {r.mode for _, r in snapshots}
    mode = ("network" if "network" in modes else "validated_cache" if "validated_cache" in modes
            else "offline_replay" if "offline_replay" in modes else "local_import")
    oldest = min((r.retrieved_at for _, r in snapshots),
                 key=lambda value: datetime.fromisoformat(value.replace("Z", "+00:00")))
    primary = snapshots[0][1]
    metadata = bundle_metadata(mode=mode, retrieved_at=oldest, request_url=primary.url,
                               final_url=primary.final_url, release=SCHEMA, model="t96")
    metadata["model"].update(body="Earth", component="external_drivers", generation=SCHEMA)
    span = dict(start=request.start.isoformat() + "Z", end_exclusive=request.end.isoformat() + "Z")
    metadata["coverage"] = dict(requested=span, actual=dict(span))
    metadata["science"].update(units=UNITS, coordinates="GSM",
                               time_law="piecewise_constant_containing_interval")
    metadata["versions"] = dict(loader=__version__, parser="nasa-omni-hro-and-omni2-v1", converter=SCHEMA)
    metadata["quality"] = [dict(source_records=source_records)]
    metadata["processing"] = [dict(operation="prepare_drivers", request=request.specification())]
    metadata["references"]["publication"] = "https://omniweb.gsfc.nasa.gov/html/ow_data.html"
    metadata["gt_profile"].update(profile="gtsimulation-t96-hro-v1", limitations=[
        "Requires the T96 HRO extension in GT companion 0.4.1+gtdl.2 or later",
        "Dst is hourly: nearest UTC hour label, ties at minute 30 choose earlier; no interpolation",
        "Minutes 35..55 use the next hour label, including across UTC day/year boundaries",
        "OMNI2 labels denote hour averages; assigning one to a five-minute slot is an explicit user-selected convention",
        "Not a causal real-time driver: the selected Dst may use the next hour",
        "HRO pressure and GSM IMF are retained; no GSW rotation or TA15 B-index calculation",
        "Numeric interoperability does not certify empirical field accuracy",
    ])
    files = [BundleFile("raw/" + name, record.body, "raw", "raw-bytes-v1") for name, record in snapshots]
    files.append(BundleFile("canonical/drivers.npz", npz_bytes(arrays), "canonical", SCHEMA))
    bundle = create_bundle(request.output_dir, files, metadata)
    return describe(bundle["bundle"])
