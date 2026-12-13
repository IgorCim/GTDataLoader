"""Read and validate the provider CSV column layout."""

import csv
import io


def read_csv(body):
    text = body.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    required = ["DATE", "F10.7_OBS", "F10.7_OBS_CENTER81", "F10.7_DATA_TYPE", "AP_AVG"] + [
        f"AP{i}" for i in range(1, 9)
    ]
    if not reader.fieldnames or not set(required) <= set(reader.fieldnames):
        raise ValueError("Invalid CelesTrak CSV header.")
    positions = {
        0: "DATE",
        20: "AP_AVG",
        24: "F10.7_OBS",
        26: "F10.7_DATA_TYPE",
        27: "F10.7_OBS_CENTER81",
    }
    positions.update({11 + i: f"AP{i}" for i in range(1, 9)})
    if any(
        (
            len(reader.fieldnames) <= i or reader.fieldnames[i] != name
            for i, name in positions.items()
        )
    ):
        raise ValueError("CelesTrak column order is incompatible with pymsis.")
    return (reader.fieldnames, reader)
