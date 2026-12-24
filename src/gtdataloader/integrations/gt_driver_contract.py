"""Numeric driver protocol shared by the independent producer and GT reader."""

from datetime import datetime, timezone
import numpy as np
from .gt_io import load_package, require

PROFILES = {
    "T89": ("drivers-omni-v1", "GSM", 3600),
    "T96": ("drivers-omni-v1", "GSM", 3600),
    "T15B": ("drivers-ta15-v1", "GSW", 300),
    "NRLMSIS": ("drivers-msis-v1", "GEO", 3600),
}


def driver_profile(model, schema=None):
    if model == "T96" and schema == "drivers-t96-hro-v1":
        return schema, "GSM", 300
    return PROFILES[model]


def driver_identity(model):
    require(type(model) is str and model in PROFILES, "Unsupported external driver model")
    return dict(
        family="drivers",
        model=model,
        component="atmosphere" if model == "NRLMSIS" else "external",
        version=None,
        body="Earth",
        radius_km=6371.2,
        normalization="not_applicable",
        frame=PROFILES[model][1],
    )


def utc_date(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(isinstance(value, datetime), "Expected a UTC date")
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def driver_time(arrays, step):
    dates = arrays["date"]
    return dict(
        kind="containing-interval",
        start_utc=np.datetime_as_string(dates[0], unit="s", timezone="UTC"),
        end_exclusive_utc=np.datetime_as_string(
            dates[-1] + np.timedelta64(step, "s"), unit="s", timezone="UTC"
        ),
        step_seconds=step,
    )


def checked_drivers(package, model):
    """Check the complete time series and its exact original canonical binding."""
    require(package.manifest["identity"] == driver_identity(model), "Driver identity mismatch")
    schema, frame, step = driver_profile(model, package.manifest["payload"]["schema"])
    require(package.manifest["payload"]["schema"] == schema, "Wrong canonical driver schema")
    candidates = [
        x
        for x in package.source_manifest["files"]
        if x["role"] == "canonical" and x["schema"] == schema
    ]
    require(len(candidates) == 1, "Expected one original canonical driver series")
    require(
        package.bodies["input.npz"] == package.bodies["source/" + candidates[0]["path"]],
        "Driver payload differs from original canonical data",
    )
    requests = [
        x["request"]
        for x in package.source_manifest["processing"]
        if x.get("operation") == "prepare_drivers"
    ]
    require(
        len(requests) == 1 and model.lower() in requests[0]["models"],
        "Model was not prepared in source bundle",
    )
    expected_source = {"T89": "omni", "T96": "omni", "T15B": "ta15", "NRLMSIS": "celestrak"}[model]
    hro = schema == "drivers-t96-hro-v1"
    if hro:
        expected_source = "omni-hro"
    require(requests[0]["source"] == expected_source, "Wrong driver source")
    coordinates = {
        "omni-hro": "GSM",
        "omni": "GSM",
        "ta15": "GSW (IMF and tilt); GSE (velocity)",
        "celestrak": "not_applicable",
    }
    require(
        package.source_manifest["science"]["coordinates"] == coordinates[expected_source],
        "Wrong original driver frame",
    )
    a = package.arrays
    fields = {"date": ("M8[s]", None)}
    if hro:
        fields.update(t96=("f8", 4), t96_valid=("?", 4), dst_time=("M8[s]", None))
    elif model in {"T89", "T96"}:
        fields.update(t89=("i1", None), t89_valid=("?", None), t96=("f8", 4), t96_valid=("?", 4))
    elif model == "T15B":
        fields.update(
            t15b=("f8", 4),
            imf_flag=("i1", None),
            sw_flag=("i1", None),
            tilt_gsw_rad=("f8", None),
            velocity_gse_km_s=("f8", 3),
            ancillary_finite=("?", 4),
        )
    else:
        fields.update(
            f107=("f8", None),
            f107a=("f8", None),
            ap=("f8", 7),
            f107_valid=("?", None),
            f107a_valid=("?", None),
            ap_valid=("?", 7),
            center81_observed_window_verified=("?", None),
        )
    require(set(a) == set(fields), "Incomplete or unknown driver members")
    dates = a["date"]
    count = len(dates) if dates.ndim == 1 else 0
    require(0 < count <= 366 * 86400 // step, "Invalid driver count")
    for key, (dtype, width) in fields.items():
        v = a[key]
        require(
            v.dtype == np.dtype(dtype)
            and v.shape == ((count,) if width is None else (count, width)),
            "Invalid driver shape or dtype: " + key,
        )
        if v.dtype.kind == "f":
            require(np.all(np.isfinite(v)), "Nonfinite driver value")
    require(
        not np.any(np.isnat(dates))
        and not np.any(dates.astype("i8") % step)
        and np.all(np.diff(dates) == np.timedelta64(step, "s")),
        "Invalid driver time grid",
    )
    require(package.manifest["time"] == driver_time(a, step), "Incorrect half-open time coverage")
    if hro:
        from .gt_t96_hro import check_series, check_metadata, check_sources
        check_series(a, require)
        check_metadata(requests[0], package.source_manifest["science"], require)
        check_sources(a, requests[0], package.source_manifest, require)
    if model == "T89":
        require(
            np.all(a["t89_valid"]) and np.all((a["t89"] >= 1) & (a["t89"] <= 7)),
            "Missing/invalid T89 category",
        )
    elif model == "T96":
        require(
            np.all(a["t96_valid"])
            and np.all(a["t96"][:, 0] > 0)
            and np.all(np.abs(a["t96"]) < [99.99, 99999, 999.9, 999.9]),
            "Missing/invalid T96 driver",
        )
    elif model == "T15B":
        v = a["t15b"]
        require(
            np.all(a["ancillary_finite"]) and np.all(abs(a["tilt_gsw_rad"]) <= np.pi / 2),
            "T15B requires actual GSW tilt and all GSE velocity components",
        )
        require(
            np.all(a["velocity_gse_km_s"][:, 0] < 0),
            "T15B requires sunward-frame incoming solar wind",
        )
        require(
            np.all((v[:, 0] > 0) & (v[:, 0] < 99.99))
            and np.all(abs(v[:, 1:3]) < 999.9)
            and np.all((v[:, 3] >= 0) & (v[:, 3] <= 2)),
            "Invalid T15B drivers",
        )
        require(
            all(np.all(np.isin(a[k], [1, 2])) for k in ["imf_flag", "sw_flag"]),
            "Invalid provider quality flag",
        )
    else:
        require(
            np.all(a["center81_observed_window_verified"]),
            "NRLMSIS requires a verified observed 81-day window",
        )
        for key in ["f107", "f107a", "ap"]:
            require(
                np.all(a[key + "_valid"])
                and np.all(a[key] <= 400)
                and np.all(a[key] >= 0)
                and (key == "ap" or np.all(a[key] > 0)),
                "Invalid atmospheric inputs",
            )
    # The model owns a numeric snapshot; later filesystem writes cannot replace it.
    for value in a.values():
        value.setflags(write=False)
    return package


def load_drivers(filename, model):
    return checked_drivers(load_package(filename, family="drivers"), model)


def driver_index(package, date):
    stamp = np.datetime64(utc_date(date), "us")
    a = package.arrays
    step = package.manifest["time"]["step_seconds"]
    require(
        a["date"][0] <= stamp < a["date"][-1] + np.timedelta64(step, "s"),
        "Date outside half-open driver coverage",
    )
    return int(np.searchsorted(a["date"], stamp, side="right") - 1)


def atmospheric_values(f107, f107a, ap, geomagnetic_activity):
    require(
        type(geomagnetic_activity) is int and geomagnetic_activity in {-1, 1},
        "Explicit atmosphere requires geomagnetic_activity=1 (daily) or -1 (storm-time)",
    )
    try:
        f, fa = np.asarray(f107, dtype=float), np.asarray(f107a, dtype=float)
        aps = np.asarray(ap, dtype=float)
    except (ValueError, TypeError) as exc:
        raise ValueError("Invalid complete atmospheric tuple") from exc
    require(
        f.size == 1 and fa.size == 1 and aps.size == 7,
        "Provide f107, f107a and all seven Ap values",
    )
    require(
        np.all(np.isfinite(f)) and np.all(np.isfinite(fa)) and np.all(np.isfinite(aps)),
        "Nonfinite atmospheric tuple",
    )
    require(
        0 < f.item() <= 400 and 0 < fa.item() <= 400 and np.all((aps >= 0) & (aps <= 400)),
        "Atmospheric tuple outside supported bounds",
    )
    return np.array([f.item()]), np.array([fa.item()]), aps.copy().reshape(1, 7)
