"""Preserved legacy CLI plus dispatch to the separate Stage 3 commands."""

import argparse
import json
from pathlib import Path
import subprocess


def run(*, download_tsyganenko_inputs, download_ta15_inputs, download_atmosphere_inputs):
    parser = argparse.ArgumentParser(
        description="Download external GT drivers: T89/T96, T15B, NRLMSIS."
    )
    parser.add_argument("--start", required=True, help="UTC start, inclusive (ISO 8601)")
    parser.add_argument("--end", required=True, help="UTC end, exclusive (ISO 8601)")
    parser.add_argument("--model", choices=["89", "96", "15B", "nrlmsis"], default="96")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument(
        "--allow-provider-interpolation",
        action="store_true",
        help="TA15 only: accept provider quality flag 2",
    )
    args = parser.parse_args()
    if args.allow_provider_interpolation and args.model != "15B":
        parser.error("--allow-provider-interpolation requires --model 15B")
    try:
        if args.model == "15B":
            result = download_ta15_inputs(
                args.start,
                args.end,
                args.output_dir,
                allow_interpolated=args.allow_provider_interpolation,
            )
        elif args.model == "nrlmsis":
            result = download_atmosphere_inputs(
                args.start,
                args.end,
                args.output_dir,
                cache_dir=Path(args.output_dir) / ".celestrak-cache",
            )
        else:
            result = download_tsyganenko_inputs(
                args.start, args.end, args.output_dir, model=args.model
            )
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Input preparation failed: {exc}\n")
    print(json.dumps(result, indent=2))


def main():
    import sys

    argv = sys.argv[1:]
    if (
        argv
        and argv[0].startswith("--")
        and argv[0] not in {"--help", "--version", "--json"}
        and "--json" not in argv
    ):
        from gtdataloader.compat import fetcher

        return fetcher.main()
    from gtdataloader.cli_commands import main as command_main

    return command_main(argv)
