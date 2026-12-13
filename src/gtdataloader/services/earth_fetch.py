"""Pinned Earth source -> immutable raw + numeric scientific model bundle."""

from datetime import datetime, timezone
import hashlib
from gtdataloader.bundle_types import BundleFile, SourceRecord
from gtdataloader.earth_requests import normalize_earth
from gtdataloader.earth_profiles import (
    profile_for,
    EARTH_SCHEMA,
    MAX_SOURCE_BYTES,
    science,
    limitations,
)
from gtdataloader.errors import DriverDataError, SourceUnavailable
from gtdataloader.parsers.earth import parse_earth
from gtdataloader.converters.earth import convert_earth
from gtdataloader.converters.igrf import npz_bytes
from gtdataloader.storage.source_cache import SourceCache
from gtdataloader.services.bundles import bundle_metadata, create_bundle
from gtdataloader.validation.bundle import bounded_bytes
from gtdataloader.validation.earth import validate_earth_arrays, preparation


def fetch_earth(request, *, cache=None):
    r = normalize_earth(request)
    p = profile_for(r.source, r.component)

    def verify(body):
        if len(body) != p["size"] or hashlib.sha256(body).hexdigest() != p["sha256"]:
            raise DriverDataError(
                "Exact Earth source SHA/size mismatch; no latest or replacement fallback"
            )
        parse_earth(body, p)
        return {"profile": p["id"], "validity_source_year_closed": p["closed"]}

    version = f"earth-{p['id']}-primary-v1"
    if r.input_file is not None:
        if not r.input_file.is_file():
            raise SourceUnavailable("Missing explicit Earth source: " + str(r.input_file))
        body = bounded_bytes(r.input_file, MAX_SOURCE_BYTES)
        coverage = verify(body)
        record = SourceRecord(
            body,
            p["url"],
            r.input_file.as_uri(),
            version,
            datetime.now(timezone.utc).isoformat(),
            "local_import",
            p["sha256"],
            len(body),
            coverage,
        )
    else:
        cache = SourceCache(r.cache_dir) if cache is None else cache
        record = cache.acquire(
            p["url"],
            version,
            verifier=verify,
            offline=r.offline,
            timeout=r.timeout,
            max_bytes=MAX_SOURCE_BYTES,
        )
    parsed = parse_earth(record.body, p)
    arrays, error = convert_earth(parsed, p)
    validate_earth_arrays(arrays)
    m = bundle_metadata(
        mode=record.mode,
        retrieved_at=record.retrieved_at,
        request_url=record.url,
        final_url=record.final_url,
        release=f"{p['model']}-{p['version']}/{p['component']}",
        model=p["model"],
    )
    m["model"].update(body="Earth", component=p["component"], generation=p["version"])
    m["science"] = science(p)
    m["versions"].update(parser="earth-primary-text-v1", converter="earth-bspline-v1")
    m["references"] = {"publication": p["publication"], "license": None}
    m["quality"] = [
        {
            "source_records": [
                dict(
                    path="raw/" + p["filename"],
                    **{
                        k: getattr(record, k)
                        for k in ["version", "retrieved_at", "mode", "sha256", "size", "coverage"]
                    },
                    request_url=record.url,
                    final_url=record.final_url,
                )
            ]
        }
    ]
    m["processing"] = [preparation(p, parsed["comments"], error)]
    m["gt_profile"]["limitations"] = limitations(p)
    result = create_bundle(
        r.output_dir,
        [
            BundleFile("raw/" + p["filename"], record.body, "raw", "raw-bytes-v1"),
            BundleFile("canonical/earth.npz", npz_bytes(arrays), "canonical", EARTH_SCHEMA),
        ],
        m,
    )
    from gtdataloader.services.earth_results import describe_earth

    return describe_earth(result["bundle"])
