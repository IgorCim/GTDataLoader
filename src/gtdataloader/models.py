"""Internal source records, separate from exported scientific input arrays."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SourceFile:
    year: int
    filename: str
    url: str
    body: bytes
