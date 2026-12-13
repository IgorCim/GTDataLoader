"""Atomic legacy bundle exports. Layouts and manifest fields are unchanged."""

from datetime import timezone
from pathlib import Path
import hashlib
import json
import shutil
import tempfile
import numpy as np


def write_omni(output_dir, rows, raw, sources, start, end, model, count, *, clock):
    parent = Path(output_dir).expanduser().resolve()
    parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".omni-", dir=parent))
    try:
        np.save(staging / "inputs.npy", rows, allow_pickle=False)
        for filename, body in raw.items():
            (staging / filename).write_bytes(body)
        manifest = {
            "schema": "gt-omni-inputs-v1",
            "model": model,
            "rows": count,
            "start": start.isoformat() + "Z",
            "end_exclusive": end.isoformat() + "Z",
            "time_system": "UTC",
            "sampling": "hourly interval start",
            "selection": "containing hour; no interpolation",
            "units": {"pressure": "nPa", "Dst": "nT", "By": "nT", "Bz": "nT"},
            "imf_coordinates": "GSM",
            "sources": sources,
            "retrieved_at": clock.now(timezone.utc).isoformat(),
            "input_sha256": hashlib.sha256((staging / "inputs.npy").read_bytes()).hexdigest(),
        }
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        bundle = parent / ("omni-" + staging.name.removeprefix(".omni-"))
        staging.rename(bundle)
    except BaseException:
        if staging.resolve().parent != parent:
            raise RuntimeError("Unexpected staging directory.")
        shutil.rmtree(staging)
        raise
    return {
        "input_file": str(bundle / "inputs.npy"),
        "manifest": str(bundle / "manifest.json"),
        "rows": count,
        "model": model,
    }


def write_ta15(
    output_dir,
    rows,
    raw,
    sources,
    start,
    end,
    allow_interpolated,
    *,
    validate_inputs,
    compatibility_note,
    clock,
):
    parent = Path(output_dir).expanduser().resolve()
    parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".ta15-", dir=parent))
    try:
        np.save(staging / "inputs.npy", rows, allow_pickle=False)
        validate_inputs(staging / "inputs.npy")
        for name, body in raw.items():
            (staging / name).write_bytes(body)
        manifest = {
            "schema": "gt-ta15-inputs-v1",
            "model": "15B",
            "rows": len(rows),
            "start": start.isoformat() + "Z",
            "end_exclusive": end.isoformat() + "Z",
            "time_system": "UTC",
            "sampling": "5 minutes; containing slot; no interpolation by addon",
            "units": ["nPa", "nT", "nT", "dimensionless"],
            "parameter_order": ["Pdyn", "By_GSW", "Bz_GSW", "B_index"],
            "allow_provider_interpolation": allow_interpolated,
            "provider_interpolated_rows": int(
                np.sum((rows["imf_flag"] == 2) | (rows["sw_flag"] == 2))
            ),
            "compatibility_note": compatibility_note,
            "sources": sources,
            "retrieved_at": clock.now(timezone.utc).isoformat(),
            "input_sha256": hashlib.sha256((staging / "inputs.npy").read_bytes()).hexdigest(),
        }
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        bundle = parent / ("ta15-" + staging.name.removeprefix(".ta15-"))
        staging.rename(bundle)
    except BaseException:
        if staging.resolve().parent != parent:
            raise RuntimeError("Unexpected staging directory.")
        shutil.rmtree(staging)
        raise
    return {
        "input_file": str(bundle / "inputs.npy"),
        "manifest": str(bundle / "manifest.json"),
        "rows": len(rows),
        "model": "15B",
        "compatibility_note": compatibility_note,
    }


def write_msis(
    output_dir,
    body,
    url,
    prepared,
    start,
    end,
    source_mode,
    source_retrieved_at,
    cache_dir,
    *,
    clock,
    run_worker,
    validate_inputs,
    save_cache,
):
    parent = Path(output_dir).expanduser().resolve()
    parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".msis-", dir=parent))
    try:
        (staging / url.rsplit("/", 1)[-1]).write_bytes(body)
        (staging / "selected.csv").write_text(prepared, encoding="utf-8")
        worker = run_worker(staging / "selected.csv", start, end, staging / "inputs.npy")
        if worker.returncode:
            raise ValueError("pymsis input preparation failed: " + worker.stderr[-2000:])
        rows = validate_inputs(staging / "inputs.npy")
        expected_dates = np.arange(np.datetime64(start), np.datetime64(end), np.timedelta64(1, "h"))
        if not np.array_equal(rows["date"], expected_dates):
            raise ValueError(
                "Prepared atmospheric timestamps do not match the requested UTC interval."
            )
        manifest = {
            "schema": "gt-msis-inputs-v1",
            "rows": len(rows),
            "start": start.isoformat() + "Z",
            "end_exclusive": end.isoformat() + "Z",
            "source": url,
            "source_file": url.rsplit("/", 1)[-1],
            "source_sha256": hashlib.sha256(body).hexdigest(),
            "source_mode": source_mode,
            "source_retrieved_at": source_retrieved_at,
            "cache_max_age_seconds": 10800 if cache_dir is not None else None,
            "retrieved_at": source_retrieved_at,
            "created_at": clock.now(timezone.utc).isoformat(),
            "input_sha256": hashlib.sha256((staging / "inputs.npy").read_bytes()).hexdigest(),
            "pymsis_version": worker.stdout.strip(),
            "time_system": "UTC",
            "policy": "observed only; no interpolation; previous-day F107 and 57-hour Ap history via pymsis",
            "units": {"f107": "sfu", "f107a": "sfu", "ap": "index"},
            "sampling": "hourly stored; daily F107/F107a/Ap; 3-hourly ap",
        }
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        bundle = parent / ("msis-" + staging.name.removeprefix(".msis-"))
        staging.rename(bundle)
    except BaseException:
        if staging.resolve().parent != parent:
            raise RuntimeError("Unexpected staging directory.")
        shutil.rmtree(staging)
        raise
    if source_mode == "network":
        try:
            save_cache(cache_dir, url, body, source_retrieved_at)
        except BaseException:
            if bundle.resolve().parent != parent:
                raise RuntimeError("Unexpected bundle directory.")
            shutil.rmtree(bundle)
            raise
    return {
        "input_file": str(bundle / "inputs.npy"),
        "manifest": str(bundle / "manifest.json"),
        "rows": len(rows),
        "model": "nrlmsis",
        "source_mode": source_mode,
        "source_retrieved_at": source_retrieved_at,
        "space_weather_file": str(bundle / "selected.csv"),
    }
