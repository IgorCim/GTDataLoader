"""Extend public operations without changing the driver request or implementation."""

from dataclasses import replace
from gtdataloader.jf12_requests import JF12Request
from gtdataloader.services.jf12_results import jf12_content, export_jf12, inspect_jf12
from gtdataloader.mio_requests import MIORequest
from gtdataloader.services.mio_fetch import fetch_mio
from gtdataloader.services.mio_results import mio_content, export_mio, inspect_mio
from gtdataloader.errors import RequestError
from gtdataloader.t96_requests import T96HRORequest
from gtdataloader.gauss_requests import IGRFRequest
from gtdataloader.chaos_requests import CHAOSRequest
from gtdataloader.planetary_requests import PlanetaryRequest
from gtdataloader.services.planetary_fetch import fetch_planetary
from gtdataloader.services.planetary_results import (
    planetary_content,
    export_planetary,
    inspect_planetary,
    select_planetary_coefficients,
)
from gtdataloader.earth_requests import EarthModelRequest
from gtdataloader.services.earth_fetch import fetch_earth
from gtdataloader.services.earth_results import (
    earth_content,
    export_earth,
    inspect_earth,
    select_earth_coefficients,
)
from gtdataloader.services.chaos_fetch import fetch_chaos
from gtdataloader.services.chaos_results import (
    chaos_content,
    export_chaos,
    inspect_chaos,
    select_chaos_coefficients,
)
from gtdataloader.services.driver_fetch import fetch as fetch_drivers
from gtdataloader.services.driver_results import (
    convert as convert_drivers,
    export as export_drivers,
    inspect as inspect_drivers,
)
from gtdataloader.services.igrf_fetch import fetch_igrf
from gtdataloader.services.igrf_results import (
    export_igrf,
    igrf_content,
    inspect_igrf,
    select_coefficients as select_igrf_coefficients,
)
from gtdataloader.validation.bundle import inspect as inspect_metadata


def fetch(request, *, cache=None):
    if isinstance(request, T96HRORequest):
        from gtdataloader.services.t96_hro import fetch_t96_hro
        return fetch_t96_hro(request, cache=cache)
    if isinstance(request, JF12Request):
        raise RequestError("JF12 requires explicit generate; fetch never launches a random grid")
    if isinstance(request, MIORequest):
        return fetch_mio(request, cache=cache)
    if isinstance(request, PlanetaryRequest):
        return fetch_planetary(request, cache=cache)
    if isinstance(request, EarthModelRequest):
        return fetch_earth(request, cache=cache)
    if isinstance(request, CHAOSRequest):
        return fetch_chaos(request, cache=cache)
    return (
        fetch_igrf(request, cache=cache)
        if isinstance(request, IGRFRequest)
        else fetch_drivers(request, cache=cache)
    )


def convert(request, input_path):
    if isinstance(request, T96HRORequest):
        if request.input_dir is not None or request.offline:
            raise RequestError("convert receives its explicit input directory separately")
        from gtdataloader.services.t96_hro import fetch_t96_hro
        return fetch_t96_hro(replace(request, input_dir=input_path))
    if isinstance(request, JF12Request):
        raise RequestError(
            "Arbitrary incoming JF12 files are not a declared profile; use generate or verified bundle replay"
        )
    if isinstance(request, MIORequest):
        if request.input_file is not None or request.offline:
            raise RequestError("convert receives its explicit input separately")
        return fetch_mio(replace(request, input_file=input_path))
    if isinstance(request, PlanetaryRequest):
        if request.input_file is not None or request.offline:
            raise RequestError("convert receives its explicit input separately")
        return fetch_planetary(replace(request, input_file=input_path))
    if isinstance(request, EarthModelRequest):
        if request.input_file is not None or request.offline:
            raise RequestError("convert receives its explicit input separately")
        return fetch_earth(replace(request, input_file=input_path))
    if isinstance(request, CHAOSRequest):
        if request.input_file is not None or request.offline:
            raise RequestError("convert receives its explicit input separately")
        return fetch_chaos(replace(request, input_file=input_path))
    if isinstance(request, IGRFRequest):
        if request.input_file is not None or request.offline:
            raise RequestError("convert receives its explicit input separately")
        return fetch_igrf(replace(request, input_file=input_path))
    return convert_drivers(request, input_path)


def export(bundle, output_dir, *, target=None, at=None):
    if target not in {None, "gt", "canonical", "gt-legacy", "gt-mat"}:
        raise RequestError("Unknown export target")
    checked = inspect_metadata(bundle)
    if jf12_content(checked) is not None:
        return export_jf12(
            bundle, output_dir, target="canonical" if target is None else target, at=at
        )
    if mio_content(checked) is not None:
        return export_mio(
            bundle, output_dir, target="canonical" if target is None else target, at=at
        )
    if planetary_content(checked) is not None:
        return export_planetary(
            bundle, output_dir, target="canonical" if target is None else target, at=at
        )
    if earth_content(checked) is not None:
        return export_earth(
            bundle, output_dir, target="canonical" if target is None else target, at=at
        )
    if chaos_content(checked) is not None:
        return export_chaos(
            bundle, output_dir, target="canonical" if target is None else target, at=at
        )
    if igrf_content(checked) is not None:
        return export_igrf(
            bundle, output_dir, target="canonical" if target is None else target, at=at
        )
    if at is not None:
        raise RequestError("at is supported for Gauss snapshots only")
    return export_drivers(bundle, output_dir, target="gt" if target is None else target)


def inspect(bundle, *, rows=0):
    if type(rows) is not int or not 0 <= rows <= 1000:
        raise RequestError("rows must be 0..1000")
    checked = inspect_metadata(bundle)
    if jf12_content(checked) is not None:
        return inspect_jf12(checked, rows)
    if mio_content(checked) is not None:
        return inspect_mio(checked, rows)
    if planetary_content(checked) is not None:
        return inspect_planetary(checked, rows)
    if earth_content(checked) is not None:
        return inspect_earth(checked, rows)
    if chaos_content(checked) is not None:
        return inspect_chaos(checked, rows)
    if igrf_content(checked) is not None:
        return inspect_igrf(checked, rows)
    return inspect_drivers(bundle, rows=rows)


def select_coefficients(bundle, at=None):
    checked = inspect_metadata(bundle)
    if jf12_content(checked) is not None:
        raise RequestError(
            "JF12 is a spatial random grid, not Gauss coefficients or a date snapshot"
        )
    if mio_content(checked) is not None:
        raise RequestError(
            "MIO requires explicit season/MUT/F10.7/component/region: use select_mio_coefficients; no ordinary Gauss snapshot"
        )
    if planetary_content(checked) is not None:
        return select_planetary_coefficients(bundle, at)
    if earth_content(checked) is not None:
        return select_earth_coefficients(bundle, at)
    if chaos_content(checked) is not None:
        return select_chaos_coefficients(bundle, at)
    return select_igrf_coefficients(bundle, at)
