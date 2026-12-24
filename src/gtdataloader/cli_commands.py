"""New CLI: stable machine output and explicit request/source/data/environment exits."""

import argparse
import errno
import json
from pathlib import Path
import sys

from gtdataloader import __version__
from gtdataloader.errors import (
    RequestError,
    EnvironmentFailure,
    DriverDataError,
    BundleError,
    CacheError,
    CacheMiss,
    TransportError,
    LockTimeout,
)
from gtdataloader.requests import FetchRequest

COMMANDS = {
    "fetch",
    "convert",
    "export",
    "validate",
    "inspect",
    "catalog",
    "generate",
    "prepare-gt",
    "validate-gt",
    "derive-ta15",
}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise RequestError(message)


def parser():
    root = Parser(
        description="GTDataLoader: prepare and verify external driver bundles. Legacy --start/--end flags remain supported separately."
    )
    root.add_argument(
        "--json", action="store_true", help="Stable JSON on stdout; diagnostics on stderr"
    )
    root.add_argument("--version", action="version", version="gtdataloader " + __version__)
    commands = root.add_subparsers(dest="command", required=True, parser_class=Parser)
    sub = commands.add_parser(
        "prepare-gt", help="Prepare a manifest-bound input for the public GT companion API"
    )
    sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    sub.add_argument("--bundle", required=True)
    sub.add_argument("--model")
    sub.add_argument("--at", help="Exact UTC/native epoch for a changing Gauss snapshot only")
    sub.add_argument("--purpose", choices=["model", "earth-reference"], default="model")
    sub.add_argument("--output-dir", default="gtdataloader-data")
    sub = commands.add_parser(
        "validate-gt", help="Fully validate a manifest-bound GT input without GT installed"
    )
    sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    sub.add_argument("--input", required=True)
    sub = commands.add_parser(
        "derive-ta15", help="Compute TA15-B drivers from NASA's five-minute OMNI"
    )
    sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    omni = sub.add_mutually_exclusive_group(required=True)
    omni.add_argument("--omni", action="append", help="Local OMNIWeb 5-min ASCII; repeat for more files")
    omni.add_argument("--omni-dataset", choices=["hro", "hro2"], help="Download a NASA product; hro2 uses modified/")
    sub.add_argument("--igrf14", help="Local NOAA IGRF14 text; downloaded if omitted in dataset mode")
    sub.add_argument("--cache-dir", help="Verified source cache for dataset mode")
    sub.add_argument("--offline", action="store_true", help="Use only verified downloads from the cache")
    sub.add_argument("--timeout", type=float, help="Download timeout per source in seconds (default: 120)")
    sub.add_argument("--start", required=True, help="UTC inclusive five-minute timestamp")
    sub.add_argument("--end", required=True, help="UTC exclusive five-minute timestamp")
    sub.add_argument("--gsw-velocity", required=True, choices=["as-provided", "restore-aberration"])
    sub.add_argument("--b-index-frame", required=True, choices=["gsm", "gsw"])
    sub.add_argument("--for-gt", action="store_true", help="Also write a complete T15B bundle for prepare-gt; requires GSW B-index")
    sub.add_argument("--output-dir", default="gtdataloader-data")
    sub = commands.add_parser("generate")
    sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    sub.add_argument("--model", choices=["jf12"], required=True)
    sub.add_argument("--algorithm", choices=["gt-randomstate-v1"], required=True)
    sub.add_argument("--seed", type=int, required=True)
    sub.add_argument("--grid", type=int, required=True)
    sub.add_argument("--box-size", type=float, required=True, help="Periodic box length in kpc")
    sub.add_argument("--l-min", type=float, required=True, help="Minimum wavelength in kpc")
    sub.add_argument("--l-max", type=float, required=True, help="Maximum wavelength in kpc")
    sub.add_argument(
        "--spectral-index",
        type=float,
        required=True,
        help="1D shell energy exponent s; Fourier variance exponent is -(s+2)",
    )
    sub.add_argument("--max-memory-mib", type=int, default=512)
    sub.add_argument("--max-disk-mib", type=int, default=256)
    sub.add_argument("--output-dir", default="gtdataloader-data")
    sub.add_argument(
        "--dry-run",
        action="store_true",
        help="Plan resources without RNG, grid allocation or file creation",
    )
    for name in ["fetch", "convert"]:
        sub = commands.add_parser(name)
        sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
        sub.add_argument(
            "--source",
            choices=[
                "omni",
                "ta15",
                "celestrak",
                "igrf",
                "chaos",
                "cm6",
                "cov-obs",
                "lcs",
                "sifm",
                "planetary",
                "difi",
            ],
            required=True,
        )
        sub.add_argument(
            "--model", action="append", help="Repeat to select models; hourly OMNI2 defaults to T89 and T96; HRO/HRO2 supports T96 only"
        )
        sub.add_argument(
            "--generation", choices=["13", "14"], help="Required exact IGRF generation"
        )
        sub.add_argument(
            "--model-version", choices=["7.18", "8.5", "6"], help="Exact CHAOS release"
        )
        sub.add_argument(
            "--component",
            choices=["core", "static", "internal", "ionosphere"],
            help="Required exact model component",
        )
        time = sub.add_mutually_exclusive_group()
        time.add_argument("--date", help="UTC date YYYY-MM-DD")
        time.add_argument("--start", help="UTC inclusive timestamp")
        sub.add_argument("--end", help="UTC exclusive timestamp (required with --start)")
        sub.add_argument("--output-dir", default="gtdataloader-data")
        sub.add_argument("--allow-provider-interpolation", action="store_true")
        sub.add_argument("--strict-observed-window", action="store_true")
        sub.add_argument("--dataset", choices=["auto", "all", "recent"], default="auto")
        sub.add_argument("--omni-dataset", choices=["omni2", "hro", "hro2"],
                         help="OMNI inputs: hourly omni2 (default), or five-minute hro/hro2 for T96 only; Dst comes from OMNI2")
        sub.add_argument("--timeout", type=float, default=30)
        if name == "fetch":
            sub.add_argument("--cache-dir")
            sub.add_argument("--input-dir", help="Explicit local source import (no network)")
            sub.add_argument(
                "--offline", action="store_true", help="Explicit verified-cache replay only"
            )
            sub.add_argument("--canonical-only", action="store_true")
        else:
            sub.add_argument("--input", required=True, help="Explicit source file or directory")
            sub.add_argument("--format", choices=["canonical", "gt-npy"], default=None)
    for name in ["export", "validate", "inspect"]:
        sub = commands.add_parser(name)
        sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
        sub.add_argument("--bundle", required=True)
        if name == "export":
            sub.add_argument(
                "--target", choices=["gt", "canonical", "gt-legacy", "gt-mat"], default=None
            )
            sub.add_argument("--at", help="Exact Gauss snapshot ISO UTC date or decimal year")
            sub.add_argument("--output-dir", default="gtdataloader-data")
        if name == "inspect":
            sub.add_argument("--rows", type=int, default=5)
    sub = commands.add_parser("catalog")
    sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    return root


def _request(args):
    if args.omni_dataset is not None and args.source != "omni":
        raise RequestError("--omni-dataset applies to --source omni only")
    if args.omni_dataset in {"hro", "hro2"}:
        from gtdataloader.t96_requests import T96HRORequest
        if (args.model is not None and [m.lower() for m in args.model] not in [["t96"], ["96"]]) or (
            args.generation is not None or args.model_version is not None or args.component is not None
            or args.allow_provider_interpolation or args.strict_observed_window or args.dataset != "auto"
        ):
            raise RequestError("HRO/HRO2 preparation supports T96 only; no other model/driver options")
        if args.command == "convert" and args.format == "gt-npy":
            raise RequestError("Five-minute T96 uses prepare-gt; the old hourly gt-npy format is not supported")
        return T96HRORequest(
            dataset=args.omni_dataset, start=args.start, end=args.end, date=args.date,
            output_dir=args.output_dir, cache_dir=getattr(args, "cache_dir", None),
            input_dir=getattr(args, "input_dir", None), offline=getattr(args, "offline", False),
            timeout=args.timeout,
        )
    if args.source == "difi" or (args.source == "cm6" and args.component == "ionosphere"):
        from gtdataloader.mio_requests import MIORequest, normalize_mio
        from gtdataloader.mio_profiles import profile_for

        if (
            (
                args.model_version != "6"
                if args.source == "difi"
                else args.model_version not in {None, "6"}
            )
            or args.component not in {None, "ionosphere"}
            or any(
                x is not None
                for x in [args.model, args.generation, args.date, args.start, args.end]
            )
            or args.allow_provider_interpolation
            or args.strict_observed_window
            or args.dataset != "auto"
        ):
            raise RequestError(
                "MIO requires exact DIFI --model-version 6 or CM6 --component ionosphere; full source only, no dates or driver options"
            )
        if args.command == "convert" and args.format not in {None, "canonical"}:
            raise RequestError("MIO is raw/canonical only; no validated GT MIO consumer")
        model = "difi6" if args.source == "difi" else "cm6-mio"
        local = getattr(args, "input_dir", None)
        return normalize_mio(
            MIORequest(
                model,
                output_dir=args.output_dir,
                cache_dir=getattr(args, "cache_dir", None),
                input_file=(
                    Path(local) / profile_for(model)["filename"] if local is not None else None
                ),
                offline=getattr(args, "offline", False),
                timeout=args.timeout,
            )
        )
    if args.source == "planetary":
        from gtdataloader.planetary_requests import PlanetaryRequest, normalize_planetary
        from gtdataloader.planetary_profiles import profile_for

        if (
            args.model is None
            or len(args.model) != 1
            or any(
                x is not None
                for x in [
                    args.component,
                    args.model_version,
                    args.generation,
                    args.date,
                    args.start,
                    args.end,
                ]
            )
            or args.allow_provider_interpolation
            or args.strict_observed_window
            or args.dataset != "auto"
        ):
            raise RequestError(
                "Planetary fetch/convert requires one exact --model; static full source, no dates or driver options"
            )
        if args.command == "convert" and args.format not in {None, "canonical"}:
            raise RequestError(
                "Planetary conversion is numeric canonical; export gt-legacy explicitly"
            )
        p = profile_for(args.model[0])
        if p is None:
            raise RequestError("Unknown planetary model; use catalog")
        local = getattr(args, "input_dir", None)
        return normalize_planetary(
            PlanetaryRequest(
                args.model[0],
                output_dir=args.output_dir,
                cache_dir=getattr(args, "cache_dir", None),
                input_file=Path(local) / p["filename"] if local is not None else None,
                offline=getattr(args, "offline", False),
                timeout=args.timeout,
            )
        )
    if args.source in {"cm6", "cov-obs", "lcs", "sifm"}:
        from gtdataloader.earth_requests import EarthModelRequest, normalize_earth
        from gtdataloader.earth_profiles import profile_for

        if (
            args.component is None
            or any(
                x is not None
                for x in [
                    args.model_version,
                    args.generation,
                    args.model,
                    args.date,
                    args.start,
                    args.end,
                ]
            )
            or args.allow_provider_interpolation
            or args.strict_observed_window
            or args.dataset != "auto"
        ):
            raise RequestError(
                "Earth fetch/convert requires exact --component; fixed release, no driver window; use export --at"
            )
        if args.command == "convert" and args.format not in {None, "canonical"}:
            raise RequestError("Earth conversion is numeric canonical; export gt-legacy explicitly")
        p = profile_for(args.source, args.component)
        if p is None:
            raise RequestError("Unknown Earth component")
        local = getattr(args, "input_dir", None)
        return normalize_earth(
            EarthModelRequest(
                args.source,
                args.component,
                output_dir=args.output_dir,
                cache_dir=getattr(args, "cache_dir", None),
                input_file=Path(local) / p["filename"] if local is not None else None,
                offline=getattr(args, "offline", False),
                timeout=args.timeout,
            )
        )
    if args.source == "chaos":
        from gtdataloader.chaos_requests import CHAOSRequest

        if args.model_version is None or args.component is None:
            raise RequestError("CHAOS requires --model-version and --component; no implicit latest")
        if (
            any(
                x is not None
                for x in [args.date, args.start, args.end, args.model, args.generation]
            )
            or args.allow_provider_interpolation
            or args.strict_observed_window
            or args.dataset != "auto"
        ):
            raise RequestError(
                "CHAOS fetch/convert prepares the full component; use export --at for a snapshot"
            )
        if args.command == "convert" and args.format not in {None, "canonical"}:
            raise RequestError(
                "CHAOS conversion is canonical; use explicit export --target gt-legacy separately"
            )
        local = getattr(args, "input_dir", None)
        return CHAOSRequest(
            args.model_version,
            args.component,
            output_dir=args.output_dir,
            cache_dir=getattr(args, "cache_dir", None),
            input_file=(
                Path(local) / f"CHAOS-{args.model_version}_{args.component}.shc"
                if local is not None
                else None
            ),
            offline=getattr(args, "offline", False),
            timeout=args.timeout,
        )
    if args.model_version is not None or args.component is not None:
        raise RequestError("model-version/component are CHAOS options")
    if args.source == "igrf":
        from gtdataloader.gauss_requests import IGRFRequest

        if args.generation is None:
            raise RequestError("IGRF requires --generation 13 or 14; no implicit latest")
        if (
            any(x is not None for x in [args.date, args.start, args.end, args.model])
            or args.allow_provider_interpolation
            or args.strict_observed_window
            or args.dataset != "auto"
        ):
            raise RequestError(
                "IGRF fetch/convert prepares the whole model; use export --at for a snapshot; driver-only options are invalid"
            )
        if args.command == "convert" and args.format not in {None, "canonical"}:
            raise RequestError(
                "IGRF conversion is numeric canonical; use explicit export --target gt-legacy separately"
            )
        local = getattr(args, "input_dir", None)
        return IGRFRequest(
            generation=args.generation,
            output_dir=args.output_dir,
            cache_dir=getattr(args, "cache_dir", None),
            input_file=(
                Path(local) / f"igrf{args.generation}coeffs.txt" if local is not None else None
            ),
            offline=getattr(args, "offline", False),
            timeout=args.timeout,
        )
    if args.generation is not None:
        raise RequestError("generation is supported for IGRF only")
    return FetchRequest(
        source=args.source,
        start=args.start,
        end=args.end,
        date=args.date,
        models=tuple(args.model) if args.model is not None else None,
        output_dir=args.output_dir,
        cache_dir=getattr(args, "cache_dir", None),
        input_dir=getattr(args, "input_dir", None),
        offline=getattr(args, "offline", False),
        allow_provider_interpolation=args.allow_provider_interpolation,
        strict_observed_window=args.strict_observed_window,
        include_gt=(
            not args.canonical_only if args.command == "fetch" else args.format in {None, "gt-npy"}
        ),
        dataset=args.dataset,
        timeout=args.timeout,
    )


def error_code(exc):
    if isinstance(exc, RequestError):
        return 2
    if isinstance(exc, (EnvironmentFailure, LockTimeout, OSError)):
        return 5
    if isinstance(exc, (TransportError, CacheMiss)):
        return 3
    if isinstance(exc, (DriverDataError, BundleError, CacheError)):
        cause = exc
        while cause is not None:
            if isinstance(cause, OSError) and cause.errno in {
                errno.EACCES,
                errno.EPERM,
                errno.ENOSPC,
                errno.EROFS,
            }:
                return 5
            cause = cause.__cause__
        return 4
    return 5


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    machine = "--json" in argv
    operation = next((x for x in argv if x in COMMANDS), None)
    try:
        args = parser().parse_args(argv)
        operation = args.command
        machine = args.json
        from gtdataloader import api

        if operation in {"fetch", "convert"}:
            print("Preparing source: " + args.source, file=sys.stderr)
            request = _request(args)
            result = (
                api.fetch(request) if operation == "fetch" else api.convert(request, args.input)
            )
        elif operation == "derive-ta15":
            from gtdataloader.services.ta15_omni import derive_ta15

            if args.omni is not None:
                if args.igrf14 is None:
                    raise RequestError("Local OMNI input requires --igrf14")
                if args.cache_dir is not None or args.offline or args.timeout is not None:
                    raise RequestError("Cache and download options require --omni-dataset")
            else:
                action = "Replaying" if args.offline else "Acquiring"
                print(f"{action} NASA OMNI {args.omni_dataset.upper()} 5-min inputs", file=sys.stderr)
            result = derive_ta15(
                args.omni,
                args.igrf14,
                args.start,
                args.end,
                args.gsw_velocity,
                args.b_index_frame,
                args.output_dir,
                for_gt=args.for_gt,
                omni_dataset=args.omni_dataset,
                cache_dir=args.cache_dir,
                offline=args.offline,
                timeout=120 if args.timeout is None else args.timeout,
            )
        elif operation == "generate":
            request = api.JF12Request(
                seed=args.seed,
                grid=args.grid,
                box_size=args.box_size,
                l_min=args.l_min,
                l_max=args.l_max,
                spectral_index=args.spectral_index,
                algorithm=args.algorithm,
                output_dir=args.output_dir,
                max_memory_mib=args.max_memory_mib,
                max_disk_mib=args.max_disk_mib,
            )
            result = api.estimate_jf12(request) if args.dry_run else api.generate(request)
        elif operation == "prepare-gt":
            result = api.prepare_gt(
                args.bundle, args.output_dir, model=args.model, at=args.at, purpose=args.purpose
            )
        elif operation == "validate-gt":
            result = api.validate_gt_input(args.input)
        elif operation == "export":
            result = api.export(args.bundle, args.output_dir, target=args.target, at=args.at)
        elif operation == "validate":
            result = api.validate(args.bundle)
        elif operation == "inspect":
            result = api.inspect(args.bundle, rows=args.rows)
        else:
            result = api.catalog()
        if machine:
            print(
                json.dumps(
                    {
                        "schema": "gtdataloader-cli-v1",
                        "operation": operation,
                        "ok": True,
                        "result": result,
                    },
                    allow_nan=False,
                )
            )
        elif operation in {"fetch", "convert", "export"} or (
            operation == "generate" and not args.dry_run
        ):
            print("Bundle: " + result["bundle"])
            print("Manifest: " + result["manifest"])
            for product in result["products"]:
                count = f"{product['rows']} rows; " if "rows" in product else ""
                print(
                    f"{product['model']}: "
                    + count
                    + (product["gt_input_file"] or product["canonical_file"])
                )
            for limitation in result["limitations"]:
                print("Limitation: " + limitation)
        else:
            print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except KeyboardInterrupt:
        exc = EnvironmentFailure("Operation cancelled; no unfinished bundle is published")
    except Exception as error:
        exc = error
    code = error_code(exc)
    error = {"kind": type(exc).__name__, "message": str(exc), "code": code}
    if exc.__cause__ is not None:
        error["cause"] = {
            "kind": type(exc.__cause__).__name__,
            "message": str(exc.__cause__)[:2000],
        }
    if hasattr(exc, "next_attempt_at"):
        error["next_attempt_at"] = exc.next_attempt_at
    if machine:
        print(
            json.dumps(
                {
                    "schema": "gtdataloader-cli-v1",
                    "operation": operation,
                    "ok": False,
                    "error": error,
                },
                allow_nan=False,
            )
        )
    print(f"GTDataLoader error ({code}): {exc}", file=sys.stderr)
    return code
