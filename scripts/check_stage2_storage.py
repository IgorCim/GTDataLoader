"""Synthetic, offline-safe Stage 2 acceptance using a real loopback HTTP server."""

import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
from pathlib import Path
import shutil
import threading

import numpy as np

from gtdataloader import api
from gtdataloader.errors import BundleError, CacheError

BODY = b'{"schema":"synthetic-storage-fixture-v1","values":[1.25,2.5]}'


def verify(body):
    decoded = json.loads(body)
    if decoded != {"schema": "synthetic-storage-fixture-v1", "values": [1.25, 2.5]}:
        raise ValueError("Unexpected fixture content/coverage")
    return {"kind": "synthetic_fixture", "values": 2}


def write_bundle(record, output):
    data = io.BytesIO()
    np.save(
        data, np.asarray(json.loads(record.body)["values"], dtype=np.float64), allow_pickle=False
    )
    metadata = api.bundle_metadata(
        mode=record.mode,
        retrieved_at=record.retrieved_at,
        request_url=record.url,
        final_url=record.final_url,
        release=record.version,
        model="synthetic-storage-fixture",
    )
    metadata["quality"] = ["SYNTHETIC_TEST_DATA_ONLY", "Not for scientific use"]
    metadata["processing"] = [{"operation": "fixture_json_to_float64"}]
    metadata["versions"]["parser"] = "synthetic-fixture-v1"
    metadata["versions"]["converter"] = "synthetic-fixture-v1"
    declarations = [
        api.BundleFile("raw/source.json", record.body, "raw", "raw-bytes-v1"),
        api.BundleFile("canonical/values.npy", data.getvalue(), "canonical", "numeric-npy-v1"),
    ]
    result = api.create_bundle(output, declarations, metadata)
    np.testing.assert_array_equal(
        np.load(Path(result["bundle"]) / "canonical/values.npy", allow_pickle=False), [1.25, 2.5]
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    (root / "SYNTHETIC_TEST_DATA_ONLY.txt").write_text(
        "Real loopback HTTP only. No provider requests. Not scientific data.\n", encoding="utf-8"
    )
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(BODY)))
            self.end_headers()
            self.wfile.write(BODY)

        def log_message(self, *args):
            pass

    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(
        target=http.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    )
    thread.start()
    cache = api.SourceCache(root / "cache", client=api.HTTPClient(allow_loopback_http=True))
    url = f"http://127.0.0.1:{http.server_port}/fixture.json"
    try:
        first = cache.acquire(url, "fixture-v1", verifier=verify)
        second = cache.acquire(url, "fixture-v1", verifier=verify)
        if first.mode != "network" or second.mode != "validated_cache" or len(requests) != 1:
            raise AssertionError("Expected one request and one verified cache hit")
    finally:
        http.shutdown()
        http.server_close()
        thread.join(timeout=5)

    class NoNetwork:
        allow_loopback_http = True

        def get(self, *args, **kwargs):
            raise AssertionError("Offline replay attempted a network request")

    offline = api.SourceCache(root / "cache", client=NoNetwork()).acquire(
        url, "fixture-v1", verifier=verify, offline=True
    )
    if (
        offline.mode != "offline_replay"
        or first.retrieved_at != second.retrieved_at
        or first.retrieved_at != offline.retrieved_at
    ):
        raise AssertionError("Replay must preserve actual source retrieval time")
    products = {
        record.mode: write_bundle(record, root / "bundles") for record in [first, second, offline]
    }
    original = products["network"]["bundle"]
    replayed = api.replay_bundle(original, root / "replayed")
    if replayed["mode"] != "offline_replay":
        raise AssertionError("Bundle replay is not labelled offline")
    before = api.validate(original)
    damaged = root / "damaged-copy"
    shutil.copytree(original, damaged)
    array_path = damaged / "canonical/values.npy"
    payload = bytearray(array_path.read_bytes())
    payload[-1] ^= 1
    array_path.write_bytes(payload)
    try:
        api.inspect(damaged)
    except BundleError as exc:
        bundle_error = str(exc)
    else:
        raise AssertionError("Tampered bundle was accepted")
    if api.validate(original) != before:
        raise AssertionError("Tampering with a copy changed the original bundle")
    damaged_cache = root / "damaged-cache-copy"
    shutil.copytree(root / "cache", damaged_cache)
    next((damaged_cache / "objects").glob("*.bin")).write_bytes(b"corrupted")
    try:
        api.SourceCache(damaged_cache, client=NoNetwork()).acquire(
            url, "fixture-v1", verifier=verify, offline=True
        )
    except CacheError as exc:
        cache_error = str(exc)
    else:
        raise AssertionError("Damaged cached source was accepted")
    report = {
        "passed": True,
        "mode": "synthetic_fixture",
        "external_provider_requests": 0,
        "loopback_http_requests": len(requests),
        "cache_hit": second.mode,
        "offline_replay": offline.mode,
        "source_retrieved_at_preserved": first.retrieved_at,
        "source_sha256": hashlib.sha256(BODY).hexdigest(),
        "numeric_values": [1.25, 2.5],
        "bundles": products,
        "replayed_bundle": replayed,
        "damaged_bundle_refused": bundle_error,
        "damaged_cache_refused": cache_error,
        "original_bundle_still_valid": True,
        "GT_installed": importlib.util.find_spec("gtsimulation") is not None,
        "pymsis_installed": importlib.util.find_spec("pymsis") is not None,
        "pytest_installed": importlib.util.find_spec("pytest") is not None,
    }
    if report["GT_installed"]:
        raise AssertionError("Stage 2 acceptance must be independent of GT")
    (root / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("CACHE_REUSE PASS: one loopback request; verified cache hit")
    print("OFFLINE_REPLAY PASS: no network; retrieval time preserved")
    print("TAMPER_REFUSAL PASS: damaged bundle and cache copies rejected; original valid")
    print("STAGE2_STORAGE PASS: mode=synthetic_fixture", root / "report.json")


if __name__ == "__main__":
    main()
