"""Additional author-documented TA15 columns; the legacy parser stays unchanged."""

from datetime import datetime, timedelta

from gtdataloader.parsers.ta15 import parse_ta15


def parse_full(body, year):
    records = parse_ta15(body, year)
    ancillary = {}
    for line in body.decode("ascii").splitlines():
        if not line.strip():
            continue
        fields = line.split()
        y, d, h, m = map(int, fields[:4])
        stamp = datetime(y, 1, 1) + timedelta(days=d - 1, hours=h, minutes=m)
        ancillary[stamp] = [float(fields[15]), *[float(fields[i]) for i in [7, 8, 9]]]
    return records, ancillary
