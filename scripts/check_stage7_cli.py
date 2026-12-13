"""Nine complete planetary sources: CLI acceptance with NumPy alone."""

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
        for x in ["gtsimulation", "scipy", "pyshtools", "chaosmagpy", "pytest"]
    )
    from gtdataloader import api
    from gtdataloader.planetary_profiles import PROFILES
    from gtdataloader.storage.http import HTTPResult

    F = Path(__file__).resolve().parents[1] / "tests/reference/planetary"
    report = dict(
        passed=False,
        mode="complete pinned source files / frozen independent controls; fixture transport explicitly offline",
        products={},
        commands=[],
        GT_installed=False,
        scipy_installed=False,
        pyshtools_installed=False,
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
                    "planetary",
                    "--model",
                    p["model"],
                    "--input",
                    F / p["filename"],
                    "--output-dir",
                    root / "converted",
                ],
            )
            assert (
                base["profile"] == code
                and base["body"] == p["body"]
                and base["reference_radius_km"] == p["reference_radius_km"]
            )
            preview = run(label + "-inspect", ["inspect", "--bundle", base["bundle"], "--rows", 1])
            assert preview["head"][0]["n"] == 1 and preview["source_degree"] == p["source_degree"]
            with np.load(F / f"controls/profile-{code}.npz", allow_pickle=False) as ref:
                expected = ref["coefficients"].copy()
                full = ref["source_coefficients"].copy()
            np.testing.assert_allclose(
                api.select_coefficients(base["bundle"])["coefficients"], expected, rtol=0, atol=1e-9
            )
            with np.load(base["products"][0]["canonical_file"], allow_pickle=False) as a:
                np.testing.assert_allclose(a["source_values"], full, rtol=0, atol=1e-9)
            legacy = run(
                label + "-legacy",
                [
                    "export",
                    "--bundle",
                    base["bundle"],
                    "--target",
                    "gt-legacy",
                    "--output-dir",
                    root / "legacy",
                ],
            )
            run(label + "-validate", ["validate", "--bundle", legacy["bundle"]])
            run(
                label + "-unsupported-time",
                [
                    "export",
                    "--bundle",
                    base["bundle"],
                    "--at",
                    "2025-01-01",
                    "--output-dir",
                    root / "must-not-exist",
                ],
                2,
            )
            req = api.PlanetaryRequest(p["model"], output_dir=root / "seed")
            seed = api.fetch(req, cache=cache)
            hit = api.fetch(req, cache=cache)
            assert hit["source_records"][0]["mode"] == "validated_cache"
            replay = run(
                label + "-offline",
                [
                    "fetch",
                    "--source",
                    "planetary",
                    "--model",
                    p["model"],
                    "--offline",
                    "--cache-dir",
                    root / "cache",
                    "--output-dir",
                    root / "offline",
                ],
            )
            assert (
                replay["source_records"][0]["mode"] == "offline_replay"
                and replay["source_records"][0]["retrieved_at"]
                == seed["source_records"][0]["retrieved_at"]
            )
            assert replay["mode"] == (
                "gt_archive" if p["origin"] == "gt_archive" else "offline_replay"
            )
            bad = root / ("corrupt-" + label)
            shutil.copytree(base["bundle"], bad)
            raw = next((bad / "raw").iterdir())
            raw.write_bytes(raw.read_bytes() + b"changed")
            run(label + "-tamper", ["validate", "--bundle", bad], 4)
            report["products"][label] = dict(
                passed=True,
                model=p["model"],
                body=p["body"],
                reference_radius_km=p["reference_radius_km"],
                source_origin=p["origin"],
                source_degree=p["source_degree"],
                gt_degree=p["gt_degree"],
                source_coefficient_count=len(full),
                coefficient_count=len(expected),
                cache_offline=True,
                tamper_refusal=True,
                legacy=True,
            )
        assert client.calls == 9 and not (root / "must-not-exist").exists()
        report["fixture_transport_calls"] = client.calls
        report["passed"] = True
    finally:
        (root / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        "PLANETARY_CLI PASS: 9 products; full sources; fixed GT degrees; radii; independent coefficients; cache/offline/tamper; no GT/SciPy/SHTOOLS/pytest"
    )


if __name__ == "__main__":
    main()
