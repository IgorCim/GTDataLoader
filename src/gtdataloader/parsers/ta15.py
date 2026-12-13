"""Preserved legacy validation/parsing rules; no I/O beyond explicit file reads."""

from datetime import datetime, timedelta


def parse_ta15(body, year):
    records = {}
    for number, line in enumerate(body.decode("ascii").splitlines(), 1):
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 19:
            raise ValueError(f"Invalid TA15 record at line {number}.")
        y, d, h, m = map(int, fields[:4])
        stamp = datetime(y, 1, 1) + timedelta(days=d - 1, hours=h, minutes=m)
        if y != year or d < 1 or stamp.year != y or (not 0 <= h < 24) or (not 0 <= m < 60) or m % 5:
            raise ValueError("Invalid TA15 timestamp.")
        if stamp in records:
            raise ValueError("Duplicate TA15 timestamp.")
        values = [float(fields[i]) for i in (16, 5, 6, 18)]
        flags = [int(fields[i]) for i in (13, 14)]
        records[stamp] = (values, flags)
    if not records:
        raise ValueError("Empty TA15 response.")
    return records
