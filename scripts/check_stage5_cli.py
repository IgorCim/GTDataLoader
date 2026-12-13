"""Offline exact-version CHAOS acceptance without GT, SciPy or pytest."""

import argparse, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    assert all(
        importlib.util.find_spec(x) is None
        for x in ["gtsimulation", "scipy", "pytest", "chaosmagpy"]
    )
    F = Path(__file__).resolve().parents[1] / "tests/reference/chaos"
    report = {
        "passed": False,
        "mode": "complete_official_CHAOS_files_and_independent_MAT_references; offline",
        "GT_installed": False,
        "scipy_installed": False,
        "pytest_installed": False,
        "products": {},
        "commands": [],
    }

    def run(name, args, code=0):
        command = [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, args), "--json"]
        p = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=120)
        (root / (name + ".json")).write_text(p.stdout, encoding="utf-8")
        (root / (name + ".stderr.txt")).write_text(p.stderr, encoding="utf-8")
        report["commands"].append(
            {"name": name, "args": command, "exit_code": p.returncode, "expected": code}
        )
        assert p.returncode == code, (name, p.returncode, p.stdout, p.stderr)
        value = json.loads(p.stdout)
        assert value["schema"] == "gtdataloader-cli-v1" and value["ok"] == (code == 0)
        return value["result"] if code == 0 else value["error"]

    try:
        from gtdataloader import api
        from gtdataloader.chaos_profiles import PROFILES
        from gtdataloader.storage.http import HTTPResult

        class FixtureClient:
            allow_loopback_http = False
            calls = 0

            def get(self, url, **kwargs):
                self.calls += 1
                v, c = next(key for key, p in PROFILES.items() if p["url"] == url)
                return HTTPResult((F / f"CHAOS-{v}_{c}.shc").read_bytes(), url, url, None)

        client = FixtureClient()
        cache = api.SourceCache(root / "cache", client=client)
        for v, c in PROFILES:
            label = f"{v}-{c}"
            base = run(
                label + "-convert",
                [
                    "convert",
                    "--source",
                    "chaos",
                    "--model-version",
                    v,
                    "--component",
                    c,
                    "--input",
                    F / f"CHAOS-{v}_{c}.shc",
                    "--output-dir",
                    root / "converted",
                ],
            )
            assert base["version"] == v and base["component"] == c
            preview = run(label + "-inspect", ["inspect", "--bundle", base["bundle"], "--rows", 1])
            assert preview["head"][0]["n"] == (1 if c == "core" else 21)
            with np.load(F / f"CHAOS-{v}_{c}.npz", allow_pickle=False) as archive:
                row = len(archive["times"]) // 2
                time = float(archive["times"][row])
                expected = archive["coefficients"][row]
            at = 2000 + time / 365.25
            result = run(
                label + "-snapshot",
                [
                    "export",
                    "--bundle",
                    base["bundle"],
                    "--at",
                    at,
                    "--output-dir",
                    root / "snapshots",
                ],
            )
            values = api.select_coefficients(result["bundle"], at)
            np.testing.assert_allclose(values["coefficients"], expected, rtol=0, atol=1e-4)
            legacy = run(
                label + "-legacy",
                [
                    "export",
                    "--bundle",
                    base["bundle"],
                    "--at",
                    at,
                    "--target",
                    "gt-legacy",
                    "--output-dir",
                    root / "legacy",
                ],
            )
            run(label + "-validate", ["validate", "--bundle", legacy["bundle"]])
            if c == "core":
                run(
                    label + "-no-date",
                    ["export", "--bundle", base["bundle"], "--target", "gt-legacy"],
                    2,
                )
                for date in ["1900-01-01", "2040-01-01"]:
                    run(
                        label + "-outside-" + date,
                        [
                            "export",
                            "--bundle",
                            base["bundle"],
                            "--at",
                            date,
                            "--output-dir",
                            root / "outside",
                        ],
                        4,
                    )
                try:
                    api.select_coefficients(result["bundle"], at + 0.001)
                except ValueError:
                    pass
                else:
                    raise AssertionError("Core snapshot accepted another date")
            else:
                assert (
                    api.select_coefficients(result["bundle"], "2100-01-01")["coefficients"]
                    == values["coefficients"]
                )
            req = api.CHAOSRequest(v, c, output_dir=root / "seed")
            seed = api.fetch(req, cache=cache)
            hit = api.fetch(req, cache=cache)
            assert hit["mode"] == "validated_cache"
            replay = run(
                label + "-offline",
                [
                    "fetch",
                    "--source",
                    "chaos",
                    "--model-version",
                    v,
                    "--component",
                    c,
                    "--offline",
                    "--cache-dir",
                    root / "cache",
                    "--output-dir",
                    root / "offline",
                ],
            )
            assert (
                replay["mode"] == "offline_replay"
                and seed["source_records"][0]["retrieved_at"]
                == replay["source_records"][0]["retrieved_at"]
            )
            import shutil

            bad = root / ("corrupt-" + label)
            shutil.copytree(base["bundle"], bad)
            raw = next((bad / "raw").iterdir())
            raw.write_bytes(raw.read_bytes() + b"changed")
            run(label + "-tamper", ["validate", "--bundle", bad], 4)
            report["products"][label] = {
                "passed": True,
                "coefficient_count": len(expected),
                "snapshot": True,
                "legacy": True,
                "cache_offline": True,
                "tamper_refusal": True,
            }
        assert client.calls == 4 and not (root / "outside").exists()
        report["fixture_transport_calls"] = client.calls
        report["passed"] = True
    finally:
        (root / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        "CHAOS_CLI PASS: 7.18/core,static; 8.5/core,static; exact snapshots; independent coefficients; cache/offline/tamper; no GT/SciPy/pytest"
    )


if __name__ == "__main__":
    main()
