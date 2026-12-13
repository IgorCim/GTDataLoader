"""Fresh-install JF12 acceptance: real CLI, exact original controls, optional MAT."""

import argparse, hashlib, importlib.util, json, shutil, subprocess, sys
from pathlib import Path
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mat", action="store_true")
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    assert all(
        importlib.util.find_spec(x) is None
        for x in ["gtsimulation", "pytest", "eoxmagmod", "pyshtools"]
    )
    assert (importlib.util.find_spec("scipy") is not None) == args.mat
    from gtdataloader import api

    F = Path(__file__).resolve().parents[1] / "tests/reference/jf12"
    report = dict(
        passed=False,
        GT_installed=False,
        pytest_installed=False,
        mat_extra=args.mat,
        products={},
        commands=[],
        scope="small generated grids; exact pinned original-generator control values; no claim of 512**3 generation",
    )

    def run(name, parts, code=0, machine=True):
        command = [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, parts)] + (
            ["--json"] if machine else []
        )
        p = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=180)
        (root / (name + ".stdout.txt")).write_text(p.stdout, encoding="utf-8")
        (root / (name + ".stderr.txt")).write_text(p.stderr, encoding="utf-8")
        report["commands"].append(
            dict(name=name, args=command, exit_code=p.returncode, expected=code)
        )
        assert p.returncode == code, (name, p.returncode, p.stdout, p.stderr)
        if not machine:
            return p.stdout
        value = json.loads(p.stdout)
        assert value["schema"] == "gtdataloader-cli-v1" and value["ok"] == (code == 0)
        return value["result"] if code == 0 else value["error"]

    params = [
        "--model",
        "jf12",
        "--algorithm",
        "gt-randomstate-v1",
        "--grid",
        "16",
        "--box-size",
        "1",
        "--l-min",
        ".125",
        "--l-max",
        "1",
        "--spectral-index",
        str(5 / 3),
    ]
    try:
        for seed, case in [(0, 1), (7, 2)]:
            label = str(seed)
            base = run(
                label + "-generate",
                ["generate", *params, "--seed", seed, "--output-dir", root / "generated"],
            )
            again = run(
                label + "-repeat",
                ["generate", *params, "--seed", seed, "--output-dir", root / "repeat"],
            )
            first = Path(base["products"][0]["canonical_file"])
            second = Path(again["products"][0]["canonical_file"])
            assert first.read_bytes() == second.read_bytes()
            with (
                np.load(first, allow_pickle=False) as a,
                np.load(F / f"case-{case}.npz", allow_pickle=False) as ref,
            ):
                assert all(np.array_equal(a[k], ref[k]) for k in ["Gx", "Gy", "Gz"])
            assert (
                abs(base["statistics"]["vector_rms"] - 1) < 5e-7
                and base["statistics"]["spectral_divergence_relative"] < 2e-6
            )
            view = run(label + "-inspect", ["inspect", "--bundle", base["bundle"], "--rows", 1])
            assert view["head"][0]["index"] == [0, 0, 0]
            run(label + "-validate", ["validate", "--bundle", base["bundle"]])
            canonical = run(
                label + "-canonical",
                [
                    "export",
                    "--bundle",
                    base["bundle"],
                    "--target",
                    "canonical",
                    "--output-dir",
                    root / "canonical",
                ],
            )
            assert (
                Path(canonical["products"][0]["canonical_file"]).read_bytes() == first.read_bytes()
            )
            if args.mat:
                mat = run(
                    label + "-mat",
                    [
                        "export",
                        "--bundle",
                        base["bundle"],
                        "--target",
                        "gt-mat",
                        "--output-dir",
                        root / "mat",
                    ],
                )
                run(label + "-validate-mat", ["validate", "--bundle", mat["bundle"]])
                from scipy.io import loadmat

                decoded = loadmat(mat["products"][0]["gt_input_file"], spmatrix=False)
                with np.load(first, allow_pickle=False) as a:
                    assert all(np.array_equal(decoded[k], a[k]) for k in ["Gx", "Gy", "Gz"])
                assert float(decoded["boxSize"].squeeze()) == 1.0
                gt = mat["bundle"]
            else:
                error = run(
                    label + "-missing-mat",
                    [
                        "export",
                        "--bundle",
                        base["bundle"],
                        "--target",
                        "gt-mat",
                        "--output-dir",
                        root / "must-not-create",
                    ],
                    5,
                )
                assert "gtdataloader[mat]" in error["message"]
                gt = None
            bad = root / ("tampered-" + label)
            shutil.copytree(base["bundle"], bad)
            p = bad / "raw/generation.json"
            p.write_bytes(p.read_bytes() + b"changed")
            run(label + "-tamper", ["validate", "--bundle", bad], 4)
            run(
                label + "-no-date",
                [
                    "export",
                    "--bundle",
                    base["bundle"],
                    "--at",
                    "2020-01-01",
                    "--output-dir",
                    root / "must-not-create",
                ],
                2,
            )
            report["products"][label] = dict(
                passed=True,
                seed=seed,
                grid=16,
                canonical_sha256=hashlib.sha256(first.read_bytes()).hexdigest(),
                repeat_byte_exact=True,
                original_control_array_exact=True,
                mat_roundtrip=args.mat,
                statistics=base["statistics"],
                bundles=[base["bundle"], canonical["bundle"]] + ([gt] if gt else []),
            )
        plan = run(
            "plan-512",
            [
                "generate",
                *params,
                "--seed",
                "0",
                "--grid",
                "512",
                "--l-min",
                str(2 / 512),
                "--dry-run",
                "--output-dir",
                root / "must-not-create",
            ],
        )
        assert not plan["generation_allowed"] and not plan["large_grid_512_verified"]
        run(
            "refuse-512",
            [
                "generate",
                *params,
                "--seed",
                "0",
                "--grid",
                "512",
                "--l-min",
                str(2 / 512),
                "--output-dir",
                root / "must-not-create",
            ],
            2,
        )
        text = run(
            "human-output",
            ["generate", *params, "--seed", "0", "--output-dir", root / "human"],
            machine=False,
        )
        assert "JF12mod:" in text and not (root / "must-not-create").exists()
        assert (
            report["products"]["0"]["canonical_sha256"]
            != report["products"]["7"]["canonical_sha256"]
        )
        report["passed"] = True
    finally:
        (root / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        "JF12_CLI PASS: seeds0/7 grid16; repeat/source controls exact; RMS/divergence/band; MAT="
        + str(args.mat)
        + "; tamper refusal; no Gauss date; grid512 plan/refusal; no GT/pytest"
    )


if __name__ == "__main__":
    main()
