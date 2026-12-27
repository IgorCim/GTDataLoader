"""The preserved input-preparation API; no GT installation is required."""

from gtdataloader.compat.fetcher import (
    download_tsyganenko_inputs,
    download_ta15_inputs,
    download_atmosphere_inputs,
    load_inputs,
    load_ta15_inputs,
    load_atmosphere_inputs,
)

__all__ = [
    "download_tsyganenko_inputs",
    "download_ta15_inputs",
    "download_atmosphere_inputs",
    "load_inputs",
    "load_ta15_inputs",
    "load_atmosphere_inputs",
]

from gtdataloader.bundle_types import BundleFile
from gtdataloader.services.bundles import bundle_metadata, create_bundle, replay_bundle
from gtdataloader.validation.bundle import validate, inspect

__all__ += [
    "BundleFile",
    "bundle_metadata",
    "create_bundle",
    "replay_bundle",
    "validate",
    "inspect",
]

from gtdataloader.storage.source_cache import SourceCache
from gtdataloader.storage.http import HTTPClient

__all__ += ["SourceCache", "HTTPClient"]

from gtdataloader.services.source_requests import acquire_weather_source

__all__ += ["acquire_weather_source"]

from gtdataloader.requests import FetchRequest
from gtdataloader.services.driver_results import select_inputs
from gtdataloader.services.model_dispatch import fetch, convert, export, inspect
from gtdataloader.gauss_requests import IGRFRequest
from gtdataloader.services.model_dispatch import select_coefficients
from gtdataloader.chaos_requests import CHAOSRequest

__all__ += ["CHAOSRequest"]

__all__ += ["IGRFRequest", "select_coefficients"]

__all__ += ["FetchRequest", "fetch", "convert", "export", "select_inputs"]

from gtdataloader.t96_requests import T96HRORequest

__all__ += ["T96HRORequest"]

from gtdataloader.earth_requests import EarthModelRequest

__all__ += ["EarthModelRequest"]

from gtdataloader.planetary_requests import PlanetaryRequest

__all__ += ["PlanetaryRequest"]

from gtdataloader.mio_requests import MIORequest
from gtdataloader.services.mio_results import select_mio_coefficients

__all__ += ["MIORequest", "select_mio_coefficients"]

from gtdataloader.jf12_requests import JF12Request, estimate_jf12
from gtdataloader.services.jf12_generate import generate_jf12 as generate

__all__ += ["JF12Request", "generate", "estimate_jf12"]

from gtdataloader.catalog import catalog

__all__ += ["catalog"]

from gtdataloader.integrations.gt_prepare import prepare_gt
from gtdataloader.integrations.gt_validate import validate_gt_input

__all__ += ["prepare_gt", "validate_gt_input"]
