"""Independent checks of driver shapes, masks, frames, exports and CSV links."""

from datetime import datetime, timedelta
import csv
import io
import numpy as np

from gtdataloader.errors import BundleError
from gtdataloader.schemas import OMNI_DTYPE, TA15_DTYPE, MSIS_DTYPE

DRIVER_SCHEMAS = {
    "drivers-t96-hro-v1": "omni-hro",
    "drivers-omni-v1": "omni",
    "drivers-ta15-v1": "ta15",
    "drivers-msis-v1": "celestrak",
}
CSV_SCHEMA = "space-weather-selection-v1"
COORDINATES = {
    "omni-hro": "GSM",
    "omni": "GSM",
    "ta15": "GSW (IMF and tilt); GSE (velocity)",
    "celestrak": "not_applicable",
}
MODELS = {"omni": ["t89", "t96"], "ta15": ["t15b"], "celestrak": ["nrlmsis"]}
MODELS["omni-hro"] = ["t96"]
DRIVER_UNITS = {
    "omni": {"t89": "category 1..7", "Pdyn": "nPa", "Dst": "nT", "By": "nT", "Bz": "nT"},
    "ta15": {
        "Pdyn": "nPa",
        "By_GSW": "nT",
        "Bz_GSW": "nT",
        "B_index": "dimensionless",
        "tilt_GSW": "rad",
        "velocity_GSE": "km/s",
    },
    "celestrak": {"f107": "sfu", "f107a": "sfu", "ap": "index"},
}


def load_npz(body):
    with np.load(io.BytesIO(body), allow_pickle=False) as archive:
        return {key: archive[key] for key in archive.files}


def validate_arrays(body, schema):
    arrays = load_npz(body)
    if schema == "drivers-t96-hro-v1":
        from gtdataloader.integrations.gt_t96_hro import check_series
        def require(condition, message):
            if not condition:
                raise BundleError(message)
        return check_series(arrays, require)
    common = {"date": ("M8[s]", None)}
    source = DRIVER_SCHEMAS[schema]
    if source == "omni":
        fields = {
            "t89": ("i1", None),
            "t89_valid": ("?", None),
            "t96": ("f8", 4),
            "t96_valid": ("?", 4),
        }
    elif source == "ta15":
        fields = {
            "t15b": ("f8", 4),
            "imf_flag": ("i1", None),
            "sw_flag": ("i1", None),
            "tilt_gsw_rad": ("f8", None),
            "velocity_gse_km_s": ("f8", 3),
            "ancillary_finite": ("?", 4),
        }
    else:
        fields = {
            "f107": ("f8", None),
            "f107a": ("f8", None),
            "ap": ("f8", 7),
            "f107_valid": ("?", None),
            "f107a_valid": ("?", None),
            "ap_valid": ("?", 7),
            "center81_observed_window_verified": ("?", None),
        }
    expected = {**common, **fields}
    if set(arrays) != set(expected):
        raise BundleError("Unknown/incomplete canonical driver fields")
    dates = arrays["date"]
    n = len(dates) if dates.ndim else 0
    step = np.timedelta64(5, "m") if source == "ta15" else np.timedelta64(1, "h")
    if not n or n > 366 * 24 * (12 if source == "ta15" else 1):
        raise BundleError("Invalid driver row count")
    for key, (dtype, width) in expected.items():
        value = arrays[key]
        shape = (n,) if width is None else (n, width)
        if value.shape != shape or value.dtype != np.dtype(dtype):
            raise BundleError(f"Invalid canonical dtype/shape: {key}")
    if (
        np.any(np.isnat(dates))
        or np.any(dates.astype("int64") % int(step / np.timedelta64(1, "s")))
        or np.any(np.diff(dates) != step)
    ):
        raise BundleError("Driver times must be aligned, continuous and unique")
    if source == "omni":
        t89, mask = arrays["t89"], arrays["t89_valid"]
        if np.any((t89[mask] < 1) | (t89[mask] > 7)) or np.any(t89[~mask] != 0):
            raise BundleError("Invalid T89 values/mask placeholder")
        t96, mask = arrays["t96"], arrays["t96_valid"]
        limits = np.array([99.99, 99999, 999.9, 999.9])
        if (
            np.any(t96[~mask] != 0)
            or np.any(mask & (np.abs(t96) >= limits))
            or np.any(mask[:, 0] & (t96[:, 0] <= 0))
        ):
            raise BundleError("Invalid T96 values/mask placeholder")
    elif source == "ta15":
        values = arrays["t15b"]
        if (
            np.any(values[:, 0] <= 0)
            or np.any(values[:, 0] >= 99.99)
            or np.any(abs(values[:, 1:3]) >= 999.9)
            or np.any((values[:, 3] < 0) | (values[:, 3] > 2))
        ):
            raise BundleError("Invalid canonical TA15 drivers")
        if any(not np.all(np.isin(arrays[k], [1, 2])) for k in ["imf_flag", "sw_flag"]):
            raise BundleError("Invalid TA15 flags")
        extra = np.column_stack([arrays["tilt_gsw_rad"], arrays["velocity_gse_km_s"]])
        if np.any(extra[~arrays["ancillary_finite"]] != 0):
            raise BundleError("Invalid ancillary mask placeholders")
    else:
        for key in ["f107", "f107a", "ap"]:
            value = arrays[key]
            if (
                not np.all(arrays[key + "_valid"])
                or np.any(value > 400)
                or np.any(value < 0)
                or (key != "ap" and np.any(value == 0))
            ):
                raise BundleError("Invalid atmospheric values/mask")
    return {
        "start": np.datetime_as_string(dates[0], unit="s", timezone="UTC"),
        "end_exclusive": np.datetime_as_string(dates[-1] + step, unit="s", timezone="UTC"),
    }


def validate_weather_csv(body):
    try:
        reader = csv.DictReader(io.StringIO(body.decode("utf-8")))
        required = {
            "DATE",
            "F10.7_DATA_TYPE",
            "F10.7_OBS",
            "F10.7_OBS_CENTER81",
            "AP_AVG",
            *[f"AP{i}" for i in range(1, 9)],
        }
        if (
            not reader.fieldnames
            or len(set(reader.fieldnames)) != len(reader.fieldnames)
            or not required.issubset(reader.fieldnames)
        ):
            raise ValueError("Missing/duplicate CSV columns")
        days = {}
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("Invalid CSV record")
            day = datetime.fromisoformat(row["DATE"])
            if (
                day.time() != datetime.min.time()
                or day.tzinfo is not None
                or day in days
                or row["F10.7_DATA_TYPE"] != "OBS"
            ):
                raise ValueError("Invalid observed CSV date")
            for key in required - {"DATE", "F10.7_DATA_TYPE"}:
                value = float(row[key])
                if (
                    not np.isfinite(value)
                    or not 0 <= value <= 400
                    or (key.startswith("F10.7") and value == 0)
                ):
                    raise ValueError("Invalid CSV driver")
            days[day] = row
        if not days:
            raise ValueError("Empty selected CSV")
        return days
    except (ValueError, TypeError, KeyError, UnicodeError) as exc:
        raise BundleError("Invalid selected weather CSV") from exc


def _assert_equal(left, right, message):
    try:
        if left.dtype != right.dtype or left.shape != right.shape:
            raise AssertionError("dtype/shape mismatch")
        if left.dtype.names:
            for name in left.dtype.names:
                np.testing.assert_array_equal(left[name], right[name])
        else:
            np.testing.assert_array_equal(left, right)
    except AssertionError as exc:
        raise BundleError(message) from exc


def validate_links(manifest, payloads):
    products = [x for x in manifest["files"] if x["schema"] in DRIVER_SCHEMAS]
    if not products:
        return
    if len(products) != 1 or products[0]["role"] != "canonical":
        raise BundleError("One canonical driver product required")
    item = products[0]
    source = DRIVER_SCHEMAS[item["schema"]]
    a = load_npz(payloads[item["path"]])
    preparations = [
        x
        for x in manifest["processing"]
        if isinstance(x, dict) and x.get("operation") == "prepare_drivers"
    ]
    if len(preparations) != 1:
        raise BundleError("Driver request provenance missing/duplicated")
    request = preparations[0]["request"]
    models = request["models"]
    if (
        request["source"] != source
        or not isinstance(models, list)
        or not models
        or len(set(models)) != len(models)
        or any(x not in MODELS[source] for x in models)
    ):
        raise BundleError("Driver/source/model metadata mismatch")
    if (
        manifest["model"]["body"] != "Earth"
        or manifest["science"]["coordinates"] != COORDINATES[source]
    ):
        raise BundleError("Driver body/coordinate metadata mismatch")
    expected_units = DRIVER_UNITS[source] if source != "omni-hro" else {"Pdyn": "nPa", "Dst": "nT", "By": "nT", "Bz": "nT"}
    if manifest["science"]["units"] != expected_units:
        raise BundleError("Driver units do not match canonical schema")
    if manifest["science"]["time_law"] != "piecewise_constant_containing_interval":
        raise BundleError("Unknown driver selection rule")
    actual = validate_arrays(payloads[item["path"]], item["schema"])

    def time(value):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))

    if any(time(request[k]) != time(actual[k]) for k in ["start", "end_exclusive"]):
        raise BundleError("Driver request/time-axis mismatch")
    records = manifest["quality"][0]["source_records"]
    raw = {x["path"]: x for x in manifest["files"] if x["role"] == "raw"}
    if (
        not isinstance(records, list)
        or len(records) != len(raw)
        or {x["path"] for x in records} != set(raw)
    ):
        raise BundleError("Source snapshot list does not match raw files")
    for record in records:
        entry = raw[record["path"]]
        date = time(record["retrieved_at"])
        if (
            date.tzinfo is None
            or date.utcoffset().total_seconds() != 0
            or date > time(manifest["created_at"])
        ):
            raise BundleError("Invalid source retrieval timestamp")
        if (
            entry["sha256"] != record["sha256"]
            or entry["size"] != record["size"]
            or record["mode"]
            not in {"network", "validated_cache", "offline_replay", "local_import"}
        ):
            raise BundleError("Source snapshot hash/size/mode mismatch")
    if min(time(x["retrieved_at"]) for x in records) != time(manifest["origin"]["retrieved_at"]):
        raise BundleError("Aggregate retrieval timestamp mismatch")
    if (
        records[0]["request_url"] != manifest["origin"]["request_url"]
        or records[0]["final_url"] != manifest["origin"]["final_url"]
    ):
        raise BundleError("Primary source URL mismatch")
    if source == "omni-hro":
        from gtdataloader.integrations.gt_t96_hro import check_metadata, check_sources
        def require(condition, message):
            if not condition:
                raise BundleError(message)
        check_metadata(request, manifest["science"], require)
        check_sources(a, request, manifest, require)
        rows = None
    elif source == "omni":
        if "t89" in models and not np.all(a["t89_valid"]):
            raise BundleError("Selected T89 has missing data")
        if "t96" in models and not np.all(a["t96_valid"]):
            raise BundleError("Selected T96 has missing data")
        rows = np.zeros(len(a["date"]), dtype=OMNI_DTYPE)
        rows["date"] = a["date"]
        rows["T89_input"] = np.where(a["t89_valid"], a["t89"], -1)
        rows["T96_input"] = np.where(np.all(a["t96_valid"], axis=1)[:, None], a["t96"], np.nan)
    elif source == "ta15":
        if not request["allow_provider_interpolation"] and any(
            np.any(a[k] != 1) for k in ["imf_flag", "sw_flag"]
        ):
            raise BundleError("Provider interpolation not authorized")
        rows = np.empty(len(a["date"]), dtype=TA15_DTYPE)
        rows["date"] = a["date"]
        rows["T15B_input"] = a["t15b"]
        rows["imf_flag"] = a["imf_flag"]
        rows["sw_flag"] = a["sw_flag"]
    else:
        if not np.all(a["center81_observed_window_verified"] == request["strict_observed_window"]):
            raise BundleError("Centered-window provenance mismatch")
        rows = np.empty(len(a["date"]), dtype=MSIS_DTYPE)
        for key in rows.dtype.names:
            rows[key] = a[key]
    include_gt = request["include_gt"] or any(
        isinstance(x, dict) and x.get("operation") == "export_drivers" and x.get("target") == "gt"
        for x in manifest["processing"]
    )
    gt = [x for x in manifest["files"] if x["role"] == "gt"]
    expected = {f"gt/{m}.npy" for m in models} if include_gt else set()
    if source == "celestrak" and include_gt:
        expected.add("gt/space-weather.csv")
    if {x["path"] for x in gt} != expected:
        raise BundleError("Export files do not match selected products")
    file_records = {x["path"]: x for x in gt}
    for model in models if include_gt else []:
        if (
            file_records[f"gt/{model}.npy"]["schema"]
            != {
                "t89": "legacy-t89-v1",
                "t96": "legacy-t96-v1",
                "t15b": "legacy-ta15-v1",
                "nrlmsis": "legacy-msis-v1",
            }[model]
        ):
            raise BundleError("Exported schema does not match model")
        current = np.load(io.BytesIO(payloads[f"gt/{model}.npy"]), allow_pickle=False)
        _assert_equal(current, rows, "Canonical and GT arrays disagree")
    if source == "celestrak" and include_gt:
        if file_records["gt/space-weather.csv"]["schema"] != CSV_SCHEMA:
            raise BundleError("Incorrect weather selection schema")
        days = validate_weather_csv(payloads["gt/space-weather.csv"])
        first = time(actual["start"]).replace(tzinfo=None, hour=0) - timedelta(days=3)
        last = (time(actual["end_exclusive"]).replace(tzinfo=None) - timedelta(seconds=1)).replace(
            hour=0
        )
        expected_days = {first + timedelta(days=i) for i in range((last - first).days + 1)}
        if set(days) != expected_days:
            raise BundleError("Selected weather CSV coverage mismatch")
        for row in rows:
            stamp = datetime.fromisoformat(np.datetime_as_string(row["date"], unit="s"))
            day = stamp.replace(hour=0)

            def ap(hours):
                before = stamp - timedelta(hours=hours)
                return float(days[before.replace(hour=0)][f"AP{before.hour//3+1}"])

            expected_ap = [
                float(days[day]["AP_AVG"]),
                *[ap(h) for h in [0, 3, 6, 9]],
                sum(ap(h) for h in range(12, 34, 3)) / 8,
                sum(ap(h) for h in range(36, 58, 3)) / 8,
            ]
            if (
                row["f107"] != float(days[day - timedelta(days=1)]["F10.7_OBS"])
                or row["f107a"] != float(days[day]["F10.7_OBS_CENTER81"])
                or not np.allclose(row["ap"], expected_ap, rtol=0, atol=1e-12)
            ):
                raise BundleError("Weather CSV and GT indices disagree")
