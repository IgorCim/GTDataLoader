"""Validate the recorded full local run before an optional package-index release."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publication_support import source_fingerprint, load_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        report = json.loads((args.project / "validation/full-scientific.json").read_text())
        assert report["passed"] and report["profile"] == "full"
        assert report["source_fingerprint"] == source_fingerprint(args.project)
        assert report["test_data_id"] == load_manifest(args.project)["id"]
        counts = json.loads((args.project / "tests/suite-counts.json").read_text())
        for mode in ["source", "wheel"]:
            for suite, count in counts.items():
                assert report["results"][mode][suite] == dict(
                    tests=count, failures=0, errors=0, skipped=0
                )
        assert report["scientific_data_distributed"] is False
    except (OSError, ValueError, KeyError, AssertionError) as exc:
        print("FULL LOCAL VALIDATION REQUIRED:", exc, file=sys.stderr)
        return 1
    print("RECORDED_FULL_LOCAL_VALIDATION_MATCHES_CURRENT_CODE; scientific data remains external")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
