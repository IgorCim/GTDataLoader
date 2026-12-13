"""Run unchanged legacy and complete new suites against the selected install."""

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publication_support import DataError, verify_data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--mode", choices=["source", "wheel"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile", choices=["full", "core"], default="full")
    args = parser.parse_args()
    project = args.project.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    provenance = json.loads((project / "provenance.json").read_text())
    for row in provenance["legacy_test_files"]:
        assert hashlib.sha256((project / row["path"]).read_bytes()).hexdigest() == row["sha256"]
    import gtdataloader

    origin = Path(gtdataloader.__file__).resolve()
    if args.mode == "source":
        assert origin == project / "src/gtdataloader/__init__.py", origin
    else:
        assert origin.is_relative_to(Path(sys.prefix).resolve()), origin
        assert not origin.is_relative_to(project), origin
    assert importlib.util.find_spec("gtsimulation") is None
    if args.profile == "full":
        try:
            verify_data(project)
        except (OSError, ValueError, KeyError) as exc:
            print(
                "FULL SCIENTIFIC TESTS NOT RUN: supply external data with scripts/prepare_test_workspace.py. "
                + str(exc),
                file=sys.stderr,
            )
            return 5
        counts = json.loads((project / "tests/suite-counts.json").read_text())
    else:
        counts = json.loads((project / "tests/core-profile.json").read_text())["expected_counts"]
        print("CORE ONLY: full scientific acceptance is not being run", flush=True)
    env = dict(
        os.environ,
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
    )
    env.pop("GT_ADDON_USE_INSTALLED", None)
    results = {}
    for suite, count in counts.items():
        path = project / ("tests/legacy/tests" if suite == "legacy" else "tests/" + suite)
        xml = args.output / (suite + ".xml")
        with (args.output / (suite + ".log")).open("w") as stream:
            run = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-I",
                    "-m",
                    "pytest",
                    str(path),
                    "--gtdl-profile=" + args.profile,
                    "-q",
                    "-W",
                    "error",
                    "-p",
                    "no:cacheprovider",
                    "--junitxml=" + str(xml),
                    "--basetemp=" + str(args.output / (suite + "-temp")),
                ],
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=subprocess.STDOUT,
            )
        if run.returncode:
            print((args.output / (suite + ".log")).read_text(errors="replace")[-6000:])
        assert run.returncode == 0, suite
        suites = ET.parse(xml).getroot().findall("testsuite")
        result = {
            k: sum(int(s.get(k, 0)) for s in suites)
            for k in ["tests", "failures", "errors", "skipped"]
        }
        assert result == dict(tests=count, failures=0, errors=0, skipped=0), (suite, result)
        results[suite] = result
        print(
            args.profile.upper(),
            args.mode.upper(),
            suite.upper(),
            f"{count}/{count}; failures=0; errors=0; skipped=0",
            flush=True,
        )
    (args.output / "summary.json").write_text(
        json.dumps(
            dict(
                passed=True,
                origin=str(origin),
                profile=args.profile,
                mode=args.mode,
                results=results,
                full_scientific_acceptance=args.profile == "full",
            ),
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
