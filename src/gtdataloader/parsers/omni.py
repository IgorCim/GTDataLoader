"""Preserved legacy validation/parsing rules; no I/O beyond explicit file reads."""

from datetime import datetime, timedelta


def parse_year(body, year):
    records = {}
    for number, line in enumerate(body.decode("ascii").splitlines(), 1):
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) not in (55, 56, 57):
            raise ValueError(f"Invalid OMNI record at line {number}: {len(fields)} fields.")
        try:
            record_year, day, hour = map(int, fields[:3])
            timestamp = datetime(record_year, 1, 1) + timedelta(days=day - 1, hours=hour)
            values = [float(fields[i]) for i in (38, 28, 40, 15, 16)]
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"Invalid OMNI values at line {number}.") from exc
        if record_year != year or day < 1 or (not 0 <= hour <= 23) or (timestamp.year != year):
            raise ValueError(f"Invalid OMNI date at line {number}.")
        if timestamp in records:
            raise ValueError(f"Duplicate OMNI timestamp: {timestamp}.")
        records[timestamp] = values
    if not records:
        raise ValueError("Empty OMNI response.")
    return records
