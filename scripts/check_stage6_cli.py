"""Six complete author products: clean CLI acceptance with NumPy alone."""

import argparse, importlib.util, json, subprocess, sys, shutil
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
        for x in ["gtsimulation", "scipy", "chaosmagpy", "pytest"]
    )
    from gtdataloader import api
    from gtdataloader.earth_profiles import PROFILES
    from gtdataloader.storage.http import HTTPResult

    F = Path(__file__).resolve().parents[1] / "tests/reference/earth"
    report = dict(
        passed=False,
        mode="complete author files / frozen independent controls; fixture transport explicitly offline",
        products={},
        commands=[],
        GT_installed=False,
        scipy_installed=False,
        pytest_installed=False,
    )

    def run(name, args, code=0):
        command = [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, args), "--json"]
        p = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=120)
        (root / (name + ".json")).write_text(p.stdout, encoding="utf-8")
        (root / (name + ".stderr.txt")).write_text(p.stderr, encoding="utf-8")
        report["commands"].append(
            dict(name=name, args=command, exit_code=p.returncode, expected=code)
        )
        assert p.returncode == code, (name, p.returncode, p.stdout, p.stderr)
        value = json.loads(p.stdout)
        assert value["schema"] == "gtdataloader-cli-v1" and value["ok"] == (code == 0)
        return value["result"] if code == 0 else value["error"]

    class Client:
        allow_loopback_http = False
        calls = 0

        def get(self, url, **kwargs):
            self.calls += 1
            p = next(p for p in PROFILES.values() if p["url"] == url)
            return HTTPResult((F / p["filename"]).read_bytes(), url, url, None)

    client = Client()
    cache = api.SourceCache(root / "cache", client=client)
    try:
        for code, p in PROFILES.items():
            label = str(code)
            base = run(
                label + "-convert",
                [
                    "convert",
                    "--source",
                    p["source"],
                    "--component",
                    p["component"],
                    "--input",
                    F / p["filename"],
                    "--output-dir",
                    root / "converted",
                ],
            )
            assert base["profile"] == code
            preview = run(label + "-inspect", ["inspect", "--bundle", base["bundle"], "--rows", 1])
            assert preview["head"][0]["n"] == p["selected"][0]
            with np.load(F / f"controls/profile-{code}.npz", allow_pickle=False) as ref:
                i = len(ref["dates"]) // 2
                at = float(ref["dates"][i])
                expected = ref["coefficients"][i]
            snap = run(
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
            np.testing.assert_allclose(
                api.select_coefficients(snap["bundle"], at)["coefficients"],
                expected,
                rtol=0,
                atol=2e-4,
            )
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
            req = api.EarthModelRequest(p["source"], p["component"], output_dir=root / "seed")
            seed = api.fetch(req, cache=cache)
            hit = api.fetch(req, cache=cache)
            assert hit["mode"] == "validated_cache"
            replay = run(
                label + "-offline",
                [
                    "fetch",
                    "--source",
                    p["source"],
                    "--component",
                    p["component"],
                    "--offline",
                    "--cache-dir",
                    root / "cache",
                    "--output-dir",
                    root / "offline",
                ],
            )
            assert (
                replay["mode"] == "offline_replay"
                and replay["source_records"][0]["retrieved_at"]
                == seed["source_records"][0]["retrieved_at"]
            )
            if p["closed"]:
                run(
                    label + "-no-at",
                    ["export", "--bundle", base["bundle"], "--target", "gt-legacy"],
                    2,
                )
                run(
                    label + "-late",
                    [
                        "export",
                        "--bundle",
                        base["bundle"],
                        "--at",
                        2199.0,
                        "--output-dir",
                        root / "outside",
                    ],
                    4,
                )
                if p["time"] == "source_decimal_year_only":
                    run(
                        label + "-ambiguous-utc",
                        [
                            "export",
                            "--bundle",
                            base["bundle"],
                            "--at",
                            "2014-01-01",
                            "--output-dir",
                            root / "outside",
                        ],
                        2,
                    )
            bad = root / ("corrupt-" + label)
            shutil.copytree(base["bundle"], bad)
            raw = next((bad / "raw").iterdir())
            raw.write_bytes(raw.read_bytes() + b"changed")
            run(label + "-tamper", ["validate", "--bundle", bad], 4)
            report["products"][label] = dict(
                passed=True,
                source=p["source"],
                component=p["component"],
                coefficient_count=len(expected),
                cache_offline=True,
                tamper_refusal=True,
                legacy=True,
            )
        assert client.calls == 6 and not (root / "outside").exists()
        report["fixture_transport_calls"] = client.calls
        report["passed"] = True
    finally:
        (root / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        "EARTH_CLI PASS: CM6 core/static; COV-OBS.x2 internal mean; LCS-1; SIFM core/static; independent coefficients; cache/offline/tamper; no GT/SciPy/pytest"
    )


if __name__ == "__main__":
    main()
