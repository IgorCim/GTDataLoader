"""Reproducible CLI acceptance on labelled local synthetic sources, without pytest."""

import argparse
from dataclasses import replace
import importlib.util
import json
from pathlib import Path
import runpy
import subprocess
import sys

import numpy as np

from gtdataloader import api
from gtdataloader.sources.omni import OMNI_BASE_URL
from gtdataloader.storage.http import HTTPResult


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--base-only", action="store_true")
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    work = root / "working-directory"
    work.mkdir()
    scope = runpy.run_path(str(Path(__file__).with_name("stage3_fixtures.py")))
    data = scope["write"](root / "SYNTHETIC-inputs")
    commands = []
    products = {}

    def run(name, arguments, expected=0):
        command = [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, arguments), "--json"]
        process = subprocess.run(command, cwd=work, capture_output=True, text=True, timeout=180)
        (root / (name + ".stdout.json")).write_text(process.stdout, encoding="utf-8")
        (root / (name + ".stderr.log")).write_text(process.stderr, encoding="utf-8")
        record = {
            "name": name,
            "command": command,
            "exit_code": process.returncode,
            "expected_exit_code": expected,
        }
        commands.append(record)
        if process.returncode != expected:
            raise AssertionError(name + " unexpected code: " + process.stderr[-4000:])
        value = json.loads(process.stdout)
        if value["schema"] != "gtdataloader-cli-v1" or value["ok"] != (expected == 0):
            raise AssertionError("Invalid JSON machine contract")
        return value["result"] if expected == 0 else value["error"]

    omni = run(
        "omni-default", ["fetch", "--source", "omni", "--date", "2023-10-15", "--input-dir", data]
    )
    assert [x["rows"] for x in omni["products"]] == [24, 24]
    assert Path(omni["bundle"]).parent == work / "gtdataloader-data"
    assert len(omni["source_records"]) == 1 and omni["mode"] == "local_import"
    products["omni"] = omni
    for p in omni["products"]:
        rows = api.load_inputs(p["gt_input_file"], p["model"].removeprefix("t"))
        if p["model"] == "t89":
            np.testing.assert_array_equal(rows["T89_input"], np.full(24, 3))
        else:
            np.testing.assert_array_equal(rows["T96_input"], np.tile([2.3, -25, 4, -3], (24, 1)))
    ta15 = run(
        "ta15",
        [
            "fetch",
            "--source",
            "ta15",
            "--model",
            "t15b",
            "--start",
            "2023-01-01T00:30Z",
            "--end",
            "2023-01-01T01:30Z",
            "--input-dir",
            data,
        ],
    )
    assert ta15["products"][0]["rows"] == 12
    selected = api.select_inputs(ta15["bundle"], "t15b", "2023-01-01T00:34:59")
    assert selected["values"]["tilt_gsw_rad"] == -0.4 and selected["values"][
        "velocity_gse_km_s"
    ] == [-600, -20, -10]
    products["ta15"] = ta15
    inspected = run("inspect", ["inspect", "--bundle", ta15["bundle"], "--rows", "5"])
    assert len(inspected["head"]) == 5 and "GSW" in inspected["metadata"]["science"]["coordinates"]
    run("validate", ["validate", "--bundle", omni["bundle"]])
    converted = run(
        "convert-canonical",
        [
            "convert",
            "--source",
            "omni",
            "--date",
            "2023-10-15",
            "--input",
            data / "omni2_2023.dat",
            "--format",
            "canonical",
        ],
    )
    assert all(p["gt_input_file"] is None for p in converted["products"])
    exported = run("export-gt", ["export", "--bundle", converted["bundle"], "--target", "gt"])
    assert exported["mode"] == "offline_replay"
    for first, second in zip(omni["products"], exported["products"]):
        assert (
            Path(first["gt_input_file"]).read_bytes() == Path(second["gt_input_file"]).read_bytes()
        )
    products["exported"] = exported
    import shutil

    damaged = root / "damaged-copy"
    shutil.copytree(omni["bundle"], damaged)
    (damaged / "gt/t89.npy").write_bytes(b"deliberately damaged fixture")
    run("reject-corrupt", ["validate", "--bundle", damaged], 4)
    assert api.validate(omni["bundle"])["passed"]
    run(
        "reject-request",
        ["fetch", "--source", "omni", "--date", "2023-10-15", "--model", "t15b"],
        2,
    )
    run(
        "reject-offline-missing",
        [
            "fetch",
            "--source",
            "omni",
            "--date",
            "2023-10-15",
            "--offline",
            "--cache-dir",
            root / "missing-cache",
        ],
        3,
    )
    catalog = run("catalog", ["catalog"])
    assert next(x for x in catalog["entries"] if x["model"] == "igrf")["status"] == "ready"

    # A deliberately injected in-memory transport seeds this PRIVATE fixture
    # cache. Its internal 'network' mode is synthetic, not a provider download.
    class FixtureClient:
        allow_loopback_http = False
        calls = 0

        def get(self, url, **kwargs):
            self.calls += 1
            if url != OMNI_BASE_URL + "/omni2_2023.dat":
                raise AssertionError("Unexpected fixture request")
            return HTTPResult(scope["omni"](), url, url, None)

    client = FixtureClient()
    cache = api.SourceCache(root / "SYNTHETIC-cache", client=client)
    seeded = api.fetch(
        api.FetchRequest(
            "omni",
            date="2023-10-15",
            output_dir=root / "seeded",
            cache_dir=root / "SYNTHETIC-cache",
        ),
        cache=cache,
    )
    replayed = run(
        "fetch-offline-cache",
        [
            "fetch",
            "--source",
            "omni",
            "--date",
            "2023-10-15",
            "--offline",
            "--cache-dir",
            root / "SYNTHETIC-cache",
        ],
    )
    assert client.calls == 1 and replayed["mode"] == "offline_replay"
    assert (
        seeded["source_records"][0]["retrieved_at"] == replayed["source_records"][0]["retrieved_at"]
    )
    if args.base_only:
        assert importlib.util.find_spec("pymsis") is None
        run(
            "missing-atmosphere-extra",
            ["fetch", "--source", "celestrak", "--date", "2024-09-10", "--input-dir", data],
            5,
        )
    else:
        atmosphere = run(
            "nrlmsis",
            [
                "fetch",
                "--source",
                "celestrak",
                "--model",
                "nrlmsis",
                "--date",
                "2024-09-10",
                "--input-dir",
                data,
            ],
        )
        assert atmosphere["products"][0]["rows"] == 24
        rows = api.load_atmosphere_inputs(atmosphere["products"][0]["gt_input_file"])
        np.testing.assert_array_equal(rows["f107"], np.full(24, 102))
        np.testing.assert_array_equal(rows["f107a"], np.full(24, 110))
        np.testing.assert_array_equal(rows["ap"][0], [4, 25, 24, 23, 22, 17.5, 9.5])
        np.testing.assert_array_equal(rows["ap"][23], [4, 32, 31, 30, 29, 24.5, 16.5])
        strict = run(
            "nrlmsis-strict-window",
            [
                "fetch",
                "--source",
                "celestrak",
                "--start",
                "2024-09-10",
                "--end",
                "2024-09-10T01:00",
                "--input-dir",
                data / "strict",
                "--strict-observed-window",
            ],
        )
        assert (
            api.select_inputs(strict["bundle"], "nrlmsis", "2024-09-10")["values"][
                "center81_observed_window_verified"
            ]
            is True
        )
        products["nrlmsis"] = atmosphere
        products["nrlmsis_strict"] = strict
    assert importlib.util.find_spec("gtsimulation") is None and "pymsis" not in sys.modules
    report = {
        "passed": True,
        "mode": "synthetic_fixture",
        "external_provider_requests": 0,
        "fixture_transport_calls": client.calls,
        "fixture_cache_note": "Private injected transport uses internal network bookkeeping; this is not a real provider retrieval",
        "rows": {
            "t89": 24,
            "t96": 24,
            "t15b": 12,
            **({} if args.base_only else {"nrlmsis": 24, "nrlmsis_strict": 1}),
        },
        "base_only": args.base_only,
        "products": products,
        "commands": commands,
        "corrupt_copy_rejected_code": 4,
        "invalid_request_code": 2,
        "missing_offline_source_code": 3,
        "GT_installed": False,
        "pytest_installed": importlib.util.find_spec("pytest") is not None,
        "pymsis_imported_in_parent": False,
    }
    (root / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        "CLI_PRODUCTS PASS: T89=24; T96=24; T15B=12"
        + ("" if args.base_only else "; NRLMSIS=24; strict-window=1")
    )
    print(
        "CLI_ERRORS PASS: request=2; source=3; data=4"
        + ("; environment=5" if args.base_only else "")
    )
    print("CLI_OFFLINE_EXPORT_INSPECT PASS: source time preserved; original bundle unchanged")
    print("STAGE3_CLI_ACCEPTANCE PASS: mode=synthetic_fixture", root / "report.json")


if __name__ == "__main__":
    main()
