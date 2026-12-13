"""Deterministic synthetic input files for reproducible CLI acceptance; never production."""

import argparse
import csv
from datetime import datetime, timedelta
import io
import json
from pathlib import Path

HEADER = "DATE,BSRN,ND,KP1,KP2,KP3,KP4,KP5,KP6,KP7,KP8,KP_SUM,AP1,AP2,AP3,AP4,AP5,AP6,AP7,AP8,AP_AVG,CP,C9,ISN,F10.7_OBS,F10.7_ADJ,F10.7_DATA_TYPE,F10.7_OBS_CENTER81,F10.7_OBS_LAST81,F10.7_ADJ_CENTER81,F10.7_ADJ_LAST81".split(
    ","
)


def omni(start=datetime(2023, 10, 15), hours=24, *, kp=23, pressure=2.3, dst=-25, by=4, bz=-3):
    lines = []
    for i in range(hours):
        stamp = start + timedelta(hours=i)
        fields = ["0"] * 57
        values = {
            0: stamp.year,
            1: stamp.timetuple().tm_yday,
            2: stamp.hour,
            38: kp,
            28: pressure,
            40: dst,
            15: by,
            16: bz,
        }
        for key, value in values.items():
            fields[key] = str(value)
        lines.append(" ".join(fields))
    return ("\n".join(lines) + "\n").encode("ascii")


def ta15(start=datetime(2023, 1, 1, 0, 30), slots=12, *, flag=1, bindex=0.3):
    lines = []
    for i in range(slots):
        stamp = start + timedelta(minutes=5 * i)
        fields = [
            stamp.year,
            stamp.timetuple().tm_yday,
            stamp.hour,
            stamp.minute,
            -1,
            4,
            -2,
            -600,
            -20,
            -10,
            2,
            100000,
            -20,
            flag,
            flag,
            -0.4,
            1.8,
            0.6,
            bindex,
        ]
        lines.append(" ".join(map(str, fields)))
    return ("\n".join(lines) + "\n").encode("ascii")


def weather(*, full_window=False):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=HEADER)
    writer.writeheader()
    start = datetime(2024, 8, 1) if full_window else datetime(2024, 9, 7)
    for i in range(81 if full_window else 5):
        row = dict.fromkeys(HEADER, "0")
        row["DATE"] = (start + timedelta(days=i)).date().isoformat()
        row.update(
            {
                "F10.7_OBS": "100" if full_window else str(100 + i),
                "F10.7_OBS_CENTER81": "100" if full_window else "110",
                "F10.7_DATA_TYPE": "OBS",
                "AP_AVG": "1" if full_window else str(i + 1),
            }
        )
        for k in range(1, 9):
            row[f"AP{k}"] = "1" if full_window else str(i * 8 + k)
        writer.writerow(row)
    return stream.getvalue().encode("ascii")


def write(output):
    root = Path(output).resolve()
    root.mkdir(parents=True, exist_ok=False)
    (root / "SYNTHETIC_TEST_DATA_ONLY.txt").write_text(
        "Synthetic fixtures; no provider download; not scientific inputs.\n", encoding="utf-8"
    )
    for name, body in {
        "omni2_2023.dat": omni(),
        "2023_OMNI_5m_with_TA15_drivers.dat": ta15(),
        "SW-Last5Years.csv": weather(),
        "SW-All.csv": weather(),
    }.items():
        (root / name).write_bytes(body)
    strict = root / "strict"
    strict.mkdir()
    for name in ["SW-All.csv", "SW-Last5Years.csv"]:
        (strict / name).write_bytes(weather(full_window=True))
    return root


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps({"mode": "synthetic_fixture", "directory": str(write(args.output))}))
