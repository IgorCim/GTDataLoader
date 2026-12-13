"""Install a Stage 2 wheel without GT, pymsis or pytest; verify storage acceptance."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import venv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", required=True, type=Path)
    parser.add_argument("--wheelhouse", required=True, type=Path)
    parser.add_argument("--pip-wheel", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if sys.version_info[:3] != (3, 12, 10) or sys.platform != "linux":
        parser.error("Use the verified Linux / CPython 3.12.10 baseline")
    wheel = args.wheel.resolve(strict=True)
    pip_wheel = args.pip_wheel.resolve(strict=True)
    wheelhouse = args.wheelhouse.resolve(strict=True)
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    venv.EnvBuilder(symlinks=True, with_pip=False).create(root / "env")
    python = root / "env/bin/python"
    commands = []

    def run(name, command):
        command = [str(x) for x in command]
        with (root / (name + ".log")).open("w", encoding="utf-8") as stream:
            process = subprocess.run(
                command,
                cwd=root,
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=subprocess.STDOUT,
                timeout=240,
            )
        commands.append({"name": name, "command": command, "exit_code": process.returncode})
        if process.returncode:
            print((root / (name + ".log")).read_text(encoding="utf-8", errors="replace")[-6000:])
            raise RuntimeError(name + " failed")

    bootstrap = "import sys,runpy;sys.path.insert(0,sys.argv[1]);sys.argv=['pip',*sys.argv[2:]];runpy.run_module('pip',run_name='__main__')"
    run(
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
    run(
        "install",
        [
            python,
            "-m",
            "pip",
            "install",
            "--no-index",
            "--find-links",
            wheelhouse,
            wheel,
            "--disable-pip-version-check",
        ],
    )
    run("pip-check", [python, "-m", "pip", "check"])
    probe = """import importlib.util,importlib.metadata as m,json,sys,gtdataloader
from pathlib import Path
from gtdataloader import api
assert all(importlib.util.find_spec(x) is None for x in ['gtsimulation','pymsis','pytest'])
assert Path(gtdataloader.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
assert m.version('gtdataloader')==gtdataloader.__version__
print(json.dumps({'python':sys.version,'package_file':gtdataloader.__file__,'versions':{x:m.version(x) for x in ['gtdataloader','numpy','pip']},'GT_installed':False,'pymsis_installed':False,'pytest_installed':False}))
"""
    run("probe", [python, "-B", "-I", "-c", probe])
    run(
        "storage",
        [
            python,
            "-B",
            "-I",
            Path(__file__).with_name("check_stage2_storage.py"),
            "--output",
            root / "storage",
        ],
    )
    storage = json.loads((root / "storage/report.json").read_text(encoding="utf-8"))
    if not storage["passed"] or any(
        storage[key] for key in ["GT_installed", "pymsis_installed", "pytest_installed"]
    ):
        raise AssertionError("Storage must pass in a minimal clean installation")
    report = {
        "passed": True,
        "wheel": str(wheel),
        "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
        "pip_wheel_sha256": hashlib.sha256(pip_wheel.read_bytes()).hexdigest(),
        "commands": commands,
        "environment": json.loads((root / "probe.log").read_text(encoding="utf-8")),
        "storage": storage,
    }
    (root / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("CLEAN_INSTALL PASS: GT absent; pymsis absent; pytest absent")
    print((root / "storage.log").read_text(encoding="utf-8"), end="")
    print("STAGE2_INSTALL_ACCEPTANCE PASS", root / "verification.json")


if __name__ == "__main__":
    main()
