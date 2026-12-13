"""Verify every raw/canonical value and scientific identity without parser imports."""

import hashlib
import io
import re
import numpy as np
from gtdataloader.errors import BundleError
from gtdataloader.mio_profiles import (
    PROFILES,
    MIO_SCHEMA,
    indices,
    science,
    limitations,
    preparation,
)
from gtdataloader.validation.gauss import load_arrays


def need(a, key, dtype, shape):
    value = a.get(key)
    if (
        not isinstance(value, np.ndarray)
        or value.dtype != np.dtype(dtype)
        or value.shape != shape
        or not np.all(np.isfinite(value))
    ):
        raise BundleError("MIO dtype/shape/finite mismatch: " + key)
    return value


def validate_mio_arrays(a):
    if set(a) != {"profile", "header", "n", "m", "p", "s", "qs", "gh"}:
        raise BundleError("MIO canonical members mismatch")
    code = int(need(a, "profile", "<i2", ()))
    if code not in PROFILES:
        raise BundleError("Unknown MIO profile")
    p = PROFILES[code]
    nm = indices()
    expected = {
        "header": np.array(p["header"], dtype="<f8"),
        "n": nm[:, 0],
        "m": nm[:, 1],
        "p": np.arange(5, dtype="<i2"),
        "s": np.arange(-2, 3, dtype="<i2"),
    }
    for key, value in expected.items():
        if not np.array_equal(need(a, key, value.dtype, value.shape), value):
            raise BundleError("MIO header/index mismatch: " + key)
    for key in ["qs", "gh"]:
        need(a, key, "<f8", (1368, 5, 5, 2))
    return p


def raw_values(body, p):
    lines = [
        x for x in body.decode("ascii").splitlines() if x.strip() and not x.lstrip().startswith("#")
    ]
    if len(lines) != 2737 or [float(v) for v in lines[0].split()] != p["header"]:
        raise BundleError("MIO raw header/rows mismatch")
    rows = np.loadtxt(io.StringIO("\n".join(lines[1:])), dtype="<f8", ndmin=2)
    nm = indices()
    if (
        rows.shape != (2736, 52)
        or not np.array_equal(rows[:1368, :2], nm)
        or not np.array_equal(rows[1368:, :2], nm)
    ):
        raise BundleError("MIO raw component/index order mismatch")
    return rows[:1368, 2:].reshape(1368, 5, 5, 2), rows[1368:, 2:].reshape(1368, 5, 5, 2)


def validate_mio_links(m, payloads):
    if not any(x["schema"] == MIO_SCHEMA for x in m["files"]) and m["model"]["name"] not in {
        p["name"] for p in PROFILES.values()
    }:
        return
    files = {x["path"]: x for x in m["files"]}
    base = "canonical/mio.npz"
    if (
        base not in files
        or files[base]["schema"] != MIO_SCHEMA
        or files[base]["role"] != "canonical"
    ):
        raise BundleError("Missing MIO canonical product")
    a = load_arrays(payloads[base])
    p = validate_mio_arrays(a)
    raw = "raw/" + p["filename"]
    if (
        set(files) != {base, raw}
        or files[raw]["schema"] != "raw-bytes-v1"
        or files[raw]["role"] != "raw"
    ):
        raise BundleError("MIO inventory mismatch; GT export is forbidden")
    body = payloads[raw]
    if len(body) != p["size"] or hashlib.sha256(body).hexdigest() != p["sha256"]:
        raise BundleError("MIO exact source SHA/size mismatch")
    qs, gh = raw_values(body, p)
    if not np.array_equal(qs, a["qs"]) or not np.array_equal(gh, a["gh"]):
        raise BundleError("MIO full raw/canonical tensor mismatch")
    if m["model"] != dict(
        name=p["name"],
        body="Earth",
        component="ionosphere-primary-and-induced",
        generation=p["sha256"],
    ):
        raise BundleError("MIO scientific identity mismatch")
    if m["science"] != science(p) or m["coverage"] != {"requested": None, "actual": None}:
        raise BundleError("MIO science/coverage mismatch")
    if m["references"] != dict(publication=p["publication"], license=p["license"]):
        raise BundleError("MIO references mismatch")
    if (
        m["versions"]["parser"] != "swarm-ascii-mio-v1"
        or m["versions"]["converter"] != "lossless-full-mio-v1"
    ):
        raise BundleError("MIO algorithm version mismatch")
    if m["gt_profile"]["profile"] is not None or m["gt_profile"]["limitations"] != limitations(p):
        raise BundleError("MIO status/limitations mismatch; no validated GT consumer")
    if (
        len(m["quality"]) != 1
        or set(m["quality"][0]) != {"source_records"}
        or len(m["quality"][0]["source_records"]) != 1
    ):
        raise BundleError("MIO source record count mismatch")
    r = m["quality"][0]["source_records"][0]
    if set(r) != {
        "path",
        "request_url",
        "final_url",
        "version",
        "retrieved_at",
        "mode",
        "sha256",
        "size",
        "coverage",
    }:
        raise BundleError("MIO source record schema mismatch")
    expected = dict(
        path=raw,
        request_url=p["url"],
        version=f"mio-{p['id']}-pinned-v1",
        sha256=p["sha256"],
        size=p["size"],
        coverage={"profile": p["id"], "full_mio": True},
    )
    if any(r[k] != v for k, v in expected.items()):
        raise BundleError("MIO source record identity mismatch")
    if (
        r["mode"] not in {"network", "validated_cache", "offline_replay", "local_import"}
        or not isinstance(r["final_url"], str)
        or (
            not r["final_url"].startswith("file:")
            if r["mode"] == "local_import"
            else r["final_url"] != p["url"]
        )
    ):
        raise BundleError("MIO acquisition mode/URL mismatch")
    if (
        any(m["origin"][k] != r[k] for k in ["request_url", "final_url", "retrieved_at"])
        or m["origin"]["release"] != p["sha256"]
        or m["origin"]["mode"] not in {r["mode"], "offline_replay"}
    ):
        raise BundleError("MIO origin mismatch")
    history = m["processing"]
    if not history or history[0] != preparation(p):
        raise BundleError("MIO preparation mismatch")
    for step in history[1:]:
        op = step.get("operation")
        if op == "verified_offline_replay":
            valid = set(step) == {"operation", "manifest_sha256"}
            digest = step.get("manifest_sha256")
        elif op == "export_mio":
            valid = (
                set(step) == {"operation", "target", "profile", "source_manifest_sha256"}
                and step.get("target") == "canonical"
                and step.get("profile") == p["id"]
            )
            digest = step.get("source_manifest_sha256")
        else:
            raise BundleError("Unknown MIO history operation")
        if (
            not valid
            or not isinstance(digest, str)
            or re.fullmatch("[0-9a-f]{64}", digest) is None
            or m["origin"]["mode"] != "offline_replay"
            or m["origin"]["reference_bundle"] is None
        ):
            raise BundleError("MIO replay/export history mismatch")
