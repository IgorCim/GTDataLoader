"""Capabilities of this release, independent of GT and live provider requests."""

import importlib.util
from copy import deepcopy
from gtdataloader import __version__


def catalog():
    entries = []
    for source, model, extra in [
        ("omni", "t89", None),
        ("omni", "t96", None),
        ("ta15", "t15b", None),
        ("celestrak", "nrlmsis", "atmosphere"),
    ]:
        entries.append(
            {
                "source": source,
                "model": model,
                "status": "ready",
                "capability": "raw/canonical/legacy_numeric_driver_export",
                "extra": extra,
                "dependency_present": extra is None
                or importlib.util.find_spec("pymsis") is not None,
                "gt_integration": "explicit_companion_protocol_v1_verified",
            }
        )
        if model == "t96":
            entries[-1].update(
                omni_datasets=["omni2", "hro", "hro2"],
                hro_dst_source="omni2",
                hro_dst_policy="nearest-hour-tie-earlier-v1",
                hro_requires_gt_companion="0.4.1+gtdl.2",
            )
    entries.append(
        {
            "source": "igrf",
            "model": "igrf",
            "versions": ["13", "14"],
            "status": "ready",
            "capability": "raw/numeric_gauss/exact_date_snapshot/explicit_gt_legacy_export",
            "extra": None,
            "dependency_present": True,
            "gt_integration": "explicit_companion_protocol_v1_verified",
        }
    )
    from gtdataloader.chaos_profiles import PROFILES

    entries.append(
        {
            "source": "chaos",
            "model": "chaos",
            "extra": None,
            "dependency_present": True,
            "versions": ["7.18", "8.5"],
            "components": ["core", "static"],
            "status": "ready",
            "capability": "numeric_SHC_Bsplines/exact_date_snapshot/explicit_gt_legacy",
            "gt_integration": "explicit_companion_protocol_v1_verified",
            "releases": [{"version": v, "component": c, **p} for (v, c), p in PROFILES.items()],
        }
    )
    from gtdataloader.earth_profiles import PROFILES as EARTH_PROFILES

    for source, model in [("cm6", "cm"), ("cov-obs", "cov_obs"), ("lcs", "lcs"), ("sifm", "sifm")]:
        profiles = [p for p in EARTH_PROFILES.values() if p["source"] == source]
        entries.append(
            dict(
                source=source,
                model=model,
                versions=list(dict.fromkeys(p["version"] for p in profiles)),
                components=[p["component"] for p in profiles],
                status="ready",
                capability="numeric_author_coefficients/exact_source_year_snapshot/explicit_gt_legacy",
                extra=None,
                dependency_present=True,
                gt_integration="explicit_companion_protocol_v1_verified",
                releases=deepcopy(profiles),
            )
        )
    from gtdataloader.planetary_profiles import PROFILES as PLANETARY_PROFILES

    for p in PLANETARY_PROFILES.values():
        entries.append(
            dict(
                source="planetary",
                model=p["model"],
                body=p["body"],
                status="ready",
                capability="pinned_static_internal/full_source_numeric/resolved_gt_legacy",
                extra=None,
                dependency_present=True,
                source_origin=p["origin"],
                source_degree=p["source_degree"],
                gt_degree=p["gt_degree"],
                gt_integration="explicit_companion_protocol_v1_verified",
                release=deepcopy(p),
            )
        )
    from gtdataloader.mio_profiles import PROFILES as MIO_PROFILES

    for p in MIO_PROFILES.values():
        entry = dict(
            source=p["source"],
            model="difi" if p["source"] == "difi" else p["model"],
            versions=["6"],
            components=["primary", "induced"],
            status="raw_canonical_only",
            capability="full_MIO_Fourier_tensors/phase_coefficient_diagnostic; no_GT_export",
            extra=None,
            dependency_present=True,
            gt_integration="explicit_companion_protocol_v1_verified",
            release=deepcopy(p),
        )
        if p["source"] == "cm6":
            next(x for x in entries if x.get("source") == "cm6")["ionosphere"] = entry
        else:
            entries.append(entry)
    entries.append(
        dict(
            source="generated",
            model="jf12",
            status="ready",
            capability="explicit_versioned_generation/numeric_unit_grid/canonical_replay/optional_numeric_MAT",
            algorithms=["gt-randomstate-v1"],
            grid_min=4,
            grid_max=128,
            grid_requires_power_of_two=True,
            large_grid_512_verified=False,
            extra=None,
            dependency_present=True,
            mat=dict(extra="mat", dependency_present=importlib.util.find_spec("scipy") is not None),
            gt_integration="explicit_companion_protocol_v1_verified",
        )
    )
    for model in ["uf23", "parker", "parker_uniform", "uniform_helio"]:
        entries.append(
            {
                "model": model,
                "status": "not_required",
                "capability": "no_external_file_in_pinned_GT_0.4.1",
            }
        )
    for entry in entries:
        if entry["status"] == "not_required":
            continue
        entry["gt_consumer"] = dict(
            protocol="gt-external-input-v1",
            distribution="0.4.1+gtdl.1",
            command="prepare-gt",
            automatic_builtin_replacement=False,
            applicability="Explicit input only; model-specific limitations apply",
        )
        if "ionosphere" in entry:
            entry["ionosphere"]["gt_consumer"] = dict(entry["gt_consumer"])
    return {
        "version": __version__,
        "entries": entries,
        "limitations": [
            "ready describes Loader conversion; gt_consumer requires the separate companion distribution",
            "Dependency presence does not prove a native binary can load",
        ],
    }
