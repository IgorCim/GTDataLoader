"""Preserved legacy validation/parsing rules; no I/O beyond explicit file reads."""

import numpy as np
from gtdataloader.schemas import TA15_DTYPE, MSIS_DTYPE


def load_inputs(path, model):
    """Read numeric NPY drivers, rejecting unsafe or incomplete model inputs."""
    model = str(model)
    if model not in ("89", "96"):
        raise ValueError("External OMNI inputs support T89/T96 only.")
    data = np.load(path, allow_pickle=False)
    if not isinstance(data, np.ndarray):
        data.close()
        raise ValueError("Expected an NPY array.")
    column = "T89_input" if model == "89" else "T96_input"
    if data.ndim != 1 or len(data) == 0 or (not data.dtype.names):
        raise ValueError("Expected a nonempty structured input array.")
    if not {"date", column}.issubset(data.dtype.names):
        raise ValueError("Missing date or model input column.")
    dates = data["date"]
    if dates.dtype.kind != "M" or np.any(np.isnat(dates)):
        raise ValueError("Invalid input timestamps.")
    if np.any(dates != dates.astype("datetime64[h]")):
        raise ValueError("Expected whole UTC hours.")
    if np.any(np.diff(dates) != np.timedelta64(1, "h")):
        raise ValueError("Input hours must be sorted, unique and continuous.")
    values = data[column]
    expected = (len(data),) if model == "89" else (len(data), 4)
    if values.shape != expected or values.dtype.kind not in "iuf":
        raise ValueError("Invalid model input dimensions or type.")
    values = values.astype(np.float64)
    if not np.all(np.isfinite(values)):
        raise ValueError("Nonfinite model drivers.")
    if model == "89":
        if np.any((values < 1) | (values > 7) | (values != np.floor(values))):
            raise ValueError("T89 activity bins must be integers 1..7.")
    elif (
        np.any(values[:, 0] <= 0)
        or np.any(values[:, 0] >= 99.99)
        or np.any(np.abs(values[:, 1]) >= 99999)
        or np.any(np.abs(values[:, 2:]) >= 999.9)
    ):
        raise ValueError("Invalid T96 drivers or OMNI fill values.")
    return data


def load_ta15_inputs(path):
    rows = np.load(path, allow_pickle=False)
    if not isinstance(rows, np.ndarray):
        rows.close()
        raise ValueError("Expected NPY array.")
    if rows.ndim != 1 or not len(rows) or rows.dtype != TA15_DTYPE:
        raise ValueError("Invalid TA15 input schema.")
    dates = rows["date"]
    v = rows["T15B_input"]
    if (
        np.any(np.isnat(dates))
        or np.any(dates.astype("int64") % 300)
        or np.any(np.diff(dates) != np.timedelta64(5, "m"))
    ):
        raise ValueError("TA15 slots must be sorted, unique and continuous.")
    if (
        not np.all(np.isfinite(v))
        or np.any(v[:, 0] <= 0)
        or np.any(v[:, 0] >= 99.99)
        or np.any(abs(v[:, 1:3]) >= 999.9)
        or np.any(v[:, 3] < 0)
        or np.any(v[:, 3] > 2)
    ):
        raise ValueError("Missing TA15 drivers or B-index outside GT range 0..2.")
    if any((not np.all(np.isin(rows[k], [1, 2])) for k in ("imf_flag", "sw_flag"))):
        raise ValueError("Invalid TA15 quality flags.")
    return rows


def load_atmosphere_inputs(path):
    rows = np.load(path, allow_pickle=False)
    if not isinstance(rows, np.ndarray):
        rows.close()
        raise ValueError("Expected NPY array.")
    if rows.ndim != 1 or not len(rows) or rows.dtype != MSIS_DTYPE:
        raise ValueError("Invalid atmospheric input schema.")
    dates = rows["date"]
    if (
        np.any(np.isnat(dates))
        or np.any(dates != dates.astype("datetime64[h]"))
        or np.any(np.diff(dates) != np.timedelta64(1, "h"))
    ):
        raise ValueError("Atmospheric hours must be sorted, unique and continuous.")
    for key in ("f107", "f107a", "ap"):
        values = rows[key]
        if (
            not np.all(np.isfinite(values))
            or np.any(values > 400)
            or np.any(values < 0)
            or (key != "ap" and np.any(values == 0))
        ):
            raise ValueError("Invalid atmospheric drivers.")
    return rows
