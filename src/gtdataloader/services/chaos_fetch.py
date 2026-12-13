"""Exact immutable CHAOS releases -> complete SHC -> numeric B-spline bundle."""

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
from gtdataloader import __version__
from gtdataloader.bundle_types import BundleFile, SourceRecord
from gtdataloader.chaos_profiles import PROFILES, PUBLICATIONS, LICENSES, SCIENCE
from gtdataloader.chaos_requests import normalize_chaos
from gtdataloader.converters.igrf import npz_bytes
from gtdataloader.converters.shc import reconstruct_shc
from gtdataloader.errors import DriverDataError, SourceUnavailable
from gtdataloader.parsers.shc import parse_shc
from gtdataloader.services.bundles import bundle_metadata, create_bundle
from gtdataloader.shc_types import SHC_SCHEMA, MAX_SHC_BYTES
from gtdataloader.storage.source_cache import SourceCache
from gtdataloader.validation.bundle import bounded_bytes
from gtdataloader.validation.shc import validate_shc_arrays


def fetch_chaos(request, *, cache=None):
    request = normalize_chaos(request)
    v, c = request.version, request.component
    p = PROFILES[v, c]
    filename = f"CHAOS-{v}_{c}.shc"
    source_version = f"chaos-{v}-{c}-shc-v1"

    def verify(body):
        if len(body) != p["size"] or hashlib.sha256(body).hexdigest() != p["sha256"]:
            raise DriverDataError(
                "Exact CHAOS release SHA/size mismatch; no replacement or latest fallback"
            )
        parsed = parse_shc(body)
        blocks = parsed["blocks"]
        return {
            "version": v,
            "component": c,
            "degree_ranges": [[int(b["parameters"][0]), int(b["parameters"][1])] for b in blocks],
            "validity_mjd2000_closed": (
                [
                    float(max((b["times"][0] - 2000) * 365.25 for b in blocks)),
                    float(min((b["times"][-1] - 2000) * 365.25 for b in blocks)),
                ]
                if c == "core"
                else None
            ),
        }

    if request.input_file is not None:
        path = request.input_file
        if not path.is_file():
            raise SourceUnavailable("Missing explicit CHAOS source: " + str(path))
        body = bounded_bytes(path, MAX_SHC_BYTES)
        coverage = verify(body)
        record = SourceRecord(
            body,
            p["url"],
            path.as_uri(),
            source_version,
            datetime.now(timezone.utc).isoformat(),
            "local_import",
            hashlib.sha256(body).hexdigest(),
            len(body),
            coverage,
        )
    else:
        cache = SourceCache(request.cache_dir) if cache is None else cache
        record = cache.acquire(
            p["url"],
            source_version,
            verifier=verify,
            offline=request.offline,
            timeout=request.timeout,
            max_bytes=MAX_SHC_BYTES,
        )
    parsed = parse_shc(record.body)
    a, errors = reconstruct_shc(parsed, v, c)
    validate_shc_arrays(a)
    metadata = bundle_metadata(
        mode=record.mode,
        retrieved_at=record.retrieved_at,
        request_url=record.url,
        final_url=record.final_url,
        release=f"CHAOS-{v}/{c}",
        model="CHAOS",
    )
    metadata["model"].update(body="Earth", component=c, generation=v)
    metadata["science"] = deepcopy(SCIENCE)
    metadata["science"].update(
        time_law="bspline_order_6" if c == "core" else "constant",
        source_degrees={"min": 1 if c == "core" else 21, "max": 20 if c == "core" else 185},
    )
    metadata["versions"].update(parser="chaos-shc-text-v1", converter="shc-bspline-v1")
    metadata["references"] = {"publication": PUBLICATIONS[v], "license": LICENSES[v]}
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
            "operation": "prepare_chaos",
            "version": v,
            "component": c,
            "source_time_scale": "decimal_year_365.25_to_MJD2000",
            "validity_mjd2000_closed": record.coverage["validity_mjd2000_closed"],
            "comments": parsed["comments"],
            "max_snapshot_fit_error_nt": errors,
            "fit_atol_nt": 1e-5,
        }
    ]
    metadata["gt_profile"]["limitations"] = [
        "Public GT Gauss external-file integration remains stage 10",
        "Core is an order-6 B-spline, not a linear epoch table; no extrapolation",
        "SHC printed time precision differs from MAT endpoints by fractions of a second",
        "Static contains degrees 21..185 only; it has no forecast time interval",
        "Exact source files and source time scale are fixed; local import time is not upstream retrieval proof",
    ]
    result = create_bundle(
        request.output_dir,
        [
            BundleFile("raw/" + filename, record.body, "raw", "raw-bytes-v1"),
            BundleFile("canonical/chaos.npz", npz_bytes(a), "canonical", SHC_SCHEMA),
        ],
        metadata,
    )
    from gtdataloader.services.chaos_results import describe_chaos

    return describe_chaos(result["bundle"])
