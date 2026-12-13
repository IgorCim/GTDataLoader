"""Bounded HTTP transport preserving the existing retry and range policies."""

import re
from urllib.error import HTTPError, URLError


def download(
    url,
    timeout,
    attempts,
    *,
    max_bytes=None,
    range_requests=False,
    opener,
    sleep,
    default_max,
    range_downloader,
):
    if max_bytes is None:
        max_bytes = default_max
    if range_requests:
        return range_downloader(url, timeout, attempts, max_bytes)
    for attempt in range(attempts):
        try:
            with opener(url, timeout=timeout) as response:
                body = response.read(max_bytes + 1)
            if len(body) > max_bytes:
                raise ValueError("Input response exceeds the size limit.")
            return body
        except (URLError, TimeoutError) as exc:
            if isinstance(exc, HTTPError) and exc.code not in (408, 429, 500, 502, 503, 504):
                raise
            if attempt + 1 == attempts:
                raise
            sleep(0.5 * (attempt + 1))


def download_ranges(url, timeout, attempts, max_bytes, *, opener, request_factory, sleep):
    """One stable file, retrieved in bounded HTTP ranges. Never mix versions."""
    body = bytearray()
    total = None
    etag = None
    while total is None or len(body) < total:
        offset = len(body)
        last = min(offset + 65535, max_bytes - 1)
        if total is not None:
            last = min(last, total - 1)
        headers = {
            "Range": f"bytes={offset}-{last}",
            "User-Agent": "gt-input-addon/1.0 (+https://github.com/IgorCim/GTsimulation)",
            "Accept-Encoding": "identity",
        }
        if etag:
            headers["If-Range"] = etag
        for attempt in range(attempts):
            try:
                with opener(request_factory(url, headers=headers), timeout=timeout) as response:
                    if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                        raise ValueError("Encoded range response is not supported.")
                    if response.status == 200:
                        if offset:
                            raise ValueError(
                                "CelesTrak changed file or stopped honoring ranges; refusing mixed data."
                            )
                        complete = response.read(max_bytes + 1)
                        if len(complete) > max_bytes:
                            raise ValueError("Input response exceeds the size limit.")
                        declared = response.headers.get("Content-Length")
                        if declared is not None and int(declared) != len(complete):
                            raise ValueError("Incomplete CelesTrak file.")
                        return complete
                    if response.status != 206:
                        raise ValueError("Unexpected HTTP range status.")
                    match = re.fullmatch(
                        "bytes (\\d+)-(\\d+)/(\\d+)", response.headers.get("Content-Range", "")
                    )
                    if not match:
                        raise ValueError("Invalid CelesTrak Content-Range.")
                    first, end, size = map(int, match.groups())
                    tag = response.headers.get("ETag")
                    if (
                        first != offset
                        or end != min(last, size - 1)
                        or (not 0 < size <= max_bytes)
                        or (first > end)
                    ):
                        raise ValueError("Invalid CelesTrak range offsets or size limit.")
                    if not tag or tag.startswith("W/"):
                        raise ValueError(
                            "Strong ETag required for stable CelesTrak ranged download."
                        )
                    if total is not None and (size != total or tag != etag):
                        raise ValueError("CelesTrak changed during download.")
                    declared = response.headers.get("Content-Length")
                    if declared is not None and int(declared) != end - first + 1:
                        raise ValueError("Range Content-Length mismatch.")
                    part = response.read(end - first + 2)
                    if len(part) != end - first + 1:
                        raise ValueError("Incomplete CelesTrak range.")
                body.extend(part)
                total = size
                etag = tag
                break
            except (URLError, TimeoutError) as exc:
                if isinstance(exc, HTTPError) and exc.code not in (408, 429, 500, 502, 503, 504):
                    raise
                if attempt + 1 == attempts:
                    raise
                retry_after = exc.headers.get("Retry-After") if isinstance(exc, HTTPError) else None
                if retry_after:
                    if not retry_after.isdigit() or int(retry_after) > timeout:
                        raise
                    sleep(int(retry_after))
                else:
                    sleep(0.5 * (attempt + 1))
    return bytes(body)
