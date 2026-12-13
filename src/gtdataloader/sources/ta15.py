"""TA15 annual byte acquisition with the original provider-size bound."""

from datetime import timedelta
from gtdataloader.models import SourceFile

TA15_BASE_URL = "https://geo.phys.spbu.ru/~tsyganenko/models/ta15"
COMPATIBILITY = (
    "TA15 source IMF is GSW (30-minute trailing averages). This addon prepares "
    "inputs only; coordinate handling and model execution belong to GT."
)


def iter_annual(start, end, download, *, base_url, timeout, attempts):
    for year in range(start.year, (end - timedelta(seconds=1)).year + 1):
        filename = f"{year}_OMNI_5m_with_TA15_drivers.dat"
        url = f"{base_url}/{filename}"
        body = download(url, timeout, attempts, max_bytes=32 * 1024 * 1024)
        yield SourceFile(year, filename, url, body)
