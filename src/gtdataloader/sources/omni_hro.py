"""Download explicit annual NASA OMNI HRO or HRO2 five-minute tables."""

from gtdataloader.errors import DriverDataError
from gtdataloader.parsers.omni_hro import read_hro
from gtdataloader.validation.bundle import MAX_FILE_BYTES


BASE_URL = "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni"
DATASET_DIRECTORY = {"hro": "", "hro2": "/modified"}


def acquire_omni_hro(cache, dataset, year, start, end, observations, *, offline, timeout):
    filename = f"omni_5min{year}.asc"
    url = f"{BASE_URL}{DATASET_DIRECTORY[dataset]}/{filename}"
    selected = {}

    def verify(body):
        read_hro(body, filename, start, end, selected, expected_year=year)
        if not selected:
            raise DriverDataError(f"NASA OMNI {dataset.upper()} {year} has no slots in the requested interval")
        return {"dataset": dataset, "year": year, "selected_slots": len(selected)}

    record = cache.acquire(
        url,
        f"nasa-omni-{dataset}-5min-ascii-v1/{year}",
        verifier=verify,
        offline=offline,
        timeout=timeout,
        max_bytes=MAX_FILE_BYTES,
    )
    observations.update(selected)
    return filename, record
