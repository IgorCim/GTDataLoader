"""Original hash-addressed weather cache and bounded Windows file retries."""

from pathlib import Path
import hashlib
import json
import re
import shutil
import tempfile


def read(cache_dir, url, now, *, file_operation, clock):
    if cache_dir is None:
        return None
    root = Path(cache_dir).expanduser().resolve()
    key = hashlib.sha256(url.encode()).hexdigest()[:16]
    entry = root / (key + ".json")
    if not entry.is_file():
        return None
    meta = json.loads(file_operation(entry.read_text, encoding="utf-8"))
    age = (now - clock.fromisoformat(meta["retrieved_at"])).total_seconds()
    if meta["url"] != url or not 0 <= age < 3 * 3600:
        return None
    if not re.fullmatch("[0-9a-f]{64}", meta["sha256"]):
        raise ValueError("Invalid CelesTrak cache digest.")
    raw = root / (key + "-" + meta["sha256"] + ".csv")
    body = file_operation(raw.read_bytes)
    if hashlib.sha256(body).hexdigest() != meta["sha256"]:
        raise ValueError("CelesTrak cache SHA256 mismatch; refusing cached data.")
    return (body, meta["retrieved_at"])


def retry_file_operation(operation, args, kwargs, *, platform, sleep):
    """Bound transient Windows file conflicts without hiding persistent errors."""
    for attempt in range(8):
        try:
            return operation(*args, **kwargs)
        except PermissionError as exc:
            winerror = getattr(exc, "winerror", None)
            transient = winerror in (5, 32, 33) or (
                winerror is None and platform == "win32" and (exc.errno == 13)
            )
            if not transient or attempt == 7:
                raise
            sleep(0.01 * (attempt + 1))


def write(cache_dir, url, body, retrieved_at, *, file_operation):
    if cache_dir is None:
        return
    root = Path(cache_dir).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode()).hexdigest()[:16]
    digest = hashlib.sha256(body).hexdigest()
    temporary = Path(tempfile.mkdtemp(prefix=".source-", dir=root))
    try:
        (temporary / "data.csv").write_bytes(body)
        (temporary / "meta.json").write_text(
            json.dumps(
                {
                    "url": url,
                    "retrieved_at": retrieved_at,
                    "sha256": hashlib.sha256(body).hexdigest(),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        raw = root / (key + "-" + digest + ".csv")
        if raw.is_file():
            if file_operation(raw.read_bytes) != body:
                raise ValueError("Existing CelesTrak cache content does not match its digest.")
        else:
            file_operation((temporary / "data.csv").replace, raw)
        file_operation((temporary / "meta.json").replace, root / (key + ".json"))
    finally:
        if temporary.resolve().parent != root:
            raise RuntimeError("Unexpected cache staging directory.")
        shutil.rmtree(temporary)
