"""Offline CLI acceptance using complete pinned official IGRF tables; no pytest/GT."""

import argparse, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    assert importlib.util.find_spec("gtsimulation") is None
    assert importlib.util.find_spec("pytest") is None
    fixtures = Path(__file__).resolve().parents[1] / "tests/reference/igrf"
    report = {
        "passed": False,
        "data_mode": "complete_official_IGRF_reference_tables; no network",
        "GT_installed": False,
        "pytest_installed": False,
        "generations": {},
        "commands": [],
    }

    def run(name, arguments, expected=0):
        command = [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, arguments), "--json"]
        process = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=90)
        (root / (name + ".stdout.json")).write_text(process.stdout, encoding="utf-8")
        (root / (name + ".stderr.txt")).write_text(process.stderr, encoding="utf-8")
        report["commands"].append(
            {
                "name": name,
                "command": command,
                "exit_code": process.returncode,
                "expected_code": expected,
            }
        )
        if process.returncode != expected:
            raise AssertionError((name, process.returncode, process.stdout, process.stderr))
        response = json.loads(process.stdout)
        assert response["schema"] == "gtdataloader-cli-v1" and response["ok"] == (expected == 0)
        return response["result"] if expected == 0 else response["error"]

    try:
        from gtdataloader import api
        from gtdataloader.storage.http import HTTPResult

        class FixtureClient:
            allow_loopback_http = False
            calls = 0

            def get(self, url, **kwargs):
                self.calls += 1
                generation = 13 if "igrf13" in url else 14
                return HTTPResult(
                    (fixtures / f"igrf{generation}coeffs.txt").read_bytes(), url, url, None
                )

        client = FixtureClient()
        cache = api.SourceCache(root / "cache", client=client)
        for generation in [13, 14]:
            prefix = f"igrf{generation}"
            source = fixtures / f"igrf{generation}coeffs.txt"
            original_hash = hashlib.sha256(source.read_bytes()).hexdigest()
            base = run(
                prefix + "-convert",
                [
                    "convert",
                    "--source",
                    "igrf",
                    "--generation",
                    generation,
                    "--input",
                    source,
                    "--output-dir",
                    root / "converted",
                ],
            )
            bundle = base["bundle"]
            assert base["products"][0]["gt_input_file"] is None
            run(prefix + "-validate", ["validate", "--bundle", bundle])
            snapshots = {}
            for at, g10 in (
                [(2020.0, -29404.8), (2025.0, -29376.3)]
                if generation == 13
                else [(2025.0, -29350.0), (2026.0, -29337.4), (2030.0, -29287.0)]
            ):
                product = run(
                    prefix + "-snapshot-" + str(int(at)),
                    [
                        "export",
                        "--bundle",
                        bundle,
                        "--at",
                        f"{int(at)}-01-01T00:00Z",
                        "--output-dir",
                        root / "snapshots",
                    ],
                )
                assert product["products"][0]["gt_input_file"] is None
                preview = run(
                    prefix + "-inspect-" + str(int(at)),
                    ["inspect", "--bundle", product["bundle"], "--rows", 1],
                )
                assert abs(preview["snapshot"]["head"][0] - g10) <= 1e-10
                assert (
                    abs(api.select_coefficients(product["bundle"], at)["coefficients"][0] - g10)
                    <= 1e-10
                )
                try:
                    api.select_coefficients(product["bundle"], at - 0.01)
                except ValueError:
                    pass
                else:
                    raise AssertionError("Snapshot accepted a different date")
                snapshots[str(int(at))] = preview["snapshot"]["head"][0]
            legacy = run(
                prefix + "-legacy",
                [
                    "export",
                    "--bundle",
                    bundle,
                    "--target",
                    "gt-legacy",
                    "--output-dir",
                    root / "legacy",
                ],
            )
            run(prefix + "-legacy-validate", ["validate", "--bundle", legacy["bundle"]])
            assert legacy["products"][0]["gt_input_file"]
            end = 2025 if generation == 13 else 2030
            run(
                prefix + "-outside",
                [
                    "export",
                    "--bundle",
                    bundle,
                    "--at",
                    f"{end}-01-01T00:00:00.000001Z",
                    "--output-dir",
                    root / "outside",
                ],
                4,
            )
            request = api.IGRFRequest(
                generation, output_dir=root / "seed", cache_dir=root / "cache"
            )
            api.fetch(request, cache=cache)
            cached = api.fetch(request, cache=cache)
            assert cached["mode"] == "validated_cache"
            replay = run(
                prefix + "-offline",
                [
                    "fetch",
                    "--source",
                    "igrf",
                    "--generation",
                    generation,
                    "--offline",
                    "--cache-dir",
                    root / "cache",
                    "--output-dir",
                    root / "offline",
                ],
            )
            assert replay["mode"] == "offline_replay"
            assert (
                replay["source_records"][0]["retrieved_at"]
                == cached["source_records"][0]["retrieved_at"]
            )
            # Tamper a copy, then validate must fail and never repair it silently.
            import shutil

            corrupt = root / ("corrupt-" + prefix)
            shutil.copytree(bundle, corrupt)
            raw = corrupt / f"raw/igrf{generation}coeffs.txt"
            raw.write_bytes(raw.read_bytes() + b"tamper")
            run(prefix + "-tamper", ["validate", "--bundle", corrupt], 4)
            assert hashlib.sha256(source.read_bytes()).hexdigest() == original_hash
            report["generations"][str(generation)] = {
                "snapshots_g10_nt": snapshots,
                "canonical": True,
                "gt_legacy": True,
                "cache": True,
                "offline": True,
                "outside_refusal": True,
                "tamper_refusal": True,
            }
        assert client.calls == 2
        report["fixture_transport_calls"] = client.calls
        run("missing-generation", ["fetch", "--source", "igrf"], 2)
        run(
            "missing-source",
            ["convert", "--source", "igrf", "--generation", "14", "--input", root / "absent"],
            3,
        )
        assert not (root / "outside").exists()
        report["passed"] = True
    finally:
        (root / "report.json").write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    print(
        "IGRF_CLI PASS: generations=13/14; g10 2025=-29350.0; 2026=-29337.4; closed endpoints; cache; offline; tamper refusal"
    )


if __name__ == "__main__":
    main()
