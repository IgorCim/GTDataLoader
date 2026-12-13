"""Exact pinned acquisition; author archive and GT archive origins stay distinct."""

from datetime import datetime, timezone
import hashlib
from gtdataloader.bundle_types import BundleFile, SourceRecord
from gtdataloader.planetary_requests import normalize_planetary
from gtdataloader.planetary_profiles import (
    profile_for,
    PLANETARY_SCHEMA,
    MAX_SOURCE_BYTES,
    science,
    limitations,
    preparation,
)
from gtdataloader.errors import DriverDataError, SourceUnavailable
from gtdataloader.parsers.planetary import parse_planetary
from gtdataloader.converters.planetary import convert_planetary
from gtdataloader.converters.igrf import npz_bytes
from gtdataloader.storage.source_cache import SourceCache
from gtdataloader.services.bundles import bundle_metadata, create_bundle
from gtdataloader.validation.bundle import bounded_bytes
from gtdataloader.validation.planetary import validate_planetary_arrays


def fetch_planetary(request, *, cache=None):
    r = normalize_planetary(request)
    p = profile_for(r.model)

    def verify(body):
        if len(body) != p["size"] or hashlib.sha256(body).hexdigest() != p["sha256"]:
            raise DriverDataError(
                "Exact planetary source SHA/size mismatch; no latest or replacement fallback"
            )
        parse_planetary(body, p)
        return {"profile": p["id"], "static": True, "source_origin": p["origin"]}

    version = f"planetary-{p['id']}-pinned-v1"
    if r.input_file is not None:
        if not r.input_file.is_file():
            raise SourceUnavailable("Missing explicit planetary source: " + str(r.input_file))
        body = bounded_bytes(r.input_file, MAX_SOURCE_BYTES)
        record = SourceRecord(
            body,
            p["url"],
            r.input_file.as_uri(),
            version,
            datetime.now(timezone.utc).isoformat(),
            "local_import",
            p["sha256"],
            len(body),
            verify(body),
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
    arrays = convert_planetary(parse_planetary(record.body, p), p)
    validate_planetary_arrays(arrays)
    m = bundle_metadata(
        mode="gt_archive" if p["origin"] == "gt_archive" else record.mode,
        retrieved_at=record.retrieved_at,
        request_url=record.url,
        final_url=record.final_url,
        release=p["sha256"],
        model=p["name"],
    )
    m["model"].update(body=p["body"], component="internal", generation=p["sha256"])
    m["science"] = science(p)
    m["versions"].update(
        parser="planetary-pinned-text-v1", converter="planetary-resolved-prefix-v1"
    )
    m["references"] = {"publication": p["publication"], "license": p["license"]}
    m["quality"] = [
        {
            "source_records": [
                dict(
                    path="raw/" + p["filename"],
                    request_url=record.url,
                    final_url=record.final_url,
                    **{
                        k: getattr(record, k)
                        for k in ["version", "retrieved_at", "mode", "sha256", "size", "coverage"]
                    },
                )
            ]
        }
    ]
    m["processing"] = [preparation(p)]
    m["gt_profile"]["limitations"] = limitations(p)
    result = create_bundle(
        r.output_dir,
        [
            BundleFile("raw/" + p["filename"], record.body, "raw", "raw-bytes-v1"),
            BundleFile("canonical/planetary.npz", npz_bytes(arrays), "canonical", PLANETARY_SCHEMA),
        ],
        m,
    )
    from gtdataloader.services.planetary_results import describe_planetary

    return describe_planetary(result["bundle"])
