"""Read every bounded SHC block, signed m and all original samples/comments."""

import re
import numpy as np
from gtdataloader.errors import DriverDataError
from gtdataloader.shc_types import (
    MAX_SHC_BYTES,
    MAX_SHC_BLOCKS,
    MAX_SHC_ELEMENTS,
    MAX_SHC_TOTAL_ELEMENTS,
    block_indices,
)

INTEGER = re.compile(r"-?(?:0|[1-9][0-9]*)\Z")
NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z")


def parse_shc(body):
    if not isinstance(body, bytes) or not 0 < len(body) <= MAX_SHC_BYTES:
        raise DriverDataError("SHC source exceeds bounded nonempty byte profile")
    try:
        text = body.decode("ascii")
    except UnicodeError as exc:
        raise DriverDataError("SHC coefficient profile requires ASCII") from exc
    tokens = []
    comments = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            comments.append(line)
        else:
            tokens.extend(line.split())
    index = 0
    blocks = []
    degrees = set()
    total = 0

    def take(count):
        nonlocal index
        if index + count > len(tokens):
            raise DriverDataError("Truncated SHC block")
        cells = tokens[index : index + count]
        index += count
        return cells

    def integer():
        value = take(1)[0]
        if INTEGER.fullmatch(value) is None:
            raise DriverDataError("SHC header/index must be integer")
        return int(value)

    def numbers(count):
        values = take(count)
        if any(NUMBER.fullmatch(v) is None for v in values):
            raise DriverDataError("Invalid SHC numeric token")
        array = np.array([float(v) for v in values], dtype="<f8")
        if not np.all(np.isfinite(array)):
            raise DriverDataError("Nonfinite SHC numeric value")
        return array

    while index < len(tokens):
        if len(blocks) >= MAX_SHC_BLOCKS:
            raise DriverDataError("Too many SHC blocks for profile v1")
        nmin, nmax, count, order, step = [integer() for _ in range(5)]
        if not 1 <= nmin <= nmax <= 185 or not 1 <= count <= 1024 or not 1 <= order <= 6:
            raise DriverDataError("Unsupported SHC degree/time/order bounds")
        if (order == 1 and step != 0) or (
            order > 1 and (step != order - 1 or count < order or (count - 1) % step)
        ):
            raise DriverDataError("Incomplete SHC knot interval or invalid N_step")
        if degrees.intersection(range(nmin, nmax + 1)):
            raise DriverDataError("Overlapping degrees across SHC blocks")
        n, m, kind = block_indices(nmin, nmax)
        elements = count * len(n)
        total += elements
        if elements > MAX_SHC_ELEMENTS or total > MAX_SHC_TOTAL_ELEMENTS:
            raise DriverDataError("SHC numeric allocation profile exceeded")
        times = numbers(count)
        if np.any(np.diff(times) <= 0) or np.any(times < 1800) or np.any(times > 2200):
            raise DriverDataError(
                "SHC times must be finite strictly increasing decimal years in profile"
            )
        samples = np.empty((count, len(n)), dtype="<f8")
        for i, (degree, order_m, which) in enumerate(zip(n, m, kind)):
            a, b = integer(), integer()
            if a != degree or b != (-int(order_m) if which else int(order_m)):
                raise DriverDataError(
                    "SHC missing/duplicate/invalid coefficient or non-natural order"
                )
            samples[:, i] = numbers(count)
        blocks.append(
            {
                "parameters": np.array([nmin, nmax, count, order, step], dtype="<i4"),
                "n": n,
                "m": m,
                "kind": kind,
                "times": times,
                "samples": samples,
                "presence": np.ones(len(n), dtype="?"),
            }
        )
        degrees.update(range(nmin, nmax + 1))
    if not blocks:
        raise DriverDataError("Empty SHC model")
    return {"blocks": blocks, "comments": comments}
