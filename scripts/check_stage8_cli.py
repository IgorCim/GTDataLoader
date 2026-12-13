"""Offline MIO acceptance in a clean NumPy-only environment, including real CLI."""

import argparse, hashlib, importlib.util, json, shutil, subprocess, sys
from pathlib import Path
from dataclasses import replace
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    assert all(
        importlib.util.find_spec(x) is None
        for x in ["gtsimulation", "pytest", "scipy", "pyshtools", "eoxmagmod"]
    )
    from gtdataloader import api
    from gtdataloader.mio_profiles import PROFILES, COEFFICIENT_ATOL_NT
    from gtdataloader.storage.http import HTTPResult

    F = Path(__file__).resolve().parents[1] / "tests/reference/mio"
    report = dict(
        passed=False,
        mode="complete official pinned MIO sources / frozen independent EOX values; explicitly offline fixture transport",
        GT_installed=False,
        pytest_installed=False,
        eoxmagmod_installed=False,
        products={},
        commands=[],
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
            opts = (
                ["--source", "difi", "--model-version", "6"]
                if code == 1
                else ["--source", "cm6", "--component", "ionosphere"]
            )
            base = run(
                label + "-convert",
                [
                    "convert",
                    *opts,
                    "--input",
                    F / p["filename"],
                    "--output-dir",
                    root / "converted",
                ],
            )
            assert (
                base["status"] == "raw_canonical_only"
                and base["products"][0]["total_values"] == 136800
                and base["products"][0]["gt_input_file"] is None
            )
            view = run(label + "-inspect", ["inspect", "--bundle", base["bundle"], "--rows", 1])
            assert len(view["head"][0]["primary_below_sheet"]) == 5
            run(label + "-validate", ["validate", "--bundle", base["bundle"]])
            exported = run(
                label + "-canonical",
                [
                    "export",
                    "--bundle",
                    base["bundle"],
                    "--target",
                    "canonical",
                    "--output-dir",
                    root / "exports",
                ],
            )
            for target in ["gt", "gt-legacy"]:
                run(
                    label + "-refuse-" + target,
                    [
                        "export",
                        "--bundle",
                        base["bundle"],
                        "--target",
                        target,
                        "--output-dir",
                        root / "must-not-exist",
                    ],
                    2,
                )
            with np.load(F / (p["model"] + "-eox-reference.npz"), allow_pickle=False) as ref:
                for j, (season, mut, flux) in enumerate(ref["phase_cases"]):
                    for component in ["primary", "induced"]:
                        for region in ["below", "above"]:
                            selected = api.select_mio_coefficients(
                                base["bundle"],
                                season=float(season),
                                mut=float(mut),
                                f107=float(flux),
                                component=component,
                                region=region,
                            )
                            np.testing.assert_allclose(
                                selected["coefficients"],
                                ref[component + "_" + region][j],
                                rtol=0,
                                atol=COEFFICIENT_ATOL_NT,
                            )
            req = api.MIORequest(p["model"], output_dir=root / "seed")
            seed = api.fetch(req, cache=cache)
            hit = api.fetch(req, cache=cache)
            assert hit["mode"] == "validated_cache"
            replay = run(
                label + "-offline",
                [
                    "fetch",
                    *opts,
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
            bad = root / ("corrupt-" + label)
            shutil.copytree(base["bundle"], bad)
            raw = next((bad / "raw").iterdir())
            raw.write_bytes(raw.read_bytes() + b"changed")
            run(label + "-tamper", ["validate", "--bundle", bad], 4)
            report["products"][p["model"]] = dict(
                passed=True,
                status="raw_canonical_only",
                total_values=136800,
                tensor_shape=[1368, 5, 5, 2],
                components=2,
                independent_phase_cases=24,
                gt_export_refused=True,
                cache_offline=True,
                tamper_refusal=True,
                source_sha256=p["sha256"],
                bundles=[base["bundle"], exported["bundle"], replay["bundle"]],
            )
        assert client.calls == 2 and not (root / "must-not-exist").exists()
        report["fixture_transport_calls"] = client.calls
        report["passed"] = True
    finally:
        (root / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        "MIO_CLI PASS: 2 products; 136800 values each; primary/induced; all Fourier terms; independent phases; cache/offline/tamper; GT export refused; no GT/pytest/EOX/SciPy"
    )


if __name__ == "__main__":
    main()
