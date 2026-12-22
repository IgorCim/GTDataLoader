"""Write OMNI-derived inputs through the existing T15B bundle protocol."""

from datetime import datetime
from pathlib import Path

import numpy as np

from gtdataloader.bundle_types import BundleFile
from gtdataloader.converters.driver_arrays import npz_bytes
from gtdataloader.errors import DriverDataError
from gtdataloader.services.bundles import bundle_metadata, create_bundle
from gtdataloader.validation.drivers import COORDINATES, DRIVER_UNITS


def simulation_arrays(count):
    return {
        "date": np.empty(count, dtype="datetime64[s]"),
        "t15b": np.empty((count, 4), dtype="<f8"),
        "imf_flag": np.ones(count, dtype="i1"),
        "sw_flag": np.ones(count, dtype="i1"),
        "tilt_gsw_rad": np.empty(count, dtype="<f8"),
        "velocity_gse_km_s": np.empty((count, 3), dtype="<f8"),
        "ancillary_finite": np.ones((count, 4), dtype=bool),
    }


def add_simulation_row(arrays, index, row):
    if row["status"] != "complete":
        raise DriverDataError(f"T15B simulation export refused at {row['utc']}: {row['status']}")
    arrays["date"][index] = np.datetime64(row["utc"][:-1], "s")
    arrays["t15b"][index] = [row[key] for key in ("pdyn_npa", "by_gsw_nt", "bz_gsw_nt", "b_index")]
    arrays["tilt_gsw_rad"][index] = row["tilt_gsw_rad"]
    arrays["velocity_gse_km_s"][index] = [row[f"v{axis}_used_gse_km_s"] for axis in "xyz"]


def create_simulation_bundle(output_dir, arrays, omni_files, igrf_file, processing):
    input_files = [
        (f"raw/omni-{index:02d}/{filename}", record)
        for index, (filename, record) in enumerate(omni_files, 1)
    ]
    input_files.append(("raw/igrf14coeffs.txt", igrf_file[1]))
    declarations = []
    provenance = []
    for location, record in input_files:
        declarations.append(BundleFile(location, record.body, "raw", "raw-bytes-v1"))
        provenance.append(dict(
            path=location,
            request_url=record.url,
            final_url=record.final_url,
            retrieved_at=record.retrieved_at,
            mode=record.mode,
            version=record.version,
            sha256=record.sha256,
            size=record.size,
        ))
        if record.coverage:
            provenance[-1]["coverage"] = record.coverage
    modes = {entry["mode"] for entry in provenance}
    mode = next(mode for mode in ("network", "validated_cache", "offline_replay", "local_import") if mode in modes)
    retrieved_at = min(
        (entry["retrieved_at"] for entry in provenance), key=datetime.fromisoformat
    )
    declarations.append(
        BundleFile("canonical/drivers.npz", npz_bytes(arrays), "canonical", "drivers-ta15-v1")
    )
    span = {key: processing[key] for key in ("start", "end_exclusive")}
    metadata = bundle_metadata(
        mode=mode,
        retrieved_at=retrieved_at,
        request_url=provenance[0]["request_url"],
        final_url=provenance[0]["final_url"],
        release="ta15-from-omni-v1",
        model="t15b",
    )
    metadata["model"].update(body="Earth", component="external_drivers", generation="ta15-from-omni-v1")
    metadata["coverage"] = {"requested": span, "actual": span.copy()}
    metadata["science"].update(
        units=DRIVER_UNITS["ta15"],
        coordinates=COORDINATES["ta15"],
        time_law="piecewise_constant_containing_interval",
    )
    metadata["versions"].update(parser="omni-hro-5min-ascii-v1", converter="ta15-from-omni-v1")
    metadata["processing"] = [{
        "operation": "prepare_drivers",
        "request": dict(
            **span,
            source="ta15",  # The GT v1 driver family, independent of the upstream file format.
            models=["t15b"],
            allow_provider_interpolation=False,
            include_gt=False,
            upstream="NASA OMNI HRO 5-min ASCII",
            **{key: processing[key] for key in (
                "gsw_velocity", "gsw_vy_added_km_s", "b_index_frame", "history_start", "gap_policy",
                "pdyn_npa_coefficient", "pdyn_speed", "field_order", "b_index_order",
            )},
        ),
    }]
    if "omni_dataset" in processing:
        metadata["processing"][0]["request"]["omni_dataset"] = processing["omni_dataset"]
    metadata["quality"] = [{
        "source_records": provenance,
        "conversion_quality": {
            "complete_rows": len(arrays["date"]),
            "flags": "Both flags equal 1 for complete OMNI observations without local interpolation.",
        },
    }]
    metadata["references"]["publication"] = "https://geo.phys.spbu.ru/~tsyganenko/TA15_Model_description.pdf"
    metadata["gt_profile"]["profile"] = "gtsimulation-0.4.1-driver-file-shapes"
    metadata["gt_profile"]["limitations"].append("T15B drivers derived from OMNI input with explicit velocity convention")
    return Path(create_bundle(output_dir, declarations, metadata)["bundle"])
