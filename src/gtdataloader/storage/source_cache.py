"""Verified URL/version cache and persistent CelesTrak scheduling."""

from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
import math
from pathlib import Path
import re
from urllib.error import HTTPError

from gtdataloader.bundle_types import SourceRecord
from gtdataloader.errors import CacheError, CacheMiss, CooldownError, TransportError
from gtdataloader.storage.http import HTTPClient, check_url, reject_html
from gtdataloader.storage.primitives import atomic_bytes, atomic_json, file_lock


def _json(path):
    if path.is_symlink() or not path.is_file():
        raise CacheError("Cache metadata must be a regular file")
    with path.open("rb") as stream:
        body = stream.read(65537)
    if len(body) > 65536:
        raise CacheError("Cache metadata exceeds its limit")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise CacheError("Duplicate cache metadata key")
            result[key] = value
        return result

    try:
        return json.loads(
            body,
            object_pairs_hook=pairs,
            parse_constant=lambda x: (_ for _ in ()).throw(CacheError("Nonfinite metadata")),
        )
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise CacheError("Invalid cache metadata JSON") from exc


def _utc(text):
    try:
        date = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if date.tzinfo is None or date.utcoffset().total_seconds() != 0:
            raise ValueError("Expected UTC")
        return date.astimezone(timezone.utc)
    except (TypeError, AttributeError, ValueError) as exc:
        raise CacheError("Invalid cache UTC timestamp") from exc


class SourceCache:
    """Use one shared local cache root for coordinated provider access.

    This coordinates processes using THIS root, not all computers behind an IP.
    Coverage is checked by the required verifier on every returned source.
    """

    def __init__(self, root, *, client=None, clock=None, lock_timeout=10.0):
        self.root = Path(root).expanduser().resolve()
        self.client = client if client is not None else HTTPClient()
        self.clock = clock if clock is not None else lambda: datetime.now(timezone.utc)
        self.lock_timeout = lock_timeout

    def _now(self):
        date = self.clock()
        if not isinstance(date, datetime) or date.tzinfo is None:
            raise CacheError("Clock must return an aware datetime")
        return date.astimezone(timezone.utc)

    def _read(self, entry, url, version, now, max_bytes):
        if not entry.exists():
            if entry.is_symlink():
                raise CacheError("Dangling cache metadata symlink")
            return None
        meta = _json(entry)
        if not isinstance(meta, dict) or set(meta) != {
            "schema",
            "url",
            "final_url",
            "version",
            "retrieved_at",
            "sha256",
            "size",
        }:
            raise CacheError("Unknown or incomplete cache schema")
        if (
            meta["schema"] != "gtdataloader-source-cache-v1"
            or meta["url"] != url
            or meta["version"] != version
        ):
            raise CacheError("Cache identity mismatch")
        if (
            type(meta["size"]) is not int
            or not 0 < meta["size"] <= max_bytes
            or not isinstance(meta["sha256"], str)
            or not re.fullmatch("[0-9a-f]{64}", meta["sha256"])
        ):
            raise CacheError("Invalid cache size/digest")
        if meta["final_url"] != url:
            raise CacheError("Unexpected cached final URL")
        retrieved = _utc(meta["retrieved_at"])
        if retrieved > now:
            raise CacheError("Cached retrieval time is in the future")
        raw = self.root / "objects" / (meta["sha256"] + ".bin")
        if raw.is_symlink() or not raw.is_file() or raw.stat().st_nlink != 1:
            raise CacheError("Missing or unsafe cached source")
        with raw.open("rb") as stream:
            body = stream.read(max_bytes + 1)
        if len(body) != meta["size"] or hashlib.sha256(body).hexdigest() != meta["sha256"]:
            raise CacheError("Cached source size/SHA256 mismatch")
        reject_html(body)
        return body, meta, retrieved

    def _schedule(self, path, now):
        if path.exists() or path.is_symlink():
            value = _json(path)
            if (
                not isinstance(value, dict)
                or set(value) != {"not_before", "reason"}
                or not isinstance(value["reason"], str)
            ):
                raise CacheError("Invalid scheduling state")
            if _utc(value["not_before"]) > now:
                raise CooldownError(value["reason"], value["not_before"])

    def _state(self, path, date, reason):
        atomic_json(path, {"not_before": date.isoformat(), "reason": reason})

    @staticmethod
    def _verify(verifier, body):
        try:
            result = verifier(body)
        except ValueError as exc:
            raise CacheError("Source content/coverage verification failed") from exc
        if not isinstance(result, dict):
            raise CacheError("Verifier must return explicit coverage/quality metadata as a dict")
        try:
            return json.loads(json.dumps(result, allow_nan=False))
        except (TypeError, ValueError) as exc:
            raise CacheError("Verifier metadata must be finite JSON") from exc

    def acquire(
        self,
        url,
        version,
        *,
        verifier,
        ttl=10800,
        offline=False,
        timeout=30,
        max_bytes=16 * 1024 * 1024,
        range_size=None,
        provider=None,
    ):
        parsed = check_url(
            url, allow_loopback_http=getattr(self.client, "allow_loopback_http", False)
        )
        if not isinstance(version, str) or not version or len(version) > 256:
            raise ValueError("Explicit source version required")
        if not callable(verifier):
            raise ValueError("Explicit content/coverage verifier required")
        if isinstance(timeout, bool) or not math.isfinite(timeout) or not 0 < timeout <= 300:
            raise ValueError("Source timeout must be finite and in (0,300] seconds")
        if isinstance(ttl, bool) or not math.isfinite(ttl) or ttl <= 0:
            raise ValueError("TTL must be positive and finite")
        if type(offline) is not bool:
            raise ValueError("offline must be an explicit bool")
        official = parsed.hostname == "celestrak.org"
        if provider not in {None, "generic", "celestrak"} or (official and provider == "generic"):
            raise ValueError("Invalid provider policy override")
        celestrak = official or provider == "celestrak"
        if celestrak and ttl < 10800:
            raise ValueError("CelesTrak TTL must be at least three hours")
        if type(max_bytes) is not int or not 1 <= max_bytes <= 64 * 1024 * 1024:
            raise ValueError("Invalid source size limit")
        key = hashlib.sha256(json.dumps([url, version], separators=(",", ":")).encode()).hexdigest()
        if offline and not self.root.exists():
            raise CacheMiss("Offline replay requires an existing verified cache")
        for name in ["locks", "entries", "objects", "state"]:
            if (self.root / name).is_symlink():
                raise CacheError("Symlink inside cache root")
        lock = self.root / "locks" / (("celestrak" if celestrak else key) + ".lock")
        with file_lock(lock, timeout=self.lock_timeout):
            now = self._now()
            entry = self.root / "entries" / (key + ".json")
            cached = self._read(entry, url, version, now, max_bytes)
            if cached is not None:
                body, meta, retrieved = cached
                if offline or (now - retrieved).total_seconds() < ttl:
                    coverage = self._verify(verifier, body)
                    return SourceRecord(
                        body,
                        url,
                        meta["final_url"],
                        version,
                        meta["retrieved_at"],
                        "offline_replay" if offline else "validated_cache",
                        meta["sha256"],
                        len(body),
                        coverage,
                    )
            if offline:
                raise CacheMiss("No verified cached source for this URL/version")
            provider_state = self.root / "state/celestrak.json"
            url_key = hashlib.sha256(url.encode()).hexdigest()
            url_state = self.root / "state" / (url_key + ".json")
            if celestrak:
                self._schedule(provider_state, now)
                self._schedule(url_state, now)
                # Persist before I/O. A crashed/aborted caller must not permit a
                # second process to immediately repeat an uncertain request.
                self._state(
                    url_state,
                    now + timedelta(hours=3),
                    "Previous download of this URL interrupted or pending; cannot prove no data was received",
                )
                self._state(
                    provider_state,
                    now + timedelta(seconds=timeout, minutes=15),
                    "Previous CelesTrak attempt interrupted or pending",
                )
            try:
                downloaded = self.client.get(
                    url, timeout=timeout, max_bytes=max_bytes, range_size=range_size
                )
            except HTTPError as exc:
                try:
                    failed_at = self._now()
                    next_attempt = failed_at + timedelta(minutes=15)
                    retry = exc.headers.get("Retry-After") if exc.headers else None
                    if retry:
                        try:
                            delay = (
                                failed_at + timedelta(seconds=int(retry))
                                if retry.isdigit()
                                else parsedate_to_datetime(retry)
                            )
                            if delay.tzinfo is not None:
                                next_attempt = max(next_attempt, delay.astimezone(timezone.utc))
                        except (ValueError, TypeError, OverflowError):
                            pass
                    if celestrak:
                        self._state(
                            provider_state,
                            next_attempt,
                            f"CelesTrak HTTP {exc.code}; stop requests and inspect provider response",
                        )
                        self._state(
                            url_state,
                            next_attempt,
                            f"Previous CelesTrak HTTP {exc.code}; no automatic retry",
                        )
                        raise CooldownError(
                            f"CelesTrak HTTP {exc.code}; no automatic retries",
                            next_attempt.isoformat(),
                        ) from exc
                    raise TransportError(
                        f"Source returned HTTP {exc.code}; no implicit retry"
                    ) from exc
                finally:
                    exc.close()
            retrieved_at = self._now()
            if celestrak:
                self._state(
                    url_state,
                    retrieved_at + timedelta(hours=3),
                    "Source already downloaded in this three-hour interval",
                )
                self._state(provider_state, retrieved_at, "Last CelesTrak request completed")
            reject_html(downloaded.body)
            if (
                len(downloaded.body) > max_bytes
                or downloaded.request_url != url
                or downloaded.final_url != url
            ):
                raise TransportError("Client returned an inconsistent source")
            coverage = self._verify(verifier, downloaded.body)
            digest = hashlib.sha256(downloaded.body).hexdigest()
            raw = self.root / "objects" / (digest + ".bin")
            if raw.exists() or raw.is_symlink():
                if (
                    raw.is_symlink()
                    or not raw.is_file()
                    or raw.stat().st_nlink != 1
                    or raw.stat().st_size > max_bytes
                    or raw.read_bytes() != downloaded.body
                ):
                    raise CacheError("Existing cache object does not match its digest")
            else:
                atomic_bytes(raw, downloaded.body)
            meta = {
                "schema": "gtdataloader-source-cache-v1",
                "url": url,
                "final_url": downloaded.final_url,
                "version": version,
                "retrieved_at": retrieved_at.isoformat(),
                "sha256": digest,
                "size": len(downloaded.body),
            }
            atomic_json(entry, meta)
            return SourceRecord(
                downloaded.body,
                url,
                downloaded.final_url,
                version,
                meta["retrieved_at"],
                "network",
                digest,
                len(downloaded.body),
                coverage,
            )
