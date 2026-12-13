"""Real isolated pymsis integration; intentionally separate from native base tests."""

import hashlib
import importlib.util
from pathlib import Path
import runpy
import sys

import numpy as np

from gtdataloader import api

F = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/stage3_fixtures.py"))


def test_real_worker_full_day_and_unchanged_parent(tmp_path):
    assert "pymsis" not in sys.modules
    spec = importlib.util.find_spec("pymsis")
    default = Path(spec.origin).parent / "SW-All.csv"
    before = hashlib.sha256(default.read_bytes()).hexdigest() if default.exists() else None
    data = F["write"](tmp_path / "inputs")
    result = api.fetch(
        api.FetchRequest(
            "celestrak", date="2024-09-10", input_dir=data, output_dir=tmp_path / "out"
        )
    )
    assert result["products"][0]["rows"] == 24
    rows = api.load_atmosphere_inputs(result["products"][0]["gt_input_file"])
    np.testing.assert_array_equal(rows["f107"], np.full(24, 102))
    np.testing.assert_array_equal(rows["f107a"], np.full(24, 110))
    np.testing.assert_array_equal(rows["ap"][0], [4, 25, 24, 23, 22, 17.5, 9.5])
    np.testing.assert_array_equal(rows["ap"][3], [4, 26, 25, 24, 23, 18.5, 10.5])
    np.testing.assert_array_equal(rows["ap"][23], [4, 32, 31, 30, 29, 24.5, 16.5])
    assert "pymsis" not in sys.modules
    assert (
        hashlib.sha256(default.read_bytes()).hexdigest() if default.exists() else None
    ) == before
    assert api.validate(result["bundle"])["passed"]


def test_real_worker_strict_window_and_canonical_export_without_worker(tmp_path, monkeypatch):
    data = F["write"](tmp_path / "inputs")
    request = api.FetchRequest(
        "celestrak",
        start="2024-09-10",
        end="2024-09-10T01:00",
        input_dir=data / "strict",
        strict_observed_window=True,
        include_gt=False,
        output_dir=tmp_path / "out",
    )
    result = api.fetch(request)
    assert result["products"][0]["gt_input_file"] is None
    assert (
        api.select_inputs(result["bundle"], "nrlmsis", "2024-09-10")["values"][
            "center81_observed_window_verified"
        ]
        is True
    )
    from gtdataloader.services import driver_fetch

    def forbidden(*args):
        raise AssertionError("Offline export invoked worker")

    monkeypatch.setattr(driver_fetch, "run_atmosphere", forbidden)
    exported = api.export(result["bundle"], tmp_path / "exported")
    rows = api.load_atmosphere_inputs(exported["products"][0]["gt_input_file"])
    np.testing.assert_array_equal(rows["f107"], [100])
    np.testing.assert_array_equal(rows["ap"], np.ones((1, 7)))
    assert exported["mode"] == "offline_replay"


def test_real_cli_atmosphere_outside_repository(tmp_path):
    import json, subprocess

    data = F["write"](tmp_path / "inputs")
    process = subprocess.run(
        [
            sys.executable,
            "-B",
            "-I",
            "-m",
            "gtdataloader",
            "fetch",
            "--source",
            "celestrak",
            "--model",
            "nrlmsis",
            "--date",
            "2024-09-10",
            "--input-dir",
            str(data),
            "--json",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert process.returncode == 0, process.stderr
    value = json.loads(process.stdout)
    assert value["schema"] == "gtdataloader-cli-v1" and value["ok"]
    assert (
        value["result"]["products"][0]["rows"] == 24 and value["result"]["mode"] == "local_import"
    )
    rows = api.load_atmosphere_inputs(value["result"]["products"][0]["gt_input_file"])
    np.testing.assert_array_equal(rows["ap"][0], [4, 25, 24, 23, 22, 17.5, 9.5])
