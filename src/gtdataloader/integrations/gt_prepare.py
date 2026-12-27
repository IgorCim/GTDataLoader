"""Manifest-bound external GT inputs, separate from preserved export targets."""

from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import shutil
import uuid

import numpy as np

from gtdataloader import __version__
from gtdataloader.errors import RequestError, DriverDataError, EnvironmentFailure
from gtdataloader.validation.bundle import inspect as inspect_source
from gtdataloader.validation.gauss import load_arrays
from gtdataloader.gauss_types import natural_indices, IGRF_SCHEMA
from gtdataloader.earth_profiles import PROFILES as EARTH
from gtdataloader.planetary_profiles import PROFILES as PLANETS

SCHEMA = "gt-external-input-v1"


def _load(checked, schema):
    row = next(
        (
            x
            for x in checked["metadata"]["files"]
            if x["schema"] == schema and x["role"] == "canonical"
        ),
        None,
    )
    if row is None:
        return None
    return load_arrays((Path(checked["bundle"]) / row["path"]).read_bytes())


def _npz(a):
    out = io.BytesIO()
    np.savez(out, **a)
    return out.getvalue()


def _identity(checked):
    from gtdataloader.shc_types import SHC_SCHEMA
    from gtdataloader.earth_profiles import EARTH_SCHEMA
    from gtdataloader.planetary_profiles import PLANETARY_SCHEMA

    frame = checked["metadata"]["science"]["coordinates"]
    a = _load(checked, IGRF_SCHEMA)
    if a is not None:
        return (
            dict(
                family="gauss",
                model="IGRF",
                component="core",
                version=int(a["generation"]),
                body="Earth",
                radius_km=6371.2,
                normalization="Schmidt semi-normalised",
                frame=frame,
            ),
            True,
            None,
        )
    a = _load(checked, SHC_SCHEMA)
    if a is not None:
        version = float(checked["metadata"]["model"]["generation"])
        component = checked["metadata"]["model"]["component"]
        anchor = float(a["b0_times"][0]) if component == "static" else None
        return (
            dict(
                family="gauss",
                model="CHAOS",
                component=component,
                version=version,
                body="Earth",
                radius_km=6371.2,
                normalization="Schmidt semi-normalised",
                frame=frame,
            ),
            component == "core",
            anchor,
        )
    a = _load(checked, EARTH_SCHEMA)
    if a is not None:
        p = EARTH[int(a["profile"])]
        model = {"CM6": "CM", "COV-OBS": "COV_OBS", "LCS": "LCS", "SIFM": "SIFM"}[p["model"]]
        version = {"CM": 6, "COV_OBS": 2, "LCS": 1, "SIFM": None}[model]
        dynamic = p["closed"] is not None
        return (
            dict(
                family="gauss",
                model=model,
                component="core" if dynamic else "static",
                version=version,
                body="Earth",
                radius_km=6371.2,
                normalization="Schmidt semi-normalised",
                frame=frame,
            ),
            dynamic,
            float(a["source_times"][0]) if not dynamic else None,
        )
    a = _load(checked, PLANETARY_SCHEMA)
    if a is not None:
        p = PLANETS[int(a["profile"])]
        return (
            dict(
                family="gauss",
                model=p["name"],
                component="static" if p["name"] == "Langlais2019" else "core",
                version=None,
                body=p["body"],
                radius_km=p["reference_radius_km"],
                normalization="Schmidt semi-normalised",
                frame=p["frame"],
            ),
            False,
            None,
        )
    raise RequestError("This input family is not implemented by prepare_gt yet")


def _gauss_payload(selected):
    n = np.asarray(selected["n"], dtype="<i2")
    m = np.asarray(selected["m"], dtype="<i2")
    k = np.asarray(selected["kind"], dtype="u1")
    degree = int(max(n))
    full_n, full_m, full_k = natural_indices(degree)
    values = np.zeros(len(full_n), dtype="<f8")
    presence = np.zeros(len(full_n), dtype=bool)
    lookup = {
        (int(nn), int(mm), int(kk)): i for i, (nn, mm, kk) in enumerate(zip(full_n, full_m, full_k))
    }
    for nn, mm, kk, v, p in zip(n, m, k, selected["coefficients"], selected["presence"]):
        i = lookup[int(nn), int(mm), int(kk)]
        values[i] = v
        presence[i] = p
    return dict(
        n=full_n,
        m=full_m,
        kind=full_k,
        coefficients=values,
        presence=presence,
        degree=np.array(degree, dtype="<u2"),
    )


def _remove_owned(folder, owner, prefix):
    target = folder.resolve()
    parent = owner.resolve()
    if (
        folder.exists()
        and not folder.is_symlink()
        and target.parent == parent
        and folder.name.startswith(prefix)
    ):
        shutil.rmtree(folder)


def _write(output_dir, source, identity, temporal, payload, payload_schema):
    output = Path(output_dir).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex
    temporary = output / (".gt-input-" + token + ".partial")
    final = output / ("gt-input-" + token)
    temporary.mkdir()
    try:
        shutil.copytree(source, temporary / "source")
        (temporary / "input.npz").write_bytes(payload)
        checked = inspect_source(temporary / "source")
        files = []
        for path in sorted(temporary.rglob("*")):
            if path.is_file():
                body = path.read_bytes()
                files.append(
                    dict(
                        path=path.relative_to(temporary).as_posix(),
                        size=len(body),
                        sha256=hashlib.sha256(body).hexdigest(),
                    )
                )
        manifest = dict(
            schema=SCHEMA,
            identity=identity,
            time=temporal,
            payload=dict(path="input.npz", schema=payload_schema),
            source=dict(
                manifest="source/manifest.json",
                validation="source/validation.json",
                manifest_sha256=checked["manifest_sha256"],
            ),
            files=files,
            producer=dict(name="gtdataloader", version=__version__),
        )
        body = (json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n").encode(
            "utf-8"
        )
        (temporary / "gt-input.json").write_bytes(body)
        from .gt_validate import validate_gt_input

        validate_gt_input(temporary)
        temporary.rename(final)
    except Exception:
        # Delete only the newly created UUID staging folder, never any caller path.
        _remove_owned(temporary, output, ".gt-input-" + token + ".partial")
        raise
    return dict(
        passed=True,
        schema=SCHEMA,
        bundle=str(final),
        manifest=str(final / "gt-input.json"),
        gt_input_file=str(final / "gt-input.json"),
        identity=identity,
        time=temporal,
        gt_compatible=True,
        requires_gt_external_input_protocol=1,
        limitations=_limitations(identity, temporal),
        **({"requires_gt_companion": "0.4.1+gtdl.2"}
           if payload_schema == "drivers-t96-hro-v1" else {}),
    )


def _limitations(identity, temporal):
    result = [
        "Requires GT companion public external input protocol v1; original GT 0.4.1 does not implement these new keywords"
    ]
    family = identity["family"]
    if family == "gauss":
        result.append(
            "Exact-date snapshots reject date changes; static fields retain their static law"
        )
        if temporal["kind"] == "native-year":
            result.append(
                "Native source epoch requires explicit coefficient_epoch; its mapping to the simulation UTC context is not inferred or certified"
            )
    elif family == "earth-reference":
        result.append(
            "Full IGRF14 series covers closed interval 1900-01-01 through 2030-01-01 UTC, with calendar interpolation and 2025-2030 SV"
        )
    elif family == "drivers":
        result.append(
            "Containing hour/five-minute interval is left-closed and right-open; no gap filling or out-of-coverage fallback"
        )
        result.append(
            "NRLMSIS requires an explicit daily/storm-time mode and verified observed 81-day window"
            if identity["model"] == "NRLMSIS"
            else "Tsyganenko requires a separate explicit full IGRF14 reference; new external path uses published Re=6371.2 km"
        )
    elif family == "mio":
        result.extend(
            [
                "Explicit F10.7 in sfu and acknowledgement of unverified quiet-time/QD applicability are mandatory",
                "Uses full primary/induced Fourier tensors; current-sheet field at 110 km needs an explicit one-sided choice",
                "Numeric interoperability does not certify empirical applicability or forecast validity",
            ]
        )
    elif family == "jf12":
        result.extend(
            [
                "Dimensionless unit vector RMS; GT applies magnetic amplitudes once",
                "Periodic lower-cell lookup; supported generated grids 4..128, not 512 cubed",
            ]
        )
    return result


def _prepare_gt(bundle, output_dir, *, model=None, at=None, purpose="model"):
    """Prepare an explicit GT input, preserving all source provenance and bytes."""
    from gtdataloader import api

    checked = inspect_source(bundle)
    from gtdataloader.services.driver_results import _driver
    from .gt_driver_contract import driver_identity, driver_time, driver_profile, PROFILES
    from gtdataloader.services.mio_results import mio_content
    from .gt_mio_contract import mio_identity

    mio = mio_content(checked)
    if mio is not None:
        identity = mio_identity(mio, checked["metadata"])
        aliases = {1: {"difi6", "difi-6"}, 2: {"cm6-mio", "cm6 mio"}}
        if model is not None and (
            type(model) is not str or model.lower() not in aliases[int(mio["profile"])]
        ):
            raise RequestError("Requested MIO model differs from source release")
        if at is not None or purpose != "model":
            raise RequestError("MIO requires its full Fourier law, not a one-date Gauss snapshot")
        row = next(x for x in checked["metadata"]["files"] if x["schema"] == "ionosphere-mio-v1")
        return _write(
            output_dir,
            checked["bundle"],
            identity,
            dict(kind="mio-fourier", at_utc=None, epoch=None),
            (Path(checked["bundle"]) / row["path"]).read_bytes(),
            "ionosphere-mio-v1",
        )
    from gtdataloader.services.jf12_results import jf12_content
    from .gt_jf12_contract import jf12_identity

    jf12 = jf12_content(checked)
    if jf12 is not None:
        if model is not None and (
            type(model) is not str or model.lower() not in {"jf12", "jf12mod"}
        ):
            raise RequestError("Requested model differs from JF12 realization")
        if at is not None or purpose != "model":
            raise RequestError("A JF12 realization is static and has no epoch")
        row = next(x for x in checked["metadata"]["files"] if x["schema"] == "jf12-unit-grid-v1")
        return _write(
            output_dir,
            checked["bundle"],
            jf12_identity(checked["metadata"]),
            dict(kind="static", at_utc=None, epoch=None),
            (Path(checked["bundle"]) / row["path"]).read_bytes(),
            "jf12-unit-grid-v1",
        )
    content = _driver(checked)
    if content is not None:
        request, arrays, row = content
        if at is not None or purpose != "model":
            raise RequestError(
                "Driver packages contain a full series; no snapshot epoch or reference purpose"
            )
        if model is None:
            if len(request["models"]) != 1:
                raise RequestError("Choose one GT model from this multi-model driver bundle")
            selected = request["models"][0].upper()
        elif type(model) is str:
            selected = model.upper()
        else:
            raise RequestError("Invalid driver model")
        if selected not in PROFILES or selected.lower() not in request["models"]:
            raise RequestError("GT driver model was not selected in this source bundle")
        payload = (Path(checked["bundle"]) / row["path"]).read_bytes()
        return _write(
            output_dir,
            checked["bundle"],
            driver_identity(selected),
            driver_time(arrays, driver_profile(selected, row["schema"])[2]),
            payload,
            row["schema"],
        )
    identity, dynamic, anchor = _identity(checked)
    if model is not None and (
        type(model) is not str or model.casefold() != identity["model"].casefold()
    ):
        raise RequestError("Requested GT model does not match the selected source")
    if purpose == "earth-reference":
        if identity["model"] != "IGRF" or identity["version"] != 14 or at is not None:
            raise RequestError("Earth reference requires full IGRF14, without a snapshot date")
        arrays = _load(checked, IGRF_SCHEMA)
        identity["family"] = "earth-reference"
        row = next(x for x in checked["metadata"]["files"] if x["schema"] == IGRF_SCHEMA)
        payload = (Path(checked["bundle"]) / row["path"]).read_bytes()
        return _write(
            output_dir,
            checked["bundle"],
            identity,
            dict(kind="igrf-series", at_utc=None, epoch=None),
            payload,
            "igrf-reference-v1",
        )
    if purpose != "model":
        raise RequestError("Unknown GT input purpose")
    if dynamic and at is None:
        raise RequestError("A changing Gauss field requires an exact snapshot epoch")
    if not dynamic and at is not None:
        raise RequestError("Static Gauss input has no date or forecast")
    selected = api.select_coefficients(bundle, at if dynamic else anchor)
    if dynamic:
        stamp = selected.get("at_utc")
        epoch = selected.get("decimal_year", selected.get("source_decimal_year"))
        if stamp is None and epoch is None:
            if type(at) in {int, float}:
                epoch = float(at)
            else:
                try:
                    epoch = float(at)
                except (ValueError, TypeError) as exc:
                    raise RequestError("No unambiguous UTC or native epoch was selected") from exc
        temporal = dict(
            kind="utc" if stamp is not None else "native-year",
            at_utc=stamp,
            epoch=None if stamp is not None else epoch,
        )
    else:
        temporal = dict(kind="static", at_utc=None, epoch=None)
    # Snapshot exports already validate their raw/canonical linkage. A temporary
    # derivative is copied into the final independent package, not into GT.
    output = Path(output_dir).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    scratch = output / (".evaluated-" + uuid.uuid4().hex)
    scratch.mkdir()
    try:
        if identity["body"] == "Earth":
            evaluated = api.export(
                bundle, scratch, target="canonical", at=at if dynamic else anchor
            )
            source = evaluated["bundle"]
        else:
            source = checked["bundle"]
        return _write(
            output, source, identity, temporal, _npz(_gauss_payload(selected)), "gauss-fixed-v1"
        )
    finally:
        # This unique child was created above; no supplied path is recursively removed.
        _remove_owned(scratch, output, ".evaluated-")


def prepare_gt(bundle, output_dir, *, model=None, at=None, purpose="model"):
    """Prepare manifest-bound GT input; GT is needed only by the consumer."""
    try:
        try:
            output = Path(output_dir).expanduser().resolve()
        except (TypeError, ValueError) as exc:
            raise RequestError("Invalid GT output directory") from exc
        return _prepare_gt(bundle, output, model=model, at=at, purpose=purpose)
    except OSError as exc:
        raise EnvironmentFailure("Cannot write the explicit GT input package") from exc
