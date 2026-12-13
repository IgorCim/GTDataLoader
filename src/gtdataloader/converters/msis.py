"""Observed weather selection and isolated pymsis input preparation."""

from datetime import timedelta
import csv
import io
import numpy as np


def select_observed_csv(fieldnames, records, start, end, *, clock):
    first = start.replace(hour=0) - timedelta(days=3)
    last = (end - timedelta(seconds=1)).replace(hour=0)
    selected = {}
    for row in records:
        day = clock.fromisoformat(row["DATE"])
        if not first <= day <= last:
            continue
        if day in selected:
            raise ValueError("Duplicate space-weather date.")
        if row["F10.7_DATA_TYPE"] != "OBS":
            raise ValueError(f"Non-observed space weather at {day.date()}.")
        solar = [float(row[k]) for k in ("F10.7_OBS", "F10.7_OBS_CENTER81")]
        ap = [float(row[k]) for k in ["AP_AVG"] + [f"AP{i}" for i in range(1, 9)]]
        if (
            not np.all(np.isfinite(solar + ap))
            or not all((0 < x <= 400 for x in solar))
            or (not all((0 <= x <= 400 for x in ap)))
        ):
            raise ValueError(f"Invalid space-weather drivers at {day.date()}.")
        selected[day] = row
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    if any((day not in selected for day in days)):
        raise ValueError("Missing space-weather day or required 57-hour history.")
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows((selected[day] for day in days))
    return out.getvalue()


def prepare_indices(selected_csv, start, end, output_path, *, run, executable, source):
    return run(
        [
            executable,
            "-c",
            source,
            str(selected_csv),
            start.isoformat(),
            end.isoformat(),
            str(output_path),
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
