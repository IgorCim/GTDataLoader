"""Validate GT input packages without importing or installing GT."""

from pathlib import Path
import math
import numpy as np
from gtdataloader.errors import DriverDataError
from gtdataloader.validation.bundle import inspect as inspect_source
from .gt_io import load_package, numeric_npz, ExternalInputError, require
from .gt_prepare import _identity, _gauss_payload, _load
from gtdataloader.gauss_types import IGRF_SCHEMA


def validate_gt_input(filename):
    try:
        package = load_package(filename)
        source = inspect_source(package.path.parent / "source")
        if package.manifest["identity"]["family"] == "jf12":
            from .gt_jf12_contract import checked_jf12

            checked_jf12(package)
            return dict(
                passed=True,
                schema=package.manifest["schema"],
                bundle=str(package.path.parent),
                manifest=str(package.path),
                identity=package.manifest["identity"],
                time=package.manifest["time"],
                files=len(package.manifest["files"]),
                scope="complete original generation/seed/FFT consistency validation and exact unit-grid GT input",
                gt_compatible=True,
                requires_gt_external_input_protocol=1,
            )
        if package.manifest["identity"]["family"] == "mio":
            from .gt_mio_contract import checked_mio

            checked_mio(package)
            return dict(
                passed=True,
                schema=package.manifest["schema"],
                bundle=str(package.path.parent),
                manifest=str(package.path),
                identity=package.manifest["identity"],
                time=package.manifest["time"],
                files=len(package.manifest["files"]),
                scope="complete original MIO bundle validation and exact full-tensor GT input",
                geophysical_applicability="unverified; explicit caller acknowledgement required",
                gt_compatible=True,
                requires_gt_external_input_protocol=1,
            )
        if package.manifest["identity"]["family"] == "drivers":
            from .gt_driver_contract import checked_drivers

            checked_drivers(package, package.manifest["identity"]["model"])
            return dict(
                passed=True,
                schema=package.manifest["schema"],
                bundle=str(package.path.parent),
                manifest=str(package.path),
                identity=package.manifest["identity"],
                time=package.manifest["time"],
                files=len(package.manifest["files"]),
                scope="complete original bundle validation, exact canonical bytes and public GT driver protocol",
                gt_compatible=True,
                requires_gt_external_input_protocol=1,
                **({"requires_gt_companion": "0.4.1+gtdl.2"}
                   if package.manifest["payload"]["schema"] == "drivers-t96-hro-v1" else {}),
            )
        identity, dynamic, anchor = _identity(source)
        family = package.manifest["identity"]["family"]
        if family == "earth-reference":
            require(
                identity["model"] == "IGRF" and identity["version"] == 14,
                "Invalid Earth reference model",
            )
            identity["family"] = "earth-reference"
            require(
                package.manifest["time"] == dict(kind="igrf-series", at_utc=None, epoch=None),
                "Invalid reference time law",
            )
            require(
                package.manifest["payload"]["schema"] == "igrf-reference-v1",
                "Invalid reference payload schema",
            )
            row = next(x for x in source["metadata"]["files"] if x["schema"] == IGRF_SCHEMA)
            require(
                package.bodies["input.npz"] == package.bodies["source/" + row["path"]],
                "Reference payload differs from source",
            )
        elif family == "gauss":
            require(
                package.manifest["payload"]["schema"] == "gauss-fixed-v1",
                "Invalid Gauss payload schema",
            )
            schemas = {
                "gauss-snapshot-v1",
                "gauss-shc-snapshot-v1",
                "gauss-earth-snapshot-v1",
                "gauss-planetary-v1",
            }
            rows = [
                x
                for x in source["metadata"]["files"]
                if x["schema"] in schemas and x["role"] == "canonical"
            ]
            require(len(rows) == 1, "A Gauss input requires one evaluated canonical snapshot")
            selected = numeric_npz(package.bodies["source/" + rows[0]["path"]])
            expected = _gauss_payload(selected)
            require(
                set(expected) == set(package.arrays)
                and all(
                    expected[k].dtype == package.arrays[k].dtype
                    and np.array_equal(expected[k], package.arrays[k])
                    for k in expected
                ),
                "Prepared coefficients differ from source snapshot",
            )
            temporal = package.manifest["time"]
            require(
                type(temporal) is dict and set(temporal) == {"kind", "at_utc", "epoch"},
                "Invalid time binding",
            )
            exports = [
                x
                for x in source["metadata"]["processing"]
                if x.get("operation") in {"export_igrf", "export_chaos", "export_earth"}
            ]
            if dynamic:
                require(bool(exports), "Missing evaluated source epoch")
                last = exports[-1]
                if temporal["kind"] == "utc":
                    require(
                        temporal["epoch"] is None
                        and temporal["at_utc"] is not None
                        and temporal["at_utc"] == last["at_utc"],
                        "UTC binding differs from source snapshot",
                    )
                elif temporal["kind"] == "native-year":
                    value = temporal["epoch"]
                    require(
                        type(value) in {int, float}
                        and math.isfinite(value)
                        and temporal["at_utc"] is None,
                        "Invalid native epoch",
                    )
                    epoch = (
                        last["at_decimal_year"]
                        if last["operation"] == "export_igrf"
                        else (
                            last["at_source_year"]
                            if last["operation"] == "export_earth"
                            else 2000 + last["at_mjd"] / 365.25
                        )
                    )
                    require(abs(value - epoch) <= 1e-10, "Native epoch differs from source")
                else:
                    raise ExternalInputError("A changing field cannot be declared static")
            else:
                require(
                    temporal == dict(kind="static", at_utc=None, epoch=None),
                    "A static field has no epoch",
                )
        else:
            raise ExternalInputError("Unsupported GT input family")
        require(identity == package.manifest["identity"], "GT identity differs from source model")
        return dict(
            passed=True,
            schema=package.manifest["schema"],
            bundle=str(package.path.parent),
            manifest=str(package.path),
            identity=identity,
            time=package.manifest["time"],
            files=len(package.manifest["files"]),
            scope="integrity, complete original bundle validation, numeric GT/source correspondence",
            gt_compatible=True,
            requires_gt_external_input_protocol=1,
        )
    except ExternalInputError as exc:
        raise DriverDataError("Invalid explicit GT input: " + str(exc)) from exc
