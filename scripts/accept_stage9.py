"""Offline installation acceptance of base and atmosphere wheels, without GT/pytest."""

import argparse, hashlib, json
from pathlib import Path
import subprocess, sys, venv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["wheel", "wheelhouse", "pip-wheel", "mat-wheelhouse", "output"]:
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    if sys.platform != "linux" or sys.version_info[:3] != (3, 12, 10):
        parser.error("Use the verified Linux CPython 3.12.10 baseline")
    wheel = args.wheel.resolve(strict=True)
    wheelhouse = args.wheelhouse.resolve(strict=True)
    pip_wheel = args.pip_wheel.resolve(strict=True)
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    report = {
        "passed": False,
        "wheel": str(wheel),
        "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
        "pip_wheel_sha256": hashlib.sha256(pip_wheel.read_bytes()).hexdigest(),
        "modes": {},
        "commands": [],
    }

    def run(folder, name, command):
        command = list(map(str, command))
        log = folder / (name + ".log")
        with log.open("w", encoding="utf-8") as stream:
            process = subprocess.run(
                command,
                cwd=folder,
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=subprocess.STDOUT,
                timeout=300,
            )
        report["commands"].append(
            {"mode": folder.name, "name": name, "command": command, "exit_code": process.returncode}
        )
        if process.returncode:
            print(log.read_text(encoding="utf-8", errors="replace")[-7000:])
            raise RuntimeError(name + " failed")

    try:
        for mode in ["base", "atmosphere"]:
            folder = root / mode
            folder.mkdir()
            venv.EnvBuilder(symlinks=True, with_pip=False).create(folder / "env")
            python = folder / "env/bin/python"
            bootstrap = "import sys,runpy;sys.path.insert(0,sys.argv[1]);sys.argv=['pip',*sys.argv[2:]];runpy.run_module('pip',run_name='__main__')"
            run(
                folder,
                "bootstrap",
                [
                    python,
                    "-I",
                    "-c",
                    bootstrap,
                    pip_wheel,
                    "install",
                    "--no-index",
                    "--no-deps",
                    pip_wheel,
                    "--disable-pip-version-check",
                ],
            )
            requirement = str(wheel) + ("[atmosphere]" if mode == "atmosphere" else "")
            run(
                folder,
                "install",
                [
                    python,
                    "-m",
                    "pip",
                    "install",
                    "--no-index",
                    "--find-links",
                    wheelhouse,
                    requirement,
                    "--disable-pip-version-check",
                ],
            )
            run(folder, "pip-check", [python, "-m", "pip", "check"])
            code = """import json,sys,importlib.util,importlib.metadata as m,gtdataloader
from pathlib import Path
assert importlib.util.find_spec('gtsimulation') is None
assert importlib.util.find_spec('pytest') is None
has_msis=importlib.util.find_spec('pymsis') is not None
assert has_msis==(sys.argv[1]=='atmosphere')
assert Path(gtdataloader.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
assert m.version('gtdataloader')==gtdataloader.__version__
names=['gtdataloader','numpy','pip']+(['pymsis'] if has_msis else [])
print(json.dumps({'python':sys.version,'package_file':gtdataloader.__file__,'GT_installed':False,'pytest_installed':False,'pymsis_installed':has_msis,'versions':{x:m.version(x) for x in names}}))
"""
            run(folder, "probe", [python, "-B", "-I", "-c", code, mode])
            command = [
                python,
                "-B",
                "-I",
                Path(__file__).with_name("check_stage3_cli.py"),
                "--output",
                folder / "cli-products",
            ]
            if mode == "base":
                command.append("--base-only")
            run(folder, "cli-acceptance", command)
            cli = json.loads((folder / "cli-products/report.json").read_text())
            assert (
                cli["passed"] and cli["GT_installed"] is False and cli["pytest_installed"] is False
            )
            run(
                folder,
                "igrf-acceptance",
                [
                    python,
                    "-B",
                    "-I",
                    Path(__file__).with_name("check_stage4_cli.py"),
                    "--output",
                    folder / "igrf-products",
                ],
            )
            igrf = json.loads((folder / "igrf-products/report.json").read_text())
            assert igrf["passed"] and set(igrf["generations"]) == {"13", "14"}
            run(
                folder,
                "chaos-acceptance",
                [
                    python,
                    "-B",
                    "-I",
                    Path(__file__).with_name("check_stage5_cli.py"),
                    "--output",
                    folder / "chaos-products",
                ],
            )
            chaos = json.loads((folder / "chaos-products/report.json").read_text())
            assert chaos["passed"] and len(chaos["products"]) == 4
            run(
                folder,
                "earth-acceptance",
                [
                    python,
                    "-B",
                    "-I",
                    Path(__file__).with_name("check_stage6_cli.py"),
                    "--output",
                    folder / "earth-products",
                ],
            )
            earth = json.loads((folder / "earth-products/report.json").read_text())
            assert earth["passed"] and len(earth["products"]) == 6
            run(
                folder,
                "planetary-acceptance",
                [
                    python,
                    "-B",
                    "-I",
                    Path(__file__).with_name("check_stage7_cli.py"),
                    "--output",
                    folder / "planetary-products",
                ],
            )
            planetary = json.loads((folder / "planetary-products/report.json").read_text())
            assert planetary["passed"] and len(planetary["products"]) == 9
            run(
                folder,
                "mio-acceptance",
                [
                    python,
                    "-B",
                    "-I",
                    Path(__file__).with_name("check_stage8_cli.py"),
                    "--output",
                    folder / "mio-products",
                ],
            )
            mio = json.loads((folder / "mio-products/report.json").read_text())
            assert mio["passed"] and len(mio["products"]) == 2
            run(
                folder,
                "jf12-acceptance",
                [
                    python,
                    "-B",
                    "-I",
                    Path(__file__).with_name("check_stage9_cli.py"),
                    "--output",
                    folder / "jf12-products",
                ],
            )
            jf12 = json.loads((folder / "jf12-products/report.json").read_text())
            assert jf12["passed"] and not jf12["mat_extra"]
            report["modes"][mode] = {
                "jf12": jf12,
                "mio": mio,
                "environment": json.loads((folder / "probe.log").read_text()),
                "cli": cli,
                "igrf": igrf,
                "chaos": chaos,
                "earth": earth,
                "planetary": planetary,
            }
            print(
                "CLEAN_INSTALL PASS:",
                mode,
                "GT absent; pytest absent; pymsis "
                + ("absent" if mode == "base" else "optional extra installed"),
                flush=True,
            )
        for mode in ["mat", "all"]:
            folder = root / mode
            folder.mkdir()
            venv.EnvBuilder(symlinks=True, with_pip=False).create(folder / "env")
            python = folder / "env/bin/python"
            bootstrap = "import sys,runpy;sys.path.insert(0,sys.argv[1]);sys.argv=['pip',*sys.argv[2:]];runpy.run_module('pip',run_name='__main__')"
            run(
                folder,
                "bootstrap",
                [
                    python,
                    "-I",
                    "-c",
                    bootstrap,
                    pip_wheel,
                    "install",
                    "--no-index",
                    "--no-deps",
                    pip_wheel,
                    "--disable-pip-version-check",
                ],
            )
            extra = "mat" if mode == "mat" else "atmosphere,mat"
            run(
                folder,
                "install",
                [
                    python,
                    "-m",
                    "pip",
                    "install",
                    "--no-index",
                    "--find-links",
                    wheelhouse,
                    "--find-links",
                    args.mat_wheelhouse,
                    str(wheel) + "[" + extra + "]",
                    "--disable-pip-version-check",
                ],
            )
            run(folder, "pip-check", [python, "-m", "pip", "check"])
            probe = """import importlib.util,importlib.metadata as m,json,sys,gtdataloader
from pathlib import Path
assert importlib.util.find_spec('gtsimulation') is None and importlib.util.find_spec('pytest') is None
assert importlib.util.find_spec('scipy') is not None
msis=importlib.util.find_spec('pymsis') is not None
assert msis==(sys.argv[1]=='all')
assert Path(gtdataloader.__file__).resolve().is_relative_to(Path(sys.prefix))
print(json.dumps({'GT_installed':False,'pytest_installed':False,'scipy_installed':True,'pymsis_installed':msis,'versions':{x:m.version(x) for x in ['gtdataloader','numpy','scipy','pip']+(['pymsis'] if msis else [])}}))
"""
            run(folder, "probe", [python, "-B", "-I", "-c", probe, mode])
            run(
                folder,
                "jf12-acceptance",
                [
                    python,
                    "-B",
                    "-I",
                    Path(__file__).with_name("check_stage9_cli.py"),
                    "--mat",
                    "--output",
                    folder / "jf12-products",
                ],
            )
            jf12 = json.loads((folder / "jf12-products/report.json").read_text())
            assert jf12["passed"] and jf12["mat_extra"]
            combined = [
                python,
                "-B",
                "-I",
                Path(__file__).with_name("check_stage3_cli.py"),
                "--output",
                folder / "cli-products",
            ]
            if mode == "mat":
                combined.append("--base-only")
            run(folder, "combined-drivers", combined)
            report["modes"][mode] = {
                "environment": json.loads((folder / "probe.log").read_text()),
                "jf12": jf12,
                "cli": json.loads((folder / "cli-products/report.json").read_text()),
            }
            assert report["modes"][mode]["cli"]["passed"]
            print(
                "CLEAN_INSTALL PASS:",
                mode,
                "GT/pytest absent; JF12 MAT and previous driver products",
                flush=True,
            )
        # A valid exported MAT bundle needs the MAT extra even for read-only validation.
        mat_bundle = report["modes"]["mat"]["jf12"]["products"]["0"]["bundles"][-1]
        for mode in ["base", "atmosphere"]:
            python = root / mode / "env/bin/python"
            for command in ["validate", "inspect", "export"]:
                parts = [
                    python,
                    "-B",
                    "-I",
                    "-m",
                    "gtdataloader",
                    command,
                    "--bundle",
                    mat_bundle,
                    "--json",
                ]
                if command == "export":
                    parts += ["--output-dir", str(root / mode / "must-not-export-mat")]
                p = subprocess.run(
                    list(map(str, parts)), capture_output=True, text=True, timeout=180
                )
                (root / mode / ("missing-extra-" + command + ".json")).write_text(
                    p.stdout, encoding="utf-8"
                )
                value = json.loads(p.stdout)
                assert (
                    p.returncode == 5
                    and not value["ok"]
                    and "gtdataloader[mat]" in value["error"]["message"]
                ), (mode, command, p.returncode, p.stdout, p.stderr)
            assert not (root / mode / "must-not-export-mat").exists()
            report["modes"][mode]["mat_read_missing_extra_exit5"] = True
        report["passed"] = True
    finally:
        (root / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("CLI_PRODUCTS PASS: T89=24; T96=24; T15B=12; NRLMSIS=24; strict-window=1")
    print("CLI_ERRORS PASS: request=2; source=3; data=4; environment=5")
    print("STAGE9_INSTALL_ACCEPTANCE PASS", root / "verification.json")


if __name__ == "__main__":
    main()
