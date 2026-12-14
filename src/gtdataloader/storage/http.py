"""Fail-fast bounded HTTP. Provider scheduling belongs to SourceCache."""

from dataclasses import dataclass
import math
from functools import partial
from http.client import HTTPConnection, HTTPSConnection, HTTPException, HTTPResponse
from io import BufferedReader, RawIOBase
import socket
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, HTTPHandler, HTTPSHandler, HTTPRedirectHandler, build_opener
import zlib

from gtdataloader.errors import TransportError


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@dataclass(frozen=True)
class HTTPResult:
    body: bytes
    request_url: str
    final_url: str
    etag: str | None


def check_url(url, *, allow_loopback_http=False):
    if not isinstance(url, str):
        raise ValueError("URL must be a string")
    parsed = urlsplit(url)
    try:
        parsed.port
    except ValueError as exc:
        raise ValueError("Invalid URL port") from exc
    local = parsed.hostname in {"127.0.0.1", "localhost", "::1"}
    if parsed.username or parsed.password or parsed.fragment or not parsed.hostname:
        raise ValueError("URL credentials/fragments are not allowed")
    if parsed.scheme != "https" and not (allow_loopback_http and local and parsed.scheme == "http"):
        raise ValueError(
            "Verified HTTPS required; HTTP is allowed only for explicit loopback tests"
        )
    return parsed


def reject_html(body):
    prefix = body[:512].lstrip().lower()
    if not body or prefix.startswith((b"<!doctype html", b"<html", b"<head", b"<body")):
        raise TransportError("Empty source or HTML error page instead of data")


def _remaining(deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TransportError("HTTP operation exceeded its deadline")
    return remaining


class _DeadlineReader(RawIOBase):
    """Keep the shared budget on every receive, including chunk framing/trailers."""

    def __init__(self, stream, deadline):
        # urllib/http.client use BufferedReader -> SocketIO -> socket on Python 3.12.
        # Retain the original buffer: header parsing may already have read body bytes.
        self.stream = stream
        self.deadline = deadline
        self.socket = getattr(getattr(stream, "raw", None), "_sock", None)
        if not isinstance(self.socket, socket.socket):
            raise TransportError("HTTP response does not expose a timeout-capable socket")

    def readable(self):
        return True

    def readinto(self, buffer):
        self.socket.settimeout(_remaining(self.deadline))
        # read1 performs at most one raw read. A new BufferedReader above us makes
        # even http.client's chunk-size/trailer readline() refresh this budget.
        data = self.stream.read1(len(buffer))
        _remaining(self.deadline)
        buffer[: len(data)] = data
        return len(data)

    def close(self):
        if not self.closed:
            try:
                self.stream.close()
            finally:
                super().close()


class _DeadlineResponse(HTTPResponse):
    def __init__(self, sock, *args, deadline, **kwargs):
        super().__init__(sock, *args, **kwargs)
        # Install before begin() parses status/headers, not only before body reads.
        self.fp = BufferedReader(_DeadlineReader(self.fp, deadline))


class _DeadlineHTTPConnection(HTTPConnection):
    def connect(self):
        self.timeout = _remaining(self.deadline)
        super().connect()
        self.sock.settimeout(_remaining(self.deadline))


class _DeadlineHTTPSConnection(HTTPSConnection, _DeadlineHTTPConnection):
    # HTTPSConnection.connect() calls the budget-aware TCP connect above before
    # wrapping the socket. TLS handshake therefore receives the remaining budget.
    pass


def _deadline_opener(deadline):
    def factory(kind):
        def connection(host, **kwargs):
            result = kind(host, **kwargs)
            result.deadline = deadline
            result.response_class = partial(_DeadlineResponse, deadline=deadline)
            return result

        return connection

    class HTTP(HTTPHandler):
        def http_open(self, request):
            return self.do_open(factory(_DeadlineHTTPConnection), request)

    class HTTPS(HTTPSHandler):
        def https_open(self, request):
            return self.do_open(factory(_DeadlineHTTPSConnection), request, context=self._context)

    return build_opener(NoRedirect(), HTTP(), HTTPS())


class HTTPClient:
    def __init__(self, *, allow_loopback_http=False, opener=None):
        self.allow_loopback_http = allow_loopback_http
        self.opener = opener

    def get(self, url, *, timeout=30.0, max_bytes=16 * 1024 * 1024, range_size=None):
        check_url(url, allow_loopback_http=self.allow_loopback_http)
        if isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("Timeout must be positive and finite")
        if type(max_bytes) is not int or not 1 <= max_bytes <= 64 * 1024 * 1024:
            raise ValueError("Invalid source byte limit")
        if range_size is not None and (
            type(range_size) is not int or not 1 <= range_size <= max_bytes
        ):
            raise ValueError("Invalid range size")
        deadline = time.monotonic() + timeout
        opener = self.opener if self.opener is not None else _deadline_opener(deadline)
        result = bytearray()
        total = None
        etag = None
        final_url = None
        while total is None or len(result) < total:
            offset = len(result)
            headers = {
                "User-Agent": "GTDataLoader/0.2",
                "Accept-Encoding": "identity" if range_size else "gzip",
            }
            last = min(offset + range_size - 1, max_bytes - 1) if range_size else None
            if range_size:
                if total is not None:
                    last = min(last, total - 1)
                headers["Range"] = f"bytes={offset}-{last}"
                if etag:
                    headers["If-Range"] = etag
            remaining = _remaining(deadline)
            request = Request(url, headers=headers)
            try:
                with opener.open(request, timeout=remaining) as response:
                    current_url = response.geturl()
                    check_url(current_url, allow_loopback_http=self.allow_loopback_http)
                    if current_url != url or (final_url is not None and current_url != final_url):
                        raise TransportError("Unexpected redirect or changed final URL")
                    final_url = current_url
                    status = response.status
                    encoding = response.headers.get("Content-Encoding", "identity").lower()
                    if status not in {200, 206} or (status == 206 and range_size is None):
                        raise TransportError(f"Unexpected HTTP status {status}")
                    if status == 200 and offset:
                        raise TransportError("Server changed file or stopped honoring ranges")
                    if encoding not in {"identity", "gzip"} or (
                        status == 206 and encoding != "identity"
                    ):
                        raise TransportError("Unsupported response encoding")
                    if "html" in response.headers.get("Content-Type", "").lower():
                        raise TransportError("HTML error page instead of source data")
                    declared = response.headers.get("Content-Length")
                    if declared is not None and (
                        not declared.isdigit() or int(declared) > max_bytes
                    ):
                        raise TransportError("Invalid or oversized Content-Length")
                    _remaining(deadline)
                    if response.fp is not None and not isinstance(
                        getattr(response.fp, "raw", None), _DeadlineReader
                    ):
                        response.fp = BufferedReader(_DeadlineReader(response.fp, deadline))
                    body = bytearray()
                    reader = getattr(response, "read1", response.read)
                    while True:
                        if time.monotonic() >= deadline:
                            raise TransportError("HTTP operation exceeded its deadline")
                        chunk = reader(min(65536, max_bytes + 1 - len(body)))
                        if not chunk:
                            break
                        body.extend(chunk)
                        if len(body) > max_bytes:
                            raise TransportError("HTTP size limit exceeded")
                    if declared is not None and int(declared) != len(body):
                        raise TransportError("Truncated or inconsistent Content-Length")
                    body = bytes(body)
                    if encoding == "gzip":
                        decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
                        body = decoder.decompress(body, max_bytes + 1)
                        if len(body) > max_bytes or not decoder.eof or decoder.unused_data:
                            raise TransportError(
                                "Gzip expansion limit, truncation or trailing member"
                            )
                    _remaining(deadline)
                    if status == 200:
                        reject_html(body)
                        return HTTPResult(body, url, final_url, response.headers.get("ETag"))
                    match = re.fullmatch(
                        r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", "")
                    )
                    if match is None:
                        raise TransportError("Invalid Content-Range")
                    first, end, size = map(int, match.groups())
                    tag = response.headers.get("ETag", "")
                    if not re.fullmatch(r'"[^"\r\n]+"', tag):
                        raise TransportError("Strong ETag required for range assembly")
                    if (
                        first != offset
                        or not 0 < size <= max_bytes
                        or end != min(last, size - 1)
                        or end < first
                        or len(body) != end - first + 1
                    ):
                        raise TransportError(
                            "Incorrect range offsets, payload length or total size"
                        )
                    if total is not None and (total != size or etag != tag):
                        raise TransportError("Source version changed during range assembly")
                    result.extend(body)
                    total, etag = size, tag
            except HTTPError as exc:
                # SourceCache must see status/Retry-After and close the error body.
                exc.close()
                raise
            except (URLError, OSError, TimeoutError, HTTPException, zlib.error) as exc:
                raise TransportError("HTTP retrieval failed") from exc
        _remaining(deadline)
        reject_html(bytes(result))
        return HTTPResult(bytes(result), url, final_url, etag)
