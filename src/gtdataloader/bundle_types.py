"""Explicit inputs to the versioned common bundle writer."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BundleFile:
    path: str
    content: bytes | Path
    role: str
    schema: str


@dataclass(frozen=True)
class SourceRecord:
    body: bytes
    url: str
    final_url: str
    version: str
    retrieved_at: str
    mode: str
    sha256: str
    size: int
    coverage: dict


ORIGIN_MODES = frozenset(
    {"network", "validated_cache", "offline_replay", "local_import", "gt_archive", "generated"}
)
BUNDLE_SCHEMA = "gtdataloader-bundle-v1"
VALIDATION_SCHEMA = "gtdataloader-validation-v1"
NUMERIC_SCHEMAS = frozenset(
    {
        "numeric-npy-v1",
        "numeric-npz-v1",
        "legacy-t89-v1",
        "legacy-t96-v1",
        "legacy-ta15-v1",
        "legacy-msis-v1",
    }
)

NUMERIC_SCHEMAS = NUMERIC_SCHEMAS | {
    "drivers-omni-v1",
    "drivers-t96-hro-v1",
    "drivers-ta15-v1",
    "drivers-msis-v1",
    "gauss-igrf-v1",
    "gauss-snapshot-v1",
    "gauss-shc-v1",
    "gauss-shc-snapshot-v1",
    "gauss-planetary-v1",
    "ionosphere-mio-v1",
    "jf12-unit-grid-v1",
    "gauss-earth-v1",
    "gauss-earth-snapshot-v1",
}
