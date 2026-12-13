"""NASA OMNI annual byte acquisition; parsing and science live elsewhere."""

from datetime import timedelta
from gtdataloader.models import SourceFile

OMNI_BASE_URL = "https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni"


def iter_annual(start, end, download, *, base_url, timeout, attempts):
    for year in range(start.year, (end - timedelta(hours=1)).year + 1):
        filename = f"omni2_{year}.dat"
        url = f"{base_url}/{filename}"
        yield SourceFile(year, filename, url, download(url, timeout, attempts))
