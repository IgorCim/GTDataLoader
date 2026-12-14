"""Real socket deadlines, including HTTP chunk framing; synthetic data only."""

from contextlib import contextmanager
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import time

import pytest

from gtdataloader.errors import TransportError
from gtdataloader.storage.http import HTTPClient
from gtdataloader.storage.source_cache import SourceCache

BODY = b"deadline regression synthetic source\n" * 1001


@contextmanager
def source_server():
    stop = threading.Event()
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            calls.append(self.path)
            mode = self.path.removeprefix("/")
            if mode in {"slow-status", "slow-header"}:
                fragments = (
                    [b"HTTP/1.0 ", b"2", b"0", b"0", b" ", b"O", b"K", b"\r", b"\n"]
                    if mode == "slow-status"
                    else [b"HTTP/1.0 200 OK\r\nX-Slow: ", *[b"x"] * 8]
                )
                try:
                    for part in fragments + [b"\r\nContent-Length: 1\r\n\r\nx"]:
                        if stop.wait(0.15):
                            return
                        self.wfile.write(part)
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    pass
                return
            slow = mode.startswith("slow-")
            mode = mode.removeprefix("slow-")
            chunked = mode.startswith("chunk")
            body = gzip.compress(BODY) if mode == "chunked-gzip" else BODY
            ranged = mode == "range"
            if ranged:
                first, last = map(int, self.headers["Range"].removeprefix("bytes=").split("-"))
                total = 4 if slow else len(body)
                last = min(last, total - 1)
                body = (b"abcd" if slow else body)[first : last + 1]
            self.send_response(206 if ranged else 200)
            if ranged:
                self.send_header("Content-Range", f"bytes {first}-{last}/{total}")
                self.send_header("ETag", '"synthetic-v1"')
            if chunked:
                self.send_header("Transfer-Encoding", "chunked")
            elif mode != "eof":
                self.send_header("Content-Length", str(len(body) if not slow else 2))
            if mode == "chunked-gzip":
                self.send_header("Content-Encoding", "gzip")
            self.end_headers()
            try:
                if slow:
                    if ranged and first == 0:
                        stop.wait(0.30)
                        self.wfile.write(body)
                        self.wfile.flush()
                        return
                    stop.wait(0.25 if ranged else 0.45)
                    if mode == "chunk-size":
                        prefix, suffix = b"1\r\na\r\n", b"F"
                    elif mode == "chunk-trailer":
                        prefix, suffix = b"1\r\na\r\n0\r\nX-Slow: ", b"x"
                    elif mode == "chunk-data":
                        prefix, suffix = b"2\r\na", None
                    else:
                        prefix, suffix = body[:1], None
                    self.wfile.write(prefix)
                    self.wfile.flush()
                    if suffix is not None:
                        for _ in range(10):
                            if stop.wait(0.15):
                                return
                            self.wfile.write(suffix)
                            self.wfile.flush()
                    else:
                        stop.wait(1.6)
                    return
                if chunked:
                    for first in range(0, len(body), 773):
                        chunk = body[first : first + 773]
                        self.wfile.write(f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n")
                    self.wfile.write(b"0\r\nX-Synthetic: yes\r\n\r\n")
                else:
                    self.wfile.write(body)
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *args):
            pass

    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    http.daemon_threads = True
    thread = threading.Thread(target=http.serve_forever, kwargs={"poll_interval": 0.01})
    thread.start()
    try:
        yield f"http://127.0.0.1:{http.server_port}", calls
    finally:
        stop.set()
        http.shutdown()
        http.server_close()
        thread.join(timeout=5)
        assert not thread.is_alive()


@pytest.mark.parametrize(
    "mode",
    ["length", "eof", "chunk-size", "chunk-data", "chunk-trailer", "range", "status", "header"],
)
def test_slow_body_and_chunk_framing_share_deadline_and_never_publish(tmp_path, mode):
    timeout = 0.8
    verified = []
    with source_server() as (url, calls):
        cache = SourceCache(tmp_path, client=HTTPClient(allow_loopback_http=True))
        start = time.monotonic()
        with pytest.raises(TransportError):
            cache.acquire(
                url + "/slow-" + mode,
                "synthetic-v1",
                verifier=lambda body: verified.append(body) or {},
                timeout=timeout,
                range_size=2 if mode == "range" else None,
            )
        elapsed = time.monotonic() - start
        assert elapsed <= timeout + 0.2, (mode, elapsed)
        assert len(calls) == (2 if mode == "range" else 1)
    assert verified == []
    assert not list((tmp_path / "entries").glob("*.json"))
    assert not list((tmp_path / "objects").glob("*.bin"))


@pytest.mark.parametrize(
    "mode", ["length", "eof", "chunked", "chunked-gzip", "range", "range-fallback"]
)
def test_complete_bodies_and_prefetched_bytes_survive_deadline_reader(mode):
    with source_server() as (url, calls):
        result = HTTPClient(allow_loopback_http=True).get(
            url + "/" + mode,
            timeout=3,
            range_size=4096 if mode.startswith("range") else None,
        )
        assert result.body == BODY
        assert len(calls) > 1 if mode == "range" else len(calls) == 1
