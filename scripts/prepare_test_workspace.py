"""Create a private full-test workspace using a separately obtained corpus."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publication_support import DataError, prepare_workspace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument(
        "--data-root",
        type=Path,
        required=True,
        help="External directory laid out like tests/reference",
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="New private directory outside the checkout"
    )
    args = parser.parse_args()
    try:
        result = prepare_workspace(args.project, args.data_root, args.output)
    except (OSError, ValueError, KeyError) as exc:
        print("FULL TEST WORKSPACE NOT READY:", exc, file=sys.stderr)
        return 5
    print(result)
    print("External scientific inputs are present only in this private test workspace.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
