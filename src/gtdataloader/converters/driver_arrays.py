"""Canonical driver arrays with explicit masks, retaining the legacy exports."""

from datetime import timedelta
import io
import numpy as np

from gtdataloader.converters.tsyganenko import allocate_omni, populate_omni, assemble_ta15
from gtdataloader.schemas import KP_CODES, OMNI_DTYPE, TA15_DTYPE, MSIS_DTYPE


def npy_bytes(rows):
    stream = io.BytesIO()
    np.save(stream, rows, allow_pickle=False)
    return stream.getvalue()


def npz_bytes(arrays):
    stream = io.BytesIO()
    np.savez(stream, **arrays)
    return stream.getvalue()


def omni_arrays(start, end, records, models):
    count = int((end - start).total_seconds() // 3600)
    rows = allocate_omni(count)
    for model in models:
        populate_omni(rows, count, start, records, model.removeprefix("t"))
    raw = np.array([records[start + timedelta(hours=i)] for i in range(count)], dtype=np.float64)
    kp = raw[:, 0]
    values = raw[:, 1:]
    kp_valid = np.isfinite(kp) & np.isin(kp, list(KP_CODES))
    mask = np.isfinite(values) & (np.abs(values) < [99.99, 99999, 999.9, 999.9])
    mask[:, 0] &= values[:, 0] > 0
    canonical = {
        "date": rows["date"],
        "t89": np.where(kp_valid, rows["T89_input"], 0).astype(np.int8),
        "t89_valid": kp_valid,
        "t96": np.where(mask, values, 0),
        "t96_valid": mask,
    }
    return canonical, rows


def ta15_arrays(start, end, records, full, allow_interpolated):
    rows = assemble_ta15(start, end, records, allow_interpolated)
    stamps = [start + timedelta(minutes=5 * i) for i in range(len(rows))]
    ancillary = np.array([full[x] for x in stamps], dtype=np.float64)
    finite = np.isfinite(ancillary)
    ancillary = np.where(finite, ancillary, 0)
    # Documentation: IMF/tilt are GSW, velocity is GSE; no rotation is invented.
    arrays = {
        "date": rows["date"],
        "t15b": rows["T15B_input"],
        "imf_flag": rows["imf_flag"],
        "sw_flag": rows["sw_flag"],
        "tilt_gsw_rad": ancillary[:, 0],
        "velocity_gse_km_s": ancillary[:, 1:],
        "ancillary_finite": finite,
    }
    return arrays, rows


def atmosphere_arrays(rows, window_verified):
    return {
        "date": rows["date"],
        "f107": rows["f107"],
        "f107a": rows["f107a"],
        "ap": rows["ap"],
        "f107_valid": np.ones(len(rows), dtype=bool),
        "f107a_valid": np.ones(len(rows), dtype=bool),
        "ap_valid": np.ones((len(rows), 7), dtype=bool),
        "center81_observed_window_verified": np.full(len(rows), window_verified, dtype=bool),
    }


def legacy_rows(source, arrays):
    n = len(arrays["date"])
    rows = np.empty(
        n, dtype={"omni": OMNI_DTYPE, "ta15": TA15_DTYPE, "celestrak": MSIS_DTYPE}[source]
    )
    rows["date"] = arrays["date"]
    if source == "omni":
        rows["T89_input"] = np.where(arrays["t89_valid"], arrays["t89"], -1)
        rows["T96_input"] = np.where(
            arrays["t96_valid"].all(axis=1)[:, None], arrays["t96"], np.nan
        )
    elif source == "ta15":
        rows["T15B_input"] = arrays["t15b"]
        rows["imf_flag"] = arrays["imf_flag"]
        rows["sw_flag"] = arrays["sw_flag"]
    else:
        for key in ["f107", "f107a", "ap"]:
            rows[key] = arrays[key]
    return rows
