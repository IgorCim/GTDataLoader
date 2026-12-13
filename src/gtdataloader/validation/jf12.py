"""Bounded field/recipe/science consistency and numerical seed reconstruction."""

import hashlib
import re
import numpy as np
from gtdataloader.errors import BundleError, RequestError
from gtdataloader.jf12_requests import JF12Request, validate_parameters
from gtdataloader.jf12_profiles import (
    JF12_SCHEMA,
    JF12_MAT,
    MAX_GRID,
    ALGORITHM,
    PARAMETERS,
    FLOAT32_ATOL,
    RMS_ATOL,
    MEAN_ATOL,
    DIVERGENCE_RTOL,
    BAND_ENERGY_ATOL,
    parameters,
    recipe_bytes,
    science,
    limitations,
    preparation,
)
from gtdataloader.jf12_math import realize, statistics
from gtdataloader.jf12_encoding import encode_jf12_mat
from gtdataloader.validation.gauss import load_arrays


def need(a, key, dtype, shape):
    v = a.get(key)
    if (
        not isinstance(v, np.ndarray)
        or v.dtype != np.dtype(dtype)
        or v.shape != shape
        or not np.all(np.isfinite(v))
    ):
        raise BundleError("JF12 dtype/shape/finite mismatch: " + key)
    return v


def validate_jf12_arrays(a):
    if set(a) != {"Gx", "Gy", "Gz", "algorithm", "numpy_version", *PARAMETERS}:
        raise BundleError("JF12 canonical members mismatch")
    if int(need(a, "algorithm", "u1", ())) != 1:
        raise BundleError("Unknown JF12 algorithm code")
    n = int(need(a, "grid", "<u2", ()))
    if not 4 <= n <= MAX_GRID or n & (n - 1):
        raise BundleError("JF12 grid exceeds bounded release profile")
    need(a, "seed", "<u4", ())
    for key in ["box_size", "l_min", "l_max", "spectral_index"]:
        need(a, key, "<f8", ())
    version = need(a, "numpy_version", "<u2", (3,))
    if not (2, 1, 3) <= tuple(int(v) for v in version) < (2, 6, 0):
        raise BundleError("Unsupported recorded NumPy generation version")
    for key in ["Gx", "Gy", "Gz"]:
        need(a, key, "<f4", (n, n, n))
    try:
        validate_parameters(JF12Request(**parameters(a), algorithm=ALGORITHM))
    except RequestError as exc:
        raise BundleError("JF12 canonical parameters violate the generation contract") from exc
    stats = statistics(a)
    if (
        abs(stats["vector_rms"] - 1) > RMS_ATOL
        or max(abs(x) for x in stats["mean"]) > MEAN_ATOL
        or stats["spectral_divergence_relative"] > DIVERGENCE_RTOL
        or stats["out_of_band_energy_fraction"] > BAND_ENERGY_ATOL
    ):
        raise BundleError("JF12 unit-grid physical consistency failed")
    expected = realize(parameters(a))
    if any(
        not np.allclose(a[k], expected[k], rtol=0, atol=FLOAT32_ATOL) for k in ["Gx", "Gy", "Gz"]
    ):
        raise BundleError(
            "JF12 field does not reconstruct from declared algorithm/seed/parameters at float32 tolerance"
        )
    return stats


def validate_jf12_links(m, payloads):
    if (
        not any(x["schema"] in {JF12_SCHEMA, JF12_MAT} for x in m["files"])
        and m["model"]["name"] != "JF12mod"
    ):
        return
    files = {x["path"]: x for x in m["files"]}
    base = "canonical/jf12.npz"
    raw = "raw/generation.json"
    if (
        base not in files
        or files[base]["role"] != "canonical"
        or files[base]["schema"] != JF12_SCHEMA
    ):
        raise BundleError("Missing JF12 canonical realization")
    a = load_arrays(payloads[base])
    stats = validate_jf12_arrays(a)
    body = recipe_bytes(a)
    if (
        raw not in files
        or files[raw]["schema"] != "raw-bytes-v1"
        or files[raw]["role"] != "raw"
        or payloads[raw] != body
    ):
        raise BundleError("JF12 full recipe/array digest mismatch")
    digest = hashlib.sha256(body).hexdigest()
    if (
        m["model"]
        != dict(name="JF12mod", body="Galaxy", component="unit-turbulence", generation=ALGORITHM)
        or m["origin"]["request_url"] is not None
        or m["origin"]["final_url"] is not None
        or m["origin"]["release"] != digest
        or m["origin"]["mode"] not in {"generated", "offline_replay"}
    ):
        raise BundleError("JF12 identity/origin mismatch")
    if m["science"] != science() or m["coverage"] != {"requested": None, "actual": None}:
        raise BundleError("JF12 scientific metadata/coverage mismatch")
    if m["references"] != dict(
        publication="https://doi.org/10.1088/2041-8205/761/1/L11",
        license="GPL-3.0-only derived GT generator; upstream attribution retained",
    ):
        raise BundleError("JF12 references mismatch")
    if (
        m["versions"]["parser"] != "jf12-generation-recipe-v1"
        or m["versions"]["converter"] != ALGORITHM
    ):
        raise BundleError("JF12 algorithm version mismatch")
    if len(m["quality"]) != 1 or set(m["quality"][0]) != {"statistics"}:
        raise BundleError("JF12 statistics schema mismatch")
    saved = m["quality"][0]["statistics"]
    if not isinstance(saved, dict) or set(saved) != set(stats) or saved["scope"] != stats["scope"]:
        raise BundleError("JF12 statistics keys/scope mismatch")
    for key in stats:
        if key == "scope":
            continue
        old = saved[key]
        new = stats[key]
        values = old if isinstance(old, list) else [old]
        if (
            len(values) != (3 if isinstance(new, list) else 1)
            or any(type(x) not in {int, float} or not np.isfinite(x) for x in values)
            or not np.allclose(old, new, rtol=0, atol=1e-12)
        ):
            raise BundleError("JF12 statistics are stale or mismatched: " + key)
    if m["gt_profile"]["limitations"] != limitations():
        raise BundleError("JF12 limitations changed or removed")
    history = m["processing"]
    if not history or history[0] != preparation(a):
        raise BundleError("JF12 preparation metadata mismatch")
    exported = False
    for step in history[1:]:
        op = step.get("operation")
        if op == "verified_offline_replay":
            ok = set(step) == {"operation", "manifest_sha256"}
            d = step.get("manifest_sha256")
        elif op == "export_jf12":
            ok = set(step) == {"operation", "target", "source_manifest_sha256"} and step.get(
                "target"
            ) in {"canonical", "gt-mat"}
            d = step.get("source_manifest_sha256")
            exported = step.get("target") == "gt-mat"
        else:
            raise BundleError("Unknown JF12 processing operation")
        if (
            not ok
            or not isinstance(d, str)
            or re.fullmatch("[0-9a-f]{64}", d) is None
            or m["origin"]["mode"] != "offline_replay"
            or m["origin"]["reference_bundle"] is None
        ):
            raise BundleError("JF12 replay/export history mismatch")
    expected = {base, raw}
    if exported:
        path = "gt/jf12-turbulence.mat"
        expected.add(path)
        if (
            path not in files
            or files[path]["role"] != "gt"
            or files[path]["schema"] != JF12_MAT
            or payloads[path] != encode_jf12_mat(a)
        ):
            raise BundleError("JF12 numeric MAT bytes mismatch; no untrusted MAT reader used")
    if set(files) != expected or m["gt_profile"]["profile"] != (
        "gtsimulation-0.4.1-jf12-mat-v1" if exported else None
    ):
        raise BundleError("JF12 inventory/GT profile mismatch")
