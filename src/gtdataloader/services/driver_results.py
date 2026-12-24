"""Verified public results, previews, selection and offline GT driver export."""

from dataclasses import replace
from datetime import datetime, timezone
import io
from pathlib import Path
import numpy as np

from gtdataloader import __version__
from gtdataloader.bundle_types import BundleFile
from gtdataloader.converters.driver_arrays import legacy_rows, npy_bytes
from gtdataloader.converters.msis import select_observed_csv
from gtdataloader.errors import RequestError, DriverDataError
from gtdataloader.parsers.space_weather import read_csv
from gtdataloader.services.bundles import create_bundle
from gtdataloader.validation.bundle import (
    inspect as inspect_metadata,
    bounded_bytes,
    MAX_FILE_BYTES,
)
from gtdataloader.validation.drivers import DRIVER_SCHEMAS, load_npz
from gtdataloader.requests import ALIASES, FetchRequest


def _driver(checked):
    manifest = checked["metadata"]
    products = [x for x in manifest["files"] if x["schema"] in DRIVER_SCHEMAS]
    if not products:
        return None
    item = products[0]
    root = Path(checked["bundle"])
    request = next(
        x["request"]
        for x in manifest["processing"]
        if isinstance(x, dict) and x.get("operation") == "prepare_drivers"
    )
    arrays = load_npz(bounded_bytes(root / item["path"], MAX_FILE_BYTES))
    return request, arrays, item


def describe(bundle):
    checked = inspect_metadata(bundle)
    content = _driver(checked)
    if content is None:
        return checked
    request, arrays, item = content
    root = Path(checked["bundle"])
    products = []
    for model in request["models"]:
        exported = root / f"gt/{model}.npy"
        products.append(
            {
                "model": model,
                "rows": len(arrays["date"]),
                "canonical_file": str(root / item["path"]),
                "gt_input_file": str(exported) if exported.is_file() else None,
            }
        )
    result = {
        **{k: v for k, v in checked.items() if k != "metadata"},
        "source": request["source"],
        "products": products,
        "coverage": checked["metadata"]["coverage"],
        "limitations": checked["metadata"]["gt_profile"]["limitations"],
        "source_records": checked["metadata"]["quality"][0]["source_records"],
    }
    if request["source"] == "omni-hro":
        result.update(omni_dataset=request["dataset"], dst_policy=request["dst_policy"],
                      requires_gt_companion="0.4.1+gtdl.2")
    return result


def _json_value(value):
    if isinstance(value, np.datetime64):
        return np.datetime_as_string(value, unit="s", timezone="UTC")
    if isinstance(value, np.ndarray):
        return [_json_value(x) for x in value]
    if isinstance(value, np.generic):
        return value.item()
    return value


def inspect(bundle, *, rows=0):
    if type(rows) is not int or not 0 <= rows <= 1000:
        raise RequestError("rows must be 0..1000")
    checked = inspect_metadata(bundle)
    if not rows:
        return checked
    content = _driver(checked)
    if content is not None:
        _, arrays, _ = content
        checked["head"] = [
            {key: _json_value(value[i]) for key, value in arrays.items()}
            for i in range(min(rows, len(arrays["date"])))
        ]
        checked["products"] = describe(bundle)["products"]
    else:
        checked["head"] = []
    return checked


def select_inputs(bundle, model, at):
    try:
        model = ALIASES[model.lower()]
    except (AttributeError, KeyError) as exc:
        raise RequestError("Unknown driver model") from exc
    checked = inspect_metadata(bundle)
    content = _driver(checked)
    if content is None:
        raise DriverDataError("Bundle does not contain canonical drivers")
    request, arrays, _ = content
    if model not in request["models"]:
        raise DriverDataError("Model was not selected in this bundle")
    try:
        stamp = datetime.fromisoformat(at.replace("Z", "+00:00")) if isinstance(at, str) else at
        if not isinstance(stamp, datetime):
            raise ValueError("Expected ISO timestamp")
        if stamp.tzinfo is not None:
            stamp = stamp.astimezone(timezone.utc).replace(tzinfo=None)
        value = np.datetime64(stamp, "us")
    except (ValueError, TypeError) as exc:
        raise RequestError("Invalid selection timestamp") from exc
    dates = arrays["date"]
    step = np.timedelta64(5, "m") if request["source"] in {"ta15", "omni-hro"} else np.timedelta64(1, "h")
    if value < dates[0] or value >= dates[-1] + step:
        raise DriverDataError("Timestamp outside bundle coverage")
    index = int(np.searchsorted(dates, value, side="right") - 1)
    keys = {
        "t89": ["t89"],
        "t96": ["t96"],
        "t15b": [
            "t15b",
            "tilt_gsw_rad",
            "velocity_gse_km_s",
            "ancillary_finite",
            "imf_flag",
            "sw_flag",
        ],
        "nrlmsis": ["f107", "f107a", "ap", "center81_observed_window_verified"],
    }[model]
    if request["source"] == "omni-hro":
        keys = [*keys, "dst_time"]
    return {
        "model": model,
        "date": _json_value(dates[index]),
        "end_exclusive": _json_value(dates[index] + step),
        "values": {key: _json_value(arrays[key][index]) for key in keys},
        "coordinates": checked["metadata"]["science"]["coordinates"],
        "units": checked["metadata"]["science"]["units"],
        "gt_certified": False,
    }


def convert(request, input_path):
    if not isinstance(request, FetchRequest):
        raise RequestError("convert requires FetchRequest")
    if request.offline or request.input_dir is not None or request.input_file is not None:
        raise RequestError("convert receives its explicit input path separately")
    from gtdataloader.services.driver_fetch import fetch

    path = Path(input_path)
    return fetch(
        replace(request, input_dir=path) if path.is_dir() else replace(request, input_file=path)
    )


def export(bundle, output_dir, *, target="gt"):
    if target != "gt":
        raise RequestError("Stage 3 exports driver arrays to target gt only")
    checked = inspect_metadata(bundle)
    content = _driver(checked)
    if content is None:
        raise DriverDataError("Export requires a supported canonical driver bundle")
    request, arrays, _ = content
    if request["source"] == "omni-hro":
        raise RequestError("Five-minute T96 requires prepare-gt; legacy hourly export is not supported")
    manifest = checked["metadata"]
    root = Path(checked["bundle"])
    declarations = [
        BundleFile(x["path"], root / x["path"], x["role"], x["schema"])
        for x in manifest["files"]
        if x["role"] != "gt"
    ]
    rows = legacy_rows(request["source"], arrays)
    from gtdataloader.services.driver_fetch import LEGACY_SCHEMAS

    for model in request["models"]:
        declarations.append(
            BundleFile(f"gt/{model}.npy", npy_bytes(rows), "gt", LEGACY_SCHEMAS[model])
        )
    if request["source"] == "celestrak":
        record = manifest["quality"][0]["source_records"][0]
        fields, records = read_csv(bounded_bytes(root / record["path"], MAX_FILE_BYTES))
        start = datetime.fromisoformat(request["start"].removesuffix("Z"))
        end = datetime.fromisoformat(request["end_exclusive"].removesuffix("Z"))
        selected = select_observed_csv(fields, records, start, end, clock=datetime)
        declarations.append(
            BundleFile(
                "gt/space-weather.csv", selected.encode("utf-8"), "gt", "space-weather-selection-v1"
            )
        )
    metadata = {
        key: value
        for key, value in manifest.items()
        if key not in {"schema", "id", "created_at", "files"}
    }
    metadata["origin"] = {
        **metadata["origin"],
        "mode": "offline_replay",
        "reference_bundle": manifest["id"],
    }
    metadata["versions"] = {**metadata["versions"], "loader": __version__}
    metadata["processing"] = [
        *metadata["processing"],
        {
            "operation": "export_drivers",
            "target": "gt",
            "source_manifest_sha256": checked["manifest_sha256"],
        },
    ]
    result = create_bundle(output_dir, declarations, metadata)
    return describe(result["bundle"])
