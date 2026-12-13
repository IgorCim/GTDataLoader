"""Independent source/numeric/provenance/snapshot/legacy consistency checks."""

from datetime import datetime, timezone
import hashlib
import numpy as np
from gtdataloader.bspline import evaluate_spline
from gtdataloader.errors import BundleError
from gtdataloader.earth_profiles import (
    PROFILES,
    EARTH_SCHEMA,
    EARTH_SNAPSHOT,
    EARTH_LEGACY,
    indices,
    knots_for,
    selected_slice,
    science,
    limitations,
)
from gtdataloader.shc_types import block_indices
from gtdataloader.shc_encoding import encode_shc_legacy, full_vector
from gtdataloader.validation.gauss import load_arrays


def need(a, key, dtype, shape):
    value = a.get(key)
    if (
        not isinstance(value, np.ndarray)
        or value.dtype != np.dtype(dtype)
        or value.shape != shape
        or not np.all(np.isfinite(value))
    ):
        raise BundleError("Earth dtype/shape/finite mismatch: " + key)
    return value


def profile(a):
    need(a, "profile", "<i2", ())
    if int(a["profile"]) not in PROFILES:
        raise BundleError("Unknown Earth component profile")
    return PROFILES[int(a["profile"])]


def check_indices(a, p):
    n, m, k = indices(p)
    for key, dtype, value in [
        ("n", "<i2", n),
        ("m", "<i2", m),
        ("kind", "u1", k),
        ("presence", "?", np.ones(len(n), dtype="?")),
    ]:
        need(a, key, dtype, value.shape)
        if not np.array_equal(a[key], value):
            raise BundleError("Earth natural order/presence mismatch")
    return len(n)


def validate_earth_arrays(a):
    if set(a) != {
        "profile",
        "source_header",
        "source_times",
        "source_values",
        "n",
        "m",
        "kind",
        "presence",
        "knots",
        "coefficients",
    }:
        raise BundleError("Earth canonical members mismatch")
    p = profile(a)
    width = check_indices(a, p)
    need(a, "source_header", "<i4", (len(p["header"]),))
    if not np.array_equal(a["source_header"], p["header"]):
        raise BundleError("Earth exact source header mismatch")
    size = 99 if p["id"] == 3 else p["header"][2]
    times = need(a, "source_times", "<f8", (size,))
    if np.any(np.diff(times) <= 0) or np.any(times < 1800) or np.any(times > 2200):
        raise BundleError("Earth time axis mismatch")
    source_width = 224 if p["id"] == 3 else (p["header"][1] + 1) ** 2 - p["header"][0] ** 2
    raw = need(a, "source_values", "<f8", (95 if p["id"] == 3 else size, source_width))
    knots = knots_for(p, times)
    need(a, "knots", "<f8", knots.shape)
    if not np.array_equal(a["knots"], knots):
        raise BundleError("Earth knot law mismatch")
    c = need(a, "coefficients", "<f8", (len(knots) - p["order"], width))
    selected = raw[:, selected_slice(p)]
    try:
        with np.errstate(over="raise", invalid="raise"):
            if p["id"] == 3:
                if not np.array_equal(c, selected):
                    raise BundleError("COV-OBS original spline coefficients changed")
                error = 0.0
            else:
                fitted = c[0] if p["order"] == 1 else evaluate_spline(knots, c, p["order"], times)
                error = float(np.max(abs(fitted - selected)))
                if error > p["fit_atol"]:
                    raise BundleError("Earth fit exceeds fixed scientific tolerance")
            if p["source"] == "sifm" and not np.array_equal(raw[0, 195:], raw[1, 195:]):
                raise BundleError("SIFM static terms vary")
    except (ValueError, FloatingPointError) as exc:
        raise BundleError("Invalid Earth spline evaluation") from exc
    return p, error


def validate_earth_snapshot(a):
    if set(a) != {"profile", "epoch_year", "n", "m", "kind", "presence", "coefficients"}:
        raise BundleError("Earth snapshot members mismatch")
    p = profile(a)
    width = check_indices(a, p)
    year = float(need(a, "epoch_year", "<f8", ()))
    need(a, "coefficients", "<f8", (width,))
    if (
        not 1800 <= year <= 2200
        or p["closed"] is not None
        and not p["closed"][0] <= year <= p["closed"][1]
    ):
        raise BundleError("Earth snapshot outside scientific validity")
    return p


def preparation(p, comments, error):
    return dict(
        operation="prepare_earth",
        profile=p["id"],
        source_time_scale=p["time"],
        validity_source_year_closed=p["closed"],
        comments=comments,
        fit_atol_nt=p["fit_atol"],
        max_snapshot_fit_error_nt=error,
        source_component_degrees=p["selected"],
        cm6_header_resolution="published_half_year_knots" if p["id"] == 1 else None,
    )


def validate_earth_links(m, payloads):
    if not any(x["schema"] in {EARTH_SCHEMA, EARTH_SNAPSHOT, EARTH_LEGACY} for x in m["files"]):
        return
    files = {x["path"]: x for x in m["files"]}
    base = "canonical/earth.npz"
    if (
        base not in files
        or files[base]["schema"] != EARTH_SCHEMA
        or files[base]["role"] != "canonical"
    ):
        raise BundleError("Missing Earth base model")
    a = load_arrays(payloads[base])
    p, error = validate_earth_arrays(a)
    raw = "raw/" + p["filename"]
    if raw not in files or files[raw]["schema"] != "raw-bytes-v1":
        raise BundleError("Missing Earth raw source")
    body = payloads[raw]
    if len(body) != p["size"] or hashlib.sha256(body).hexdigest() != p["sha256"]:
        raise BundleError("Earth exact raw SHA/size mismatch")
    lines = body.decode("utf-8").splitlines()
    comments = [x for x in lines if x.lstrip().startswith("#")]
    numeric = [x for x in lines if x.strip() and not x.lstrip().startswith("#")]
    if p["id"] == 3:
        if numeric.pop(0).strip() != "mod014":
            raise BundleError("COV-OBS source name mismatch")
        head = np.fromstring(numeric.pop(0), sep=" ")
        times = head[3:]
        header = head[:3]
        values = np.fromstring(" ".join(numeric), sep=" ").reshape(95, 224)
    else:
        header = np.fromstring(numeric.pop(0), sep=" ")
        times = np.fromstring(numeric.pop(0), sep=" ")
        rows = np.fromstring(" ".join(numeric), sep=" ").reshape(-1, len(times) + 2)
        values = rows[:, 2:].T
        n, order, kind = block_indices(p["header"][0], p["header"][1])
        if not np.array_equal(rows[:, 0], n) or not np.array_equal(
            rows[:, 1], np.where(kind, -order, order)
        ):
            raise BundleError("Earth raw natural order mismatch")
    if (
        not np.array_equal(header, a["source_header"])
        or not np.array_equal(times, a["source_times"])
        or not np.array_equal(values, a["source_values"])
    ):
        raise BundleError("Earth raw/canonical values mismatch")
    if m["model"] != dict(
        name=p["model"], body="Earth", component=p["component"], generation=p["version"]
    ) or {**m["science"], "exported_degrees": None} != science(p):
        raise BundleError("Earth scientific identity mismatch")
    if m["references"] != dict(publication=p["publication"], license=None) or m["coverage"] != {
        "requested": None,
        "actual": None,
    }:
        raise BundleError("Earth references/coverage mismatch")
    if (
        m["versions"]["parser"] != "earth-primary-text-v1"
        or m["versions"]["converter"] != "earth-bspline-v1"
    ):
        raise BundleError("Unknown Earth algorithm version")
    if (
        len(m["quality"]) != 1
        or set(m["quality"][0]) != {"source_records"}
        or len(m["quality"][0]["source_records"]) != 1
    ):
        raise BundleError("Earth source record count mismatch")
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
        raise BundleError("Earth source record schema mismatch")
    if any(
        r[k] != v
        for k, v in dict(
            path=raw,
            request_url=p["url"],
            version=f"earth-{p['id']}-primary-v1",
            sha256=p["sha256"],
            size=p["size"],
            coverage={"profile": p["id"], "validity_source_year_closed": p["closed"]},
        ).items()
    ):
        raise BundleError("Earth source identity mismatch")
    if (
        r["mode"] not in {"network", "validated_cache", "offline_replay", "local_import"}
        or not isinstance(r["final_url"], str)
        or (
            not r["final_url"].startswith("file:")
            if r["mode"] == "local_import"
            else r["final_url"] != p["url"]
        )
    ):
        raise BundleError("Earth acquisition mode/URL mismatch")
    if (
        any(m["origin"][k] != r[k] for k in ["request_url", "final_url", "retrieved_at"])
        or m["origin"]["release"] != f"{p['model']}-{p['version']}/{p['component']}"
        or m["origin"]["mode"] not in {r["mode"], "offline_replay"}
    ):
        raise BundleError("Earth origin mismatch")
    prepares = [
        x for x in m["processing"] if isinstance(x, dict) and x.get("operation") == "prepare_earth"
    ]
    if len(prepares) != 1:
        raise BundleError("Earth preparation count mismatch")
    declared = prepares[0]
    expected = preparation(p, comments, error)
    if (
        set(declared) != set(expected)
        or any(declared[k] != v for k, v in expected.items() if k != "max_snapshot_fit_error_nt")
        or type(declared.get("max_snapshot_fit_error_nt")) not in {int, float}
        or abs(declared["max_snapshot_fit_error_nt"] - error) > 1e-9
    ):
        raise BundleError("Earth preparation metadata mismatch")
    if m["gt_profile"]["limitations"][: len(limitations(p))] != limitations(p):
        raise BundleError("Earth limitations removed or changed")
    exports = [
        x for x in m["processing"] if isinstance(x, dict) and x.get("operation") == "export_earth"
    ]
    expected_paths = {base, raw}
    legacy = False
    if exports:
        e = exports[-1]
        target = e.get("target")
        at = e.get("at_source_year")
        if target not in {"canonical", "gt-legacy"}:
            raise BundleError("Earth export target mismatch")
        if at is None:
            if target != "canonical":
                raise BundleError("Earth legacy needs snapshot")
        else:
            if type(at) not in {float, int} or not np.isfinite(at):
                raise BundleError("Invalid Earth snapshot year")
            path = "canonical/snapshot.npz"
            if (
                path not in files
                or files[path]["schema"] != EARTH_SNAPSHOT
                or files[path]["role"] != "canonical"
            ):
                raise BundleError("Missing Earth snapshot")
            snap = load_arrays(payloads[path])
            sp = validate_earth_snapshot(snap)
            v = (
                a["coefficients"][0]
                if p["order"] == 1
                else evaluate_spline(
                    a["knots"], a["coefficients"], p["order"], np.array([at], dtype="<f8")
                )[0]
            )
            if (
                sp != p
                or float(snap["epoch_year"]) != at
                or not np.allclose(v, snap["coefficients"], rtol=0, atol=1e-9)
            ):
                raise BundleError("Earth snapshot/base mismatch")
            if e.get("at_utc") is not None:
                if p["time"] == "source_decimal_year_only":
                    raise BundleError("Unsupported Earth UTC interpretation")
                stamp = datetime.fromisoformat(e["at_utc"].replace("Z", "+00:00"))
                if (
                    stamp.tzinfo is None
                    or stamp.utcoffset().total_seconds() != 0
                    or 2000
                    + (stamp - datetime(2000, 1, 1, tzinfo=timezone.utc)).total_seconds()
                    / 86400
                    / 365.25
                    != at
                ):
                    raise BundleError("Earth UTC/source time mismatch")
                seconds = (stamp - datetime(2000, 1, 1, tzinfo=timezone.utc)).total_seconds()
                if (
                    p["closed"] is not None
                    and not (p["closed"][0] - 2000) * 365.25 * 86400
                    <= seconds
                    <= (p["closed"][1] - 2000) * 365.25 * 86400
                ):
                    raise BundleError("Earth UTC outside scientific validity")
            expected_paths.add(path)
            if target == "gt-legacy":
                path = f"gt/earth-{p['id']}-snapshot.npy"
                if (
                    path not in files
                    or files[path]["schema"] != EARTH_LEGACY
                    or files[path]["role"] != "gt"
                    or payloads[path] != encode_shc_legacy(at, full_vector(snap))
                ):
                    raise BundleError("Earth legacy bytes mismatch; pickle not executed")
                expected_paths.add(path)
                legacy = True
        if e.get("padded_degrees") != (
            [1, p["selected"][0] - 1] if target == "gt-legacy" and p["selected"][0] > 1 else None
        ):
            raise BundleError("Earth padding declaration mismatch")
    if set(files) != expected_paths or m["science"] != science(p, legacy):
        raise BundleError("Unexpected Earth files/exported degrees")
    if m["gt_profile"]["profile"] != (
        "gtsimulation-0.4.1-single-epoch-gauss-snapshot-v1" if legacy else None
    ):
        raise BundleError("Earth GT profile mismatch")
