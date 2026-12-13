"""Acquire an exact official MIO product through existing verified cache policies."""

from datetime import datetime, timezone
import hashlib
from gtdataloader.bundle_types import BundleFile, SourceRecord
from gtdataloader.mio_requests import normalize_mio
from gtdataloader.mio_profiles import (
    profile_for,
    MIO_SCHEMA,
    MAX_SOURCE_BYTES,
    science,
    limitations,
    preparation,
)
from gtdataloader.errors import DriverDataError, SourceUnavailable
from gtdataloader.parsers.mio import parse_mio
from gtdataloader.converters.mio import convert_mio
from gtdataloader.converters.igrf import npz_bytes
from gtdataloader.storage.source_cache import SourceCache
from gtdataloader.services.bundles import bundle_metadata, create_bundle
from gtdataloader.validation.bundle import bounded_bytes
from gtdataloader.validation.mio import validate_mio_arrays


def fetch_mio(request, *, cache=None):
    r = normalize_mio(request)
    p = profile_for(r.model)

    def verify(body):
        if len(body) != p["size"] or hashlib.sha256(body).hexdigest() != p["sha256"]:
            raise DriverDataError(
                "Exact MIO source SHA/size mismatch; no latest or replacement fallback"
            )
        parse_mio(body, p)
        return {"profile": p["id"], "full_mio": True}

    version = f"mio-{p['id']}-pinned-v1"
    if r.input_file is not None:
        if not r.input_file.is_file():
            raise SourceUnavailable("Missing explicit MIO source: " + str(r.input_file))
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
    arrays = convert_mio(parse_mio(record.body, p), p)
    validate_mio_arrays(arrays)
    m = bundle_metadata(
        mode=record.mode,
        retrieved_at=record.retrieved_at,
        request_url=record.url,
        final_url=record.final_url,
        release=p["sha256"],
        model=p["name"],
    )
    m["model"].update(
        body="Earth", component="ionosphere-primary-and-induced", generation=p["sha256"]
    )
    m["science"] = science(p)
    m["versions"].update(parser="swarm-ascii-mio-v1", converter="lossless-full-mio-v1")
    m["references"] = dict(publication=p["publication"], license=p["license"])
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
            BundleFile("canonical/mio.npz", npz_bytes(arrays), "canonical", MIO_SCHEMA),
        ],
        m,
    )
    from gtdataloader.services.mio_results import describe_mio

    return describe_mio(result["bundle"])
