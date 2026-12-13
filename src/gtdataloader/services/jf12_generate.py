"""Synthetic-source orchestration, following preflight resource and schema limits."""

from datetime import datetime, timezone
import hashlib
from gtdataloader.bundle_types import BundleFile
from gtdataloader.jf12_requests import normalize_jf12
from gtdataloader.jf12_profiles import (
    JF12_SCHEMA,
    PARAMETERS,
    ALGORITHM,
    recipe_bytes,
    science,
    limitations,
    preparation,
)
from gtdataloader.jf12_math import realize
from gtdataloader.converters.jf12 import convert_jf12
from gtdataloader.converters.igrf import npz_bytes
from gtdataloader.validation.jf12 import validate_jf12_arrays
from gtdataloader.services.bundles import bundle_metadata, create_bundle


def generate_jf12(request):
    r = normalize_jf12(request)
    a = convert_jf12(realize({key: getattr(r, key) for key in PARAMETERS}), r)
    stats = validate_jf12_arrays(a)
    raw = recipe_bytes(a)
    m = bundle_metadata(
        mode="generated",
        retrieved_at=datetime.now(timezone.utc).isoformat(),
        release=hashlib.sha256(raw).hexdigest(),
        model="JF12mod",
    )
    m["model"].update(body="Galaxy", component="unit-turbulence", generation=ALGORITHM)
    m["science"] = science()
    m["versions"].update(parser="jf12-generation-recipe-v1", converter=ALGORITHM)
    m["references"] = dict(
        publication="https://doi.org/10.1088/2041-8205/761/1/L11",
        license="GPL-3.0-only derived GT generator; upstream attribution retained",
    )
    m["processing"] = [preparation(a)]
    m["quality"] = [{"statistics": stats}]
    m["gt_profile"]["limitations"] = limitations()
    result = create_bundle(
        r.output_dir,
        [
            BundleFile("raw/generation.json", raw, "raw", "raw-bytes-v1"),
            BundleFile("canonical/jf12.npz", npz_bytes(a), "canonical", JF12_SCHEMA),
        ],
        m,
    )
    from gtdataloader.services.jf12_results import describe_jf12

    return describe_jf12(result["bundle"])
