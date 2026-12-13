"""Independent raw/canonical/science/origin/legacy consistency; no pickle reader."""

import gzip
import hashlib
import io
import re
import numpy as np
from gtdataloader.errors import BundleError
from gtdataloader.planetary_profiles import (
    PROFILES,
    PLANETARY_SCHEMA,
    PLANETARY_LEGACY,
    MAX_EXPANDED_BYTES,
    indices,
    science,
    limitations,
    preparation,
)
from gtdataloader.shc_encoding import encode_shc_legacy
from gtdataloader.validation.gauss import load_arrays


def need(a, key, dtype, shape):
    value = a.get(key)
    if (
        not isinstance(value, np.ndarray)
        or value.dtype != np.dtype(dtype)
        or value.shape != shape
        or not np.all(np.isfinite(value))
    ):
        raise BundleError("Planetary dtype/shape/finite mismatch: " + key)
    return value


def validate_planetary_arrays(a):
    if set(a) != {
        "profile",
        "source_values",
        "external_values",
        "n",
        "m",
        "kind",
        "presence",
        "coefficients",
    }:
        raise BundleError("Planetary canonical members mismatch")
    code = int(need(a, "profile", "<i2", ()))
    if code not in PROFILES:
        raise BundleError("Unknown planetary profile")
    p = PROFILES[code]
    n, m, k = indices(p)
    width = len(n)
    for key, dtype, value in [
        ("n", "<i2", n),
        ("m", "<i2", m),
        ("kind", "u1", k),
        ("presence", "?", np.ones(width, dtype="?")),
    ]:
        need(a, key, dtype, value.shape)
        if not np.array_equal(a[key], value):
            raise BundleError("Planetary natural order/presence mismatch")
    full = need(a, "source_values", "<f8", (p["source_degree"] * (p["source_degree"] + 2),))
    need(a, "external_values", "<f8", (3 if p["external_degree"] else 0,))
    selected = need(a, "coefficients", "<f8", (width,))
    if not np.array_equal(selected, full[:width]):
        raise BundleError("Planetary resolved prefix differs from full source")
    if p["model"] in {"cassini11", "cassini11plus"}:
        offset = 0
        for degree in range(1, p["source_degree"] + 1):
            if np.any(full[offset + 1 : offset + 2 * degree + 1] != 0):
                raise BundleError("Cassini axisymmetry mismatch")
            offset += 2 * degree + 1
    return p


def raw_values(body, p):
    """Decode pinned bytes independently of the production parser/converter."""
    if p["format"] == "langlais-gzip":
        with gzip.GzipFile(fileobj=io.BytesIO(body)) as stream:
            raw = stream.read(MAX_EXPANDED_BYTES + 1)
        if len(raw) > MAX_EXPANDED_BYTES:
            raise BundleError("Expanded planetary source exceeds limit")
        values = []
        for line in raw.decode("ascii").splitlines()[4:]:
            row = line.split()
            values.extend([float(x) for x in row[2:]])
        return np.array(values), np.empty(0)
    lines = body.decode("ascii").splitlines()
    if p["format"] == "gt-text":
        lines = [x for x in lines if x.strip() and not x.startswith("#")]
        return np.array([float(x.split()[-1]) for x in lines[1:]]), np.empty(0)
    full = np.empty(p["source_degree"] * (p["source_degree"] + 2))
    external = np.empty(3 if p["external_degree"] else 0)
    for line in lines[1:]:
        left, right = line.split(")")
        value = float(left.split("(")[0].split()[1])
        right = right.lstrip()
        n, m = int(right[1:3]), int(right[3:5])
        kind = int(right[0].lower() == "h")
        index = n * n - 1 + (0 if m == 0 else 2 * m - 1 + kind)
        (external if right[0].isupper() else full)[index] = value
    return full, external


def validate_planetary_links(m, payloads):
    if not any(x["schema"] in {PLANETARY_SCHEMA, PLANETARY_LEGACY} for x in m["files"]):
        return
    files = {x["path"]: x for x in m["files"]}
    base = "canonical/planetary.npz"
    if (
        base not in files
        or files[base]["schema"] != PLANETARY_SCHEMA
        or files[base]["role"] != "canonical"
    ):
        raise BundleError("Missing planetary canonical model")
    a = load_arrays(payloads[base])
    p = validate_planetary_arrays(a)
    raw = "raw/" + p["filename"]
    if raw not in files or files[raw]["schema"] != "raw-bytes-v1" or files[raw]["role"] != "raw":
        raise BundleError("Missing planetary raw source")
    body = payloads[raw]
    if len(body) != p["size"] or hashlib.sha256(body).hexdigest() != p["sha256"]:
        raise BundleError("Planetary exact source SHA/size mismatch")
    full, external = raw_values(body, p)
    if not np.array_equal(full, a["source_values"]) or not np.array_equal(
        external, a["external_values"]
    ):
        raise BundleError("Planetary raw/canonical values mismatch")
    if m["model"] != dict(
        name=p["name"], body=p["body"], component="internal", generation=p["sha256"]
    ):
        raise BundleError("Planetary scientific identity mismatch")
    if m["references"] != dict(publication=p["publication"], license=p["license"]) or m[
        "coverage"
    ] != {"requested": None, "actual": None}:
        raise BundleError("Planetary references/coverage mismatch")
    if (
        m["versions"]["parser"] != "planetary-pinned-text-v1"
        or m["versions"]["converter"] != "planetary-resolved-prefix-v1"
    ):
        raise BundleError("Unknown planetary algorithm version")
    if (
        len(m["quality"]) != 1
        or set(m["quality"][0]) != {"source_records"}
        or len(m["quality"][0]["source_records"]) != 1
    ):
        raise BundleError("Planetary source record count mismatch")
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
        raise BundleError("Planetary source record schema mismatch")
    expected = dict(
        path=raw,
        request_url=p["url"],
        version=f"planetary-{p['id']}-pinned-v1",
        sha256=p["sha256"],
        size=p["size"],
        coverage={"profile": p["id"], "static": True, "source_origin": p["origin"]},
    )
    if any(r[k] != v for k, v in expected.items()):
        raise BundleError("Planetary source identity mismatch")
    if (
        r["mode"] not in {"network", "validated_cache", "offline_replay", "local_import"}
        or not isinstance(r["final_url"], str)
        or (
            not r["final_url"].startswith("file:")
            if r["mode"] == "local_import"
            else r["final_url"] != p["url"]
        )
    ):
        raise BundleError("Planetary acquisition mode/URL mismatch")
    if (
        any(m["origin"][k] != r[k] for k in ["request_url", "final_url", "retrieved_at"])
        or m["origin"]["release"] != p["sha256"]
        or m["origin"]["mode"]
        not in {"gt_archive" if p["origin"] == "gt_archive" else r["mode"], "offline_replay"}
    ):
        raise BundleError("Planetary origin mismatch")
    processing = m["processing"]
    if (
        not processing
        or processing[0] != preparation(p)
        or any(
            x.get("operation") not in {"export_planetary", "verified_offline_replay"}
            for x in processing[1:]
        )
    ):
        raise BundleError("Planetary preparation/history mismatch")
    if m["gt_profile"]["limitations"][: len(limitations(p))] != limitations(p):
        raise BundleError("Planetary limitations removed or changed")
    legacy = False
    expected_paths = {base, raw}
    for e in processing[1:]:
        if e["operation"] == "verified_offline_replay":
            if (
                set(e) != {"operation", "manifest_sha256"}
                or not isinstance(e["manifest_sha256"], str)
                or re.fullmatch("[0-9a-f]{64}", e["manifest_sha256"]) is None
                or m["origin"]["mode"] != "offline_replay"
                or m["origin"]["reference_bundle"] is None
            ):
                raise BundleError("Planetary verified replay history mismatch")
            continue
        if (
            set(e)
            != {
                "operation",
                "target",
                "profile",
                "source_manifest_sha256",
                "gt_epoch_label",
                "truncated_degrees",
            }
            or e["profile"] != p["id"]
            or e["target"] not in {"canonical", "gt-legacy"}
            or not isinstance(e["source_manifest_sha256"], str)
            or re.fullmatch("[0-9a-f]{64}", e["source_manifest_sha256"]) is None
        ):
            raise BundleError("Planetary export metadata mismatch")
        is_gt = e["target"] == "gt-legacy"
        if e["gt_epoch_label"] != (p["gt_epoch_label"] if is_gt else None) or e[
            "truncated_degrees"
        ] != (
            [p["gt_degree"] + 1, p["source_degree"]]
            if is_gt and p["source_degree"] > p["gt_degree"]
            else None
        ):
            raise BundleError("Planetary epoch label/truncation mismatch")
        legacy = is_gt
    if legacy:
        path = f"gt/{p['model']}-internal.npy"
        expected_paths.add(path)
        if (
            path not in files
            or files[path]["schema"] != PLANETARY_LEGACY
            or files[path]["role"] != "gt"
            or payloads[path] != encode_shc_legacy(p["gt_epoch_label"], a["coefficients"])
        ):
            raise BundleError("Planetary GT legacy bytes mismatch; pickle not executed")
    if set(files) != expected_paths or m["science"] != science(p, legacy):
        raise BundleError("Planetary science/inventory mismatch")
    if m["gt_profile"]["profile"] != (
        "gtsimulation-0.4.1-planetary-static-resolved-v1" if legacy else None
    ):
        raise BundleError("Planetary GT profile mismatch")
