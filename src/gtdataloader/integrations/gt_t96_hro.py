"""Standalone T96 HRO numeric contract; also vendored into the GT companion.

Only NumPy is required. Source acquisition and the field model are independent.
The chosen Dst timestamp is part of the immutable numeric payload.
"""

import numpy as np


SCHEMA = "drivers-t96-hro-v1"
SOURCE = "omni-hro"
DST_POLICY = "nearest-hour-tie-earlier-v1"
UNITS = {"Pdyn": "nPa", "Dst": "nT", "By": "nT", "Bz": "nT"}
DST_ASSIGNMENT = dict(
    policy=DST_POLICY, source="omni2", source_step_seconds=3600,
    maximum_offset_seconds=1800, tie_break="earlier",
    label_convention="OMNI2-hour-bin-start-UTC", uses_next_hour_after_minute=30,
)


def check_series(a, require):
    fields = {"date": ("M8[s]", None), "t96": ("f8", 4),
              "t96_valid": ("?", 4), "dst_time": ("M8[s]", None)}
    require(set(a) == set(fields), "Incomplete or unknown T96 HRO array members")
    dates = a["date"]
    n = len(dates) if dates.ndim == 1 else 0
    require(0 < n <= 366 * 24 * 12, "Invalid T96 HRO row count")
    for key, (dtype, width) in fields.items():
        require(a[key].dtype == np.dtype(dtype) and a[key].shape == ((n,) if width is None else (n, width)),
                "Invalid T96 HRO shape or dtype: " + key)
    require(not np.any(np.isnat(dates)) and not np.any(dates.astype("i8") % 300)
            and np.all(np.diff(dates) == np.timedelta64(300, "s")), "Invalid T96 HRO time grid")
    require(np.all(a["t96_valid"]) and np.all(np.isfinite(a["t96"]))
            and np.all(a["t96"][:, 0] > 0)
            and np.all(np.abs(a["t96"]) < [99.99, 99999, 999.9, 999.9]), "Missing or invalid T96 HRO values")
    seconds = dates.astype("i8")
    expected = (seconds // 3600 + (seconds % 3600 > 1800)) * 3600
    require(not np.any(np.isnat(a["dst_time"]))
            and np.array_equal(a["dst_time"].astype("i8"), expected), "Incorrect nearest-hour Dst assignment")
    # Repeated uses of one source hour must retain exactly the same measured Dst.
    same_hour = np.diff(expected) == 0
    require(np.all(np.diff(a["t96"][:, 1])[same_hour] == 0),
            "Inconsistent Dst for the same OMNI2 hour")
    return dict(start=np.datetime_as_string(dates[0], unit="s", timezone="UTC"),
                end_exclusive=np.datetime_as_string(dates[-1] + np.timedelta64(300, "s"), unit="s", timezone="UTC"))


def check_metadata(request, science, require):
    require(request.get("source") == SOURCE and request.get("models") == ["t96"]
            and request.get("dataset") in {"hro", "hro2"}
            and request.get("dst_policy") == DST_POLICY and request.get("include_gt") is False,
            "Invalid T96 HRO request or Dst policy")
    require(science.get("coordinates") == "GSM" and science.get("units") == UNITS
            and request.get("dst_assignment") == DST_ASSIGNMENT, "Invalid T96 HRO science metadata")


def check_sources(a, request, manifest, require):
    """Bind the declared dataset to the actual preserved NASA request URLs."""
    directory = "/modified" if request["dataset"] == "hro2" else ""
    hro_years = np.unique(a["date"].astype("M8[Y]").astype("i8") + 1970).tolist()
    dst_years = np.unique(a["dst_time"].astype("M8[Y]").astype("i8") + 1970).tolist()
    expected = {
        f"raw/omni_5min{year}.asc": f"https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni{directory}/omni_5min{year}.asc"
        for year in hro_years
    }
    expected.update({
        f"raw/omni2_{year}.dat": f"https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2_{year}.dat"
        for year in dst_years
    })
    quality = manifest.get("quality")
    require(type(quality) is list and len(quality) > 0 and type(quality[0]) is dict,
            "Missing T96 HRO source provenance")
    records = quality[0].get("source_records")
    require(type(records) is list and len(records) == len(expected)
            and all(type(row) is dict for row in records), "Incorrect T96 HRO source records")
    require({row.get("path") for row in records} == set(expected), "Incorrect T96 HRO source inventory")
    for record in records:
        require(record.get("request_url") == expected[record["path"]], "T96 HRO source URL/dataset mismatch")
