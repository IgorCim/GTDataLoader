"""Local filesystem primitives, with bounded Windows sharing retries."""

from contextlib import contextmanager
import errno
import json
import math
import os
from pathlib import Path
import tempfile
import time

from gtdataloader.errors import LockTimeout


def retry_file(operation, *args, **kwargs):
    for attempt in range(8):
        try:
            return operation(*args, **kwargs)
        except PermissionError as exc:
            transient = getattr(exc, "winerror", None) in (5, 32, 33) or (
                os.name == "nt" and exc.errno == errno.EACCES
            )
            if not transient or attempt == 7:
                raise
            time.sleep(0.01 * (attempt + 1))


def atomic_bytes(path, body):
    """Replace one file; interrupted writes leave the old file readable."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".write-", dir=path.parent)
    pending = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        retry_file(os.replace, pending, path)
    finally:
        if pending.exists():
            retry_file(pending.unlink)


def atomic_json(path, value):
    body = json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2).encode("utf-8")
    atomic_bytes(path, body)


@contextmanager
def file_lock(path, *, timeout=10.0):
    """OS-owned lock: released by the kernel even after an abrupt process exit.

    Lock files persist. Unlinking one could let processes lock different inodes.
    Use local filesystems; network filesystem lock semantics are not certified.
    """
    if isinstance(timeout, bool) or not math.isfinite(timeout) or timeout < 0:
        raise ValueError("Lock timeout must be nonnegative and finite")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with retry_file(path.open, "a+b") as stream:
        if os.fstat(stream.fileno()).st_size == 0:
            stream.write(b"0")
            stream.flush()
        deadline = time.monotonic() + timeout
        locked = False
        try:
            while not locked:
                try:
                    if os.name == "nt":
                        import msvcrt

                        stream.seek(0)
                        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl

                        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    locked = True
                except OSError as exc:
                    if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                        raise
                    if time.monotonic() >= deadline:
                        raise LockTimeout(f"Lock wait expired: {path}") from exc
                    time.sleep(min(0.02, max(0, deadline - time.monotonic())))
            yield
        finally:
            if locked:
                if os.name == "nt":
                    import msvcrt

                    stream.seek(0)
                    msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
