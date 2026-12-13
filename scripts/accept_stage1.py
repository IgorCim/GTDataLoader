"""Install the wheel in a fresh local environment and validate four fixture products."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import venv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--wheelhouse", type=Path, required=True)
    parser.add_argument("--pip-wheel", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if sys.version_info[:3] != (3, 12, 10) or sys.platform != "linux":
        parser.error("The verified Stage 1 acceptance baseline is Linux / CPython 3.12.10")
    wheel = args.wheel.resolve(strict=True)
    pip_wheel = args.pip_wheel.resolve(strict=True)
    wheelhouse = args.wheelhouse.resolve(strict=True)
    output = args.output.resolve()
    if output.exists():
        parser.error("Output already exists; choose a NEW directory")
    output.mkdir(parents=True)
    environment = output / "env"
    venv.EnvBuilder(symlinks=True, with_pip=False).create(environment)
    python = environment / "bin" / "python"
    commands = []

    def run(name, command):
        log = output / (name + ".log")
        with log.open("w", encoding="utf-8") as stream:
            process = subprocess.run(
                [str(x) for x in command],
                cwd=output,
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=subprocess.STDOUT,
                timeout=240,
            )
        commands.append(
            {"name": name, "command": [str(x) for x in command], "exit_code": process.returncode}
        )
        if process.returncode:
            print(log.read_text(encoding="utf-8", errors="replace")[-6000:])
            raise RuntimeError(name + " failed; inspect " + str(log))

    bootstrap = (
        "import runpy,sys;sys.path.insert(0,sys.argv[1]);"
        "sys.argv=['pip',*sys.argv[2:]];runpy.run_module('pip',run_name='__main__')"
    )
    run(
        "bootstrap-pip",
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
    run(
        "install-wheel",
        [
            python,
            "-m",
            "pip",
            "install",
            "--no-index",
            "--find-links",
            wheelhouse,
            str(wheel) + "[atmosphere]",
            "--disable-pip-version-check",
        ],
    )
    run("pip-check", [python, "-m", "pip", "check"])
    probe = output / "installed-environment.json"
    code = (
        "import sys,importlib.util,importlib.metadata as m,json,gtdataloader;"
        "from pathlib import Path;"
        "assert importlib.util.find_spec('gtsimulation') is None;"
        "assert importlib.util.find_spec('pytest') is None;"
        "assert Path(gtdataloader.__file__).resolve().is_relative_to(Path(sys.prefix).resolve());"
        "print(json.dumps({'python':sys.version,'package':gtdataloader.__file__,"
        "'GT_installed':False,'pytest_installed':False,"
        "'versions':{n:m.version(n) for n in ['gtdataloader','numpy','pymsis','pip']}}))"
    )
    run("probe", [python, "-B", "-I", "-c", code])
    probe.write_text((output / "probe.log").read_text(encoding="utf-8"), encoding="utf-8")
    print("CLEAN_INSTALL PASS: GT absent; pytest absent", flush=True)
    run(
        "four-products",
        [
            python,
            "-B",
            "-I",
            Path(__file__).with_name("check_products.py"),
            "--output",
            output / "products",
        ],
    )
    product_report = json.loads(
        (output / "products" / "acceptance.json").read_text(encoding="utf-8")
    )
    if not product_report["passed"] or product_report["rows"] != {
        "89": 1,
        "96": 1,
        "15B": 2,
        "nrlmsis": 1,
    }:
        raise AssertionError("Unexpected four-product result")
    report = {
        "passed": True,
        "mode": "synthetic_fixture",
        "wheel": str(wheel),
        "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
        "pip_wheel_sha256": hashlib.sha256(pip_wheel.read_bytes()).hexdigest(),
        "environment": json.loads(probe.read_text(encoding="utf-8")),
        "commands": commands,
        "products": product_report,
    }
    (output / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("FOUR_PRODUCTS PASS: T89=1; T96=1; T15B=2; NRLMSIS=1; mode=synthetic_fixture")
    print("STAGE1_INSTALL_ACCEPTANCE PASS", str(output / "verification.json"))


if __name__ == "__main__":
    main()
