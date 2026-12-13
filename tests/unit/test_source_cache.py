"""New transport/cache contracts, including real HTTP and multiple processes."""

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from urllib.error import HTTPError

import pytest

from gtdataloader.errors import CacheError, CacheMiss, CooldownError, LockTimeout, TransportError
from gtdataloader.sources.policies import weather_url
from gtdataloader.storage.http import HTTPClient, HTTPResult
from gtdataloader.storage.primitives import atomic_bytes, file_lock, retry_file
from gtdataloader.storage import source_cache
from gtdataloader.storage.source_cache import SourceCache

NOW = datetime(2026, 12, 4, tzinfo=timezone.utc)
URL = "https://celestrak.org/SpaceData/SW-Last5Years.csv"


def verify(body):
    if body != b"fixture":
        raise ValueError("Wrong content or missing requested coverage")
    return {"scope": "synthetic_fixture", "coverage": "fixture"}


class Client:
    allow_loopback_http = False

    def __init__(self, error=None):
        self.calls = 0
        self.error = error
        self.body = b"fixture"

    def get(self, url, **kwargs):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return HTTPResult(self.body, url, url, '"v1"')


@contextmanager
def server(callback=None):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append({"path": self.path, "headers": dict(self.headers)})
            status, headers, body = (200, {}, b"fixture") if callback is None else callback(self)
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            if "Content-Length" not in headers and headers.get("X-No-Length") != "1":
                self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(
        target=http.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    )
    thread.start()
    try:
        yield f"http://127.0.0.1:{http.server_port}/source", requests
    finally:
        http.shutdown()
        http.server_close()
        thread.join(timeout=5)


def test_real_http_gzip_cache_and_explicit_stale_offline(tmp_path):
    clock = [NOW]
    with server(lambda h: (200, {"Content-Encoding": "gzip"}, gzip.compress(b"fixture"))) as (
        url,
        requests,
    ):
        cache = SourceCache(
            tmp_path, client=HTTPClient(allow_loopback_http=True), clock=lambda: clock[0]
        )
        first = cache.acquire(url, "v1", verifier=verify, ttl=3)
        second = cache.acquire(url, "v1", verifier=verify, ttl=3)
        assert first.mode == "network" and second.mode == "validated_cache" and len(requests) == 1
        assert requests[0]["headers"]["Accept-Encoding"] == "gzip"
    clock[0] += timedelta(days=1)
    third = cache.acquire(url, "v1", verifier=verify, offline=True, ttl=3)
    assert (
        third.mode == "offline_replay"
        and third.retrieved_at == first.retrieved_at
        and third.body == first.body
    )
    with pytest.raises(TransportError):
        cache.acquire(url, "v1", verifier=verify, ttl=3)


@pytest.mark.parametrize(
    "kind",
    [
        "html",
        "html-header",
        "truncated",
        "oversized-header",
        "oversized-body",
        "unexpected-206",
        "redirect",
        "encoding",
        "gzip-bomb",
        "gzip-truncated",
        "gzip-members",
    ],
)
def test_bad_http_responses_are_not_accepted(kind):
    def callback(handler):
        if kind == "html":
            return 200, {}, b"<!DOCTYPE html><html>error</html>"
        if kind == "html-header":
            return 200, {"Content-Type": "text/html"}, b"fixture"
        if kind == "truncated":
            return 200, {"Content-Length": "20"}, b"short"
        if kind == "oversized-header":
            return 200, {"Content-Length": "1000"}, b"short"
        if kind == "oversized-body":
            return 200, {"X-No-Length": "1"}, b"x" * 101
        if kind == "unexpected-206":
            return 206, {}, b"partial"
        if kind == "redirect":
            return 301, {"Location": "/other"}, b""
        if kind == "encoding":
            return 200, {"Content-Encoding": "br"}, b"fixture"
        if kind == "gzip-bomb":
            return 200, {"Content-Encoding": "gzip"}, gzip.compress(b"x" * 1000)
        if kind == "gzip-truncated":
            return 200, {"Content-Encoding": "gzip"}, gzip.compress(b"fixture")[:-3]
        return 200, {"Content-Encoding": "gzip"}, gzip.compress(b"fixture") + gzip.compress(b"more")

    with server(callback) as (url, requests):
        with pytest.raises((TransportError, HTTPError)):
            HTTPClient(allow_loopback_http=True).get(url, max_bytes=100)
        assert len(requests) == 1


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org/x",
        "ftp://example.org/x",
        "https://user:password@example.org/x",
        "https://example.org/x#fragment",
        "file:///etc/passwd",
    ],
)
def test_url_policy_before_network(url):
    with pytest.raises(ValueError):
        HTTPClient().get(url)


def test_ranges_reassembled_with_strong_etag_and_if_range():
    body = b"abcdefghij"

    def callback(handler):
        start, end = map(int, handler.headers["Range"].removeprefix("bytes=").split("-"))
        end = min(end, len(body) - 1)
        return (
            206,
            {"Content-Range": f"bytes {start}-{end}/{len(body)}", "ETag": '"v1"'},
            body[start : end + 1],
        )

    with server(callback) as (url, requests):
        result = HTTPClient(allow_loopback_http=True).get(url, range_size=4, max_bytes=100)
        assert result.body == body and len(requests) == 3
        assert requests[1]["headers"]["If-Range"] == '"v1"'
        assert all(x["headers"]["Accept-Encoding"] == "identity" for x in requests)


@pytest.mark.parametrize(
    "kind",
    [
        "weak",
        "missing",
        "changed",
        "wrong-start",
        "wrong-size",
        "bad-header",
        "short",
        "full-after-partial",
    ],
)
def test_bad_ranges_refused_without_mixing(kind):
    body = b"abcdefghij"

    def callback(handler):
        start, end = map(int, handler.headers["Range"].removeprefix("bytes=").split("-"))
        end = min(end, 9)
        headers = {"Content-Range": f"bytes {start}-{end}/10", "ETag": '"v1"'}
        chunk = body[start : end + 1]
        if kind == "weak":
            headers["ETag"] = 'W/"v1"'
        elif kind == "missing":
            del headers["ETag"]
        elif kind == "changed" and start:
            headers["ETag"] = '"v2"'
        elif kind == "wrong-start":
            headers["Content-Range"] = f"bytes 1-{end}/10"
        elif kind == "wrong-size":
            headers["Content-Range"] = f"bytes {start}-{end}/1000"
        elif kind == "bad-header":
            headers["Content-Range"] = "bytes nonsense"
        elif kind == "short":
            chunk = chunk[:-1]
        elif kind == "full-after-partial" and start:
            return 200, {}, body
        return 206, headers, chunk

    with server(callback) as (url, requests):
        with pytest.raises(TransportError):
            HTTPClient(allow_loopback_http=True).get(url, range_size=4, max_bytes=100)
        assert len(requests) <= 2


def test_cache_ttl_boundary_and_version_key(tmp_path):
    clock = [NOW]
    client = Client()
    cache = SourceCache(tmp_path, client=client, clock=lambda: clock[0])
    assert cache.acquire(URL, "v1", verifier=verify).mode == "network"
    clock[0] += timedelta(seconds=10799)
    assert cache.acquire(URL, "v1", verifier=verify).mode == "validated_cache"
    clock[0] += timedelta(seconds=1)
    assert cache.acquire(URL, "v1", verifier=verify).mode == "network"
    with pytest.raises(CooldownError):
        cache.acquire(URL, "v2", verifier=verify)
    assert client.calls == 2  # Changing a version cannot bypass per-URL frequency.


@pytest.mark.parametrize("status", [301, 403, 404, 429, 500, 503])
def test_celestrak_error_no_retry_and_shared_persistent_cooldown(tmp_path, status):
    error = HTTPError(URL, status, "injected", {}, io.BytesIO(b"error"))
    client = Client(error)
    clock = [NOW]
    with pytest.raises(CooldownError) as first:
        SourceCache(tmp_path, client=client, clock=lambda: clock[0]).acquire(
            URL, "v1", verifier=verify
        )
    assert first.value.next_attempt_at == (NOW + timedelta(minutes=15)).isoformat()
    assert client.calls == 1 and error.fp.closed
    healthy = Client()
    # New instance, another URL and another version share the provider cooldown.
    with pytest.raises(CooldownError):
        SourceCache(tmp_path, client=healthy, clock=lambda: clock[0]).acquire(
            URL.replace("Last5Years", "All"), "v2", verifier=verify
        )
    assert healthy.calls == 0
    clock[0] += timedelta(minutes=15)
    assert (
        SourceCache(tmp_path, client=healthy, clock=lambda: clock[0])
        .acquire(URL, "v1", verifier=verify)
        .mode
        == "network"
    )


@pytest.mark.parametrize(
    "retry,seconds",
    [("1800", 1800), ("Fri, 04 Dec 2026 01:00:00 GMT", 3600), ("bad", 900), ("0", 900)],
)
def test_retry_after_respected_without_long_sleep(tmp_path, retry, seconds):
    client = Client(HTTPError(URL, 503, "injected", {"Retry-After": retry}, io.BytesIO()))
    with pytest.raises(CooldownError) as result:
        SourceCache(tmp_path, client=client, clock=lambda: NOW).acquire(URL, "v1", verifier=verify)
    assert result.value.next_attempt_at == (NOW + timedelta(seconds=seconds)).isoformat()
    assert client.calls == 1


@pytest.mark.parametrize(
    "kind",
    ["body", "size", "url", "version", "schema", "future", "digest", "naive", "duplicate-json"],
)
def test_cache_corruption_never_refetched_or_used_offline(tmp_path, kind):
    client = Client()
    cache = SourceCache(tmp_path, client=client, clock=lambda: NOW)
    cache.acquire(URL, "v1", verifier=verify)
    entry = next((tmp_path / "entries").glob("*.json"))
    meta = json.loads(entry.read_text())
    if kind == "body":
        next((tmp_path / "objects").glob("*.bin")).write_bytes(b"corrupt")
    elif kind == "size":
        meta["size"] = 1
    elif kind == "url":
        meta["url"] = "https://example.org/wrong"
    elif kind == "version":
        meta["version"] = "wrong"
    elif kind == "schema":
        meta["schema"] = "v999"
    elif kind == "future":
        meta["retrieved_at"] = "2027-01-01T00:00:00Z"
    elif kind == "digest":
        meta["sha256"] = "../unsafe"
    elif kind == "naive":
        meta["retrieved_at"] = "2026-12-04"
    elif kind == "duplicate-json":
        entry.write_text('{"schema":1,"schema":2}')
    if kind != "duplicate-json":
        entry.write_text(json.dumps(meta))
    for offline in [False, True]:
        with pytest.raises(CacheError):
            cache.acquire(URL, "v1", verifier=verify, offline=offline)
    assert client.calls == 1


def test_missing_offline_and_coverage_mismatch_fail_without_network(tmp_path):
    client = Client()
    cache = SourceCache(tmp_path / "missing", client=client, clock=lambda: NOW)
    with pytest.raises(CacheMiss):
        cache.acquire(URL, "v1", verifier=verify, offline=True)
    assert not (tmp_path / "missing").exists() and client.calls == 0
    cache.acquire(URL, "v1", verifier=verify)

    def uncovered(body):
        raise ValueError("missing requested dates")

    with pytest.raises(CacheError):
        cache.acquire(URL, "v1", verifier=uncovered)
    assert client.calls == 1


def test_failed_validation_does_not_publish_and_blocks_repeat_download(tmp_path):
    client = Client()
    cache = SourceCache(tmp_path, client=client, clock=lambda: NOW)
    with pytest.raises(CacheError):
        cache.acquire(URL, "v1", verifier=lambda b: None)
    assert not (tmp_path / "entries").exists()
    with pytest.raises(CooldownError):
        cache.acquire(URL, "v2", verifier=verify)
    assert client.calls == 1


def test_failed_metadata_replace_preserves_old_entry(tmp_path, monkeypatch):
    clock = [NOW]
    client = Client()
    url = "https://example.org/data"
    cache = SourceCache(tmp_path, client=client, clock=lambda: clock[0])
    original = cache.acquire(url, "v1", verifier=verify, ttl=1)
    clock[0] += timedelta(seconds=2)

    def fail(path, value):
        raise OSError(28, "disk full")

    monkeypatch.setattr(source_cache, "atomic_json", fail)
    with pytest.raises(OSError):
        cache.acquire(url, "v1", verifier=verify, ttl=1)
    replay = cache.acquire(url, "v1", verifier=verify, offline=True, ttl=1)
    assert replay.body == original.body and replay.retrieved_at == original.retrieved_at


def test_real_processes_acquire_source_once(tmp_path):
    code = """import json,sys
from gtdataloader.storage.source_cache import SourceCache
from gtdataloader.storage.http import HTTPClient
r=SourceCache(sys.argv[1],client=HTTPClient(allow_loopback_http=True)).acquire(sys.argv[2],'fixture-v1',verifier=lambda b:{'size':len(b)})
print(json.dumps({'mode':r.mode,'sha':r.sha256}))
"""
    with server() as (url, requests):
        processes = [
            subprocess.Popen(
                [sys.executable, "-B", "-I", "-c", code, str(tmp_path), url],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for _ in range(5)
        ]
        try:
            results = []
            for process in processes:
                out, error = process.communicate(timeout=30)
                assert process.returncode == 0, error
                results.append(json.loads(out))
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=10)
        assert len(requests) == 1
        assert [x["mode"] for x in results].count("network") == 1
        assert [x["mode"] for x in results].count("validated_cache") == 4
        assert len({x["sha"] for x in results}) == 1


def test_os_lock_timeout_and_release_after_abrupt_exit(tmp_path):
    lock = tmp_path / "shared.lock"
    code = """import os,sys
from gtdataloader.storage.primitives import file_lock
with file_lock(sys.argv[1]):
 print('LOCKED',flush=True)
 sys.stdin.readline()
 os._exit(23)
"""
    process = subprocess.Popen(
        [sys.executable, "-B", "-I", "-c", code, str(lock)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert process.stdout.readline().strip() == "LOCKED"
        with pytest.raises(LockTimeout):
            with file_lock(lock, timeout=0.05):
                pass
        process.stdin.write("\n")
        process.stdin.flush()
        out, error = process.communicate(timeout=10)
        assert process.returncode == 23, error
        with file_lock(lock, timeout=0.05):
            pass
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        for stream in [process.stdin, process.stdout, process.stderr]:
            if stream is not None:
                stream.close()


def test_windows_sharing_retry_and_permanent_failure(monkeypatch):
    calls = []
    sleeps = []
    from gtdataloader.storage import primitives

    monkeypatch.setattr(primitives.time, "sleep", sleeps.append)

    def operation():
        calls.append(1)
        if len(calls) < 3:
            error = PermissionError("sharing violation")
            error.winerror = 32
            raise error
        return "ok"

    assert retry_file(operation) == "ok" and len(calls) == 3 and sleeps == [0.01, 0.02]

    def permanent():
        raise PermissionError("permanent non-Windows failure")

    with pytest.raises(PermissionError):
        retry_file(permanent)


@pytest.mark.parametrize(
    "start,recent",
    [("2022-01-03", False), ("2022-01-04", True), ("2023-10-15", True), ("2020-01-01", False)],
)
def test_weather_selection_accounts_for_required_history(start, recent):
    assert ("Last5Years" in weather_url(start, now=NOW)) == recent


@pytest.mark.parametrize(
    "start,recent",
    [
        ("2022-01-04T02:00:00+03:00", False),
        ("2022-01-04T03:00:00+03:00", True),
        ("2022-01-04T00:00:00Z", True),
    ],
)
def test_weather_selection_converts_zone_before_boundary_check(start, recent):
    assert ("Last5Years" in weather_url(start, now=NOW)) == recent


def test_weather_explicit_dataset_and_invalid_values():
    assert weather_url("2023-10-15", dataset="all", now=NOW).endswith("SW-All.csv")
    with pytest.raises(ValueError):
        weather_url("2023-10-15", dataset="unknown", now=NOW)
    with pytest.raises(ValueError):
        weather_url("2023-10-15", now=NOW.replace(tzinfo=None))


def test_cooldown_starts_at_error_response_not_request_start(tmp_path):
    clock = [NOW]

    class SlowFailure(Client):
        def get(self, url, **kwargs):
            self.calls += 1
            clock[0] += timedelta(seconds=30)
            raise HTTPError(url, 503, "injected", {}, io.BytesIO())

    with pytest.raises(CooldownError) as result:
        SourceCache(tmp_path, client=SlowFailure(), clock=lambda: clock[0]).acquire(
            URL, "v1", verifier=verify
        )
    assert result.value.next_attempt_at == (NOW + timedelta(minutes=15, seconds=30)).isoformat()


def test_cancel_keeps_conservative_persistent_schedule(tmp_path):
    client = Client(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        SourceCache(tmp_path, client=client, clock=lambda: NOW).acquire(URL, "v1", verifier=verify)
    healthy = Client()
    with pytest.raises(CooldownError):
        SourceCache(tmp_path, client=healthy, clock=lambda: NOW + timedelta(minutes=16)).acquire(
            URL, "v2", verifier=verify
        )
    assert healthy.calls == 0


def test_existing_hardlinked_object_refused_before_metadata_publication(tmp_path):
    import hashlib

    root = tmp_path / "cache"
    (root / "objects").mkdir(parents=True)
    external = tmp_path / "external-source"
    external.write_bytes(b"fixture")
    raw = root / "objects" / (hashlib.sha256(b"fixture").hexdigest() + ".bin")
    os.link(external, raw)
    with pytest.raises(CacheError):
        SourceCache(root, client=Client(), clock=lambda: NOW).acquire(
            "https://example.org/source", "v1", verifier=verify
        )
    assert not (root / "entries").exists() and external.read_bytes() == b"fixture"
