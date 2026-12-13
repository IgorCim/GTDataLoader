"""Strict bounded readers for PDS MOD, Langlais author gzip, and GT text.

The latter is not standard SHC. Signed h indices must not be interpreted as a
sign change of the coefficient. Uppercase PDS G/H describe external sources.
"""

import gzip
import io
import re
import numpy as np
from gtdataloader.errors import DriverDataError
from gtdataloader.planetary_profiles import MAX_SOURCE_BYTES, MAX_EXPANDED_BYTES
from gtdataloader.gauss_types import natural_indices

NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
MOD_ROW = re.compile(
    r"\s*([0-9]+)\s+("
    + NUMBER
    + r")\s+\(("
    + NUMBER
    + r")\) ([ghGH])(.{2})(.{2})(?:\s+("
    + NUMBER
    + r"))?\s*"
)


def parse_planetary(body, p):
    if not isinstance(body, bytes) or not 0 < len(body) <= MAX_SOURCE_BYTES:
        raise DriverDataError("Invalid bounded planetary source")
    try:
        if p["format"] == "langlais-gzip":
            with gzip.GzipFile(fileobj=io.BytesIO(body)) as stream:
                decoded = stream.read(MAX_EXPANDED_BYTES + 1)
            if len(decoded) > MAX_EXPANDED_BYTES:
                raise ValueError("Expanded planetary source exceeds limit")
        else:
            decoded = body
        lines = decoded.decode("ascii").splitlines()
        nmax = p["source_degree"]
        wanted = [(int(n), int(m), int(k)) for n, m, k in zip(*natural_indices(nmax))]
        internal = {}
        external = {}

        def add(n, m, kind, token, target):
            if (
                (n, m, kind) in target
                or not 1 <= n <= (1 if target is external else nmax)
                or not 0 <= m <= n
                or kind
                and m == 0
            ):
                raise ValueError("Duplicate or invalid harmonic index")
            if re.fullmatch(NUMBER, token) is None:
                raise ValueError("Invalid numeric token")
            value = float(token)
            if not np.isfinite(value):
                raise ValueError("Nonfinite coefficient")
            target[n, m, kind] = value

        if p["format"] == "pds-mod":
            if (
                not re.match(r"\s*" + str(nmax) + r"\s", lines[0])
                or "JUPITER" not in lines[0]
                or re.search(r"RJ=\s*71,492\.", lines[0]) is None
            ):
                raise ValueError("PDS header degree/body/radius mismatch")
            for ordinal, line in enumerate(lines[1:], 1):
                row = MOD_ROW.fullmatch(line)
                if row is None or int(row[1]) != ordinal:
                    raise ValueError("PDS row format or sequence mismatch")
                add(
                    int(row[5]),
                    int(row[6]),
                    int(row[4].lower() == "h"),
                    row[2],
                    external if row[4].isupper() else internal,
                )
            if set(external) != (
                {(1, 0, 0), (1, 1, 0), (1, 1, 1)} if p["external_degree"] else set()
            ):
                raise ValueError("Missing PDS external degree-1 coefficients")
        elif p["format"] == "langlais-gzip":
            if (
                lines[0] != "2018 134"
                or "ref surface =3393.5 km" not in lines[1]
                or lines[2].strip() != "internal coefficients"
                or lines[3].split() != ["n", "m", "g", "h"]
            ):
                raise ValueError("Langlais author header mismatch")
            for line in lines[4:]:
                row = line.split()
                if len(row) not in {3, 4}:
                    raise ValueError("Langlais column count")
                n, m = int(row[0]), int(row[1])
                if len(row) != (4 if m else 3):
                    raise ValueError("Langlais h column")
                add(n, m, 0, row[2], internal)
                if m:
                    add(n, m, 1, row[3], internal)
        elif p["format"] == "gt-text":
            numeric = [x for x in lines if x.strip() and not x.startswith("#")]
            if float(numeric.pop(0)) != p["gt_epoch_label"]:
                raise ValueError("GT archive epoch label mismatch")
            actual = []
            for line in numeric:
                row = line.split()
                if len(row) == 4:
                    label, row = row[0], row[1:]
                    if label not in {"g", "h"} or (label == "h") != (int(row[1]) < 0):
                        raise ValueError("GT g/h signed index mismatch")
                elif len(row) != 3:
                    raise ValueError("GT archive columns")
                n, signed_m = int(row[0]), int(row[1])
                k = int(signed_m < 0)
                m = abs(signed_m)
                add(n, m, k, row[2], internal)
                actual.append((n, m, k))
            if actual != wanted:
                raise ValueError("GT archive natural order mismatch")
        else:
            raise ValueError("Unknown exact planetary source format")
        if set(internal) != set(wanted):
            raise ValueError("Missing internal coefficients; zeros must be explicit")
        if p["model"] in {"cassini11", "cassini11plus"} and any(
            v != 0 for (n, m, k), v in internal.items() if m
        ):
            raise ValueError("Cassini axisymmetry mismatch")
        return dict(
            source_values=np.array([internal[x] for x in wanted], dtype="<f8"),
            external_values=np.array(
                [external[x] for x in [(1, 0, 0), (1, 1, 0), (1, 1, 1)]] if external else [],
                dtype="<f8",
            ),
        )
    except (
        ValueError,
        UnicodeError,
        IndexError,
        KeyError,
        OverflowError,
        OSError,
        EOFError,
    ) as exc:
        raise DriverDataError("Invalid exact planetary coefficient format: " + str(exc)) from exc
