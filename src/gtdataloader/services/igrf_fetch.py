"""Orchestrate exact IGRF source -> strict parser -> immutable numeric bundle."""

from datetime import datetime, timezone
import hashlib
from gtdataloader import __version__
from gtdataloader.bundle_types import BundleFile, SourceRecord
from gtdataloader.converters.igrf import npz_bytes
from gtdataloader.errors import SourceUnavailable
from gtdataloader.gauss_requests import normalize_igrf
from gtdataloader.gauss_types import IGRF_SCHEMA, IGRF_MAX_BYTES, IGRF_SCIENCE
from gtdataloader.parsers.igrf import parse_igrf
from gtdataloader.services.bundles import bundle_metadata, create_bundle
from gtdataloader.sources.igrf import URLS, PUBLICATION
from gtdataloader.storage.source_cache import SourceCache
from gtdataloader.validation.bundle import bounded_bytes
from gtdataloader.validation.gauss import validate_igrf_arrays


def verify_igrf_source(body, generation):
    arrays = parse_igrf(body, generation)
    validate_igrf_arrays(arrays)
    return {
        "generation": generation,
        "validity_decimal_year_closed": [1900.0, float(arrays["sv_interval"][1])],
        "coefficient_count": 195,
    }


def acquire_igrf_source(cache, generation, *, offline, timeout):
    return cache.acquire(
        URLS[generation],
        f"igrf{generation}-table-v1",
        verifier=lambda body: verify_igrf_source(body, generation),
        offline=offline,
        timeout=timeout,
        max_bytes=IGRF_MAX_BYTES,
    )


def fetch_igrf(request, *, cache=None):
    request = normalize_igrf(request)
    generation = request.generation
    url = URLS[generation]
    filename = f"igrf{generation}coeffs.txt"
    version = f"igrf{generation}-table-v1"

    if request.input_file is not None:
        path = request.input_file
        if not path.is_file():
            raise SourceUnavailable("Missing explicit IGRF source: " + str(path))
        body = bounded_bytes(path, IGRF_MAX_BYTES)
        coverage = verify_igrf_source(body, generation)
        record = SourceRecord(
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
    else:
        cache = SourceCache(request.cache_dir) if cache is None else cache
        record = acquire_igrf_source(
            cache, generation, offline=request.offline, timeout=request.timeout
        )
    arrays = parse_igrf(record.body, generation)
    metadata = bundle_metadata(
        mode=record.mode,
        retrieved_at=record.retrieved_at,
        request_url=record.url,
        final_url=record.final_url,
        release=f"IGRF-{generation}",
        model="IGRF",
    )
    metadata["model"].update(body="Earth", component="core", generation=str(generation))
    metadata["science"] = dict(IGRF_SCIENCE)
    metadata["versions"] = {
        "loader": __version__,
        "parser": "igrf-noaa-text-v1",
        "converter": "igrf-linear-sv-v1",
    }
    metadata["quality"] = [
        {
            "source_records": [
                {
                    "path": "raw/" + filename,
                    "request_url": record.url,
                    "final_url": record.final_url,
                    "version": record.version,
                    "retrieved_at": record.retrieved_at,
                    "mode": record.mode,
                    "sha256": record.sha256,
                    "size": record.size,
                    "coverage": record.coverage,
                }
            ]
        }
    ]
    metadata["processing"] = [
        {
            "operation": "prepare_igrf",
            "generation": generation,
            "validity_decimal_year_closed": [1900.0, float(arrays["sv_interval"][1])],
            "coefficient_order": "g10,g11,h11,g20,...",
            "presence": "formal degree; published truncation zeros retained; missing rows forbidden",
        }
    ]
    metadata["references"]["publication"] = PUBLICATION
    metadata["gt_profile"]["limitations"] = [
        "GT public external-file integration remains stage 10",
        "Canonical numeric arrays are safe to read with allow_pickle=False",
        "IGRF is a main-field model; conversion accuracy is not physical model uncertainty",
        "Local-import provenance records import time, not a verified upstream retrieval",
    ]
    result = create_bundle(
        request.output_dir,
        [
            BundleFile("raw/" + filename, record.body, "raw", "raw-bytes-v1"),
            BundleFile("canonical/igrf.npz", npz_bytes(arrays), "canonical", IGRF_SCHEMA),
        ],
        metadata,
    )
    from gtdataloader.services.igrf_results import describe_igrf

    return describe_igrf(result["bundle"])
