"""New CLI machine contract and exit codes, with actual subprocess round trips."""

import errno, json
from pathlib import Path
import runpy, subprocess, sys

import pytest

from gtdataloader import api
from gtdataloader import cli_commands
from gtdataloader.errors import (
    RequestError,
    TransportError,
    CacheMiss,
    CacheError,
    DriverDataError,
    EnvironmentFailure,
    LockTimeout,
)

F = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/stage3_fixtures.py"))


def run(tmp_path, *args):
    process = subprocess.run(
        [sys.executable, "-B", "-I", "-m", "gtdataloader", *map(str, args)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return process, json.loads(process.stdout)


@pytest.mark.parametrize(
    "arguments",
    [
        ["fetch", "--source", "omni"],
        ["fetch", "--source", "igrf", "--date", "2023-10-15"],
        ["fetch", "--source", "omni", "--date", "2023-10-15", "--end", "2023-10-16"],
        ["fetch", "--source", "omni", "--date", "2023-10-15", "--allow-provider-interpolation"],
        ["fetch", "--source", "omni", "--date", "2023-10-15", "--strict-observed-window"],
        ["fetch", "--source", "omni", "--date", "2023-10-15", "--model", "t15b"],
        ["fetch", "--source", "omni", "--start", "2023-10-15T00:01", "--end", "2023-10-16"],
        ["inspect", "--bundle", "absent", "--rows", "-1"],
        ["export", "--bundle", "absent", "--target", "unsupported"],
        ["unknown-command"],
    ],
)
def test_invalid_cli_json_code_2_before_output(tmp_path, arguments):
    process, value = run(tmp_path, *arguments, "--json")
    assert (
        process.returncode == 2
        and value["schema"] == "gtdataloader-cli-v1"
        and value["ok"] is False
    )
    assert value["error"]["code"] == 2 and process.stderr
    assert not (tmp_path / "gtdataloader-data").exists()


@pytest.mark.parametrize(
    "error,code",
    [
        (RequestError("bad request"), 2),
        (TransportError("network"), 3),
        (CacheMiss("offline source missing"), 3),
        (CacheError("damaged cache"), 4),
        (DriverDataError("quality"), 4),
        (EnvironmentFailure("missing extra"), 5),
        (LockTimeout("busy"), 5),
        (PermissionError(errno.EACCES, "denied"), 5),
        (OSError(errno.ENOSPC, "full"), 5),
    ],
)
def test_all_failure_classes_json_and_code(monkeypatch, capsys, error, code):
    def fail(request):
        raise error

    monkeypatch.setattr(api, "fetch", fail)
    actual = cli_commands.main(["fetch", "--source", "omni", "--date", "2023-10-15", "--json"])
    captured = capsys.readouterr()
    value = json.loads(captured.out)
    assert actual == code and value["error"]["code"] == code and value["ok"] is False
    assert captured.err and "Preparing source" not in captured.out


def test_required_omni_command_default_directory_json_before_subcommand(tmp_path):
    data = F["write"](tmp_path / "input")
    process, value = run(
        tmp_path, "--json", "fetch", "--source", "omni", "--date", "2023-10-15", "--input-dir", data
    )
    assert process.returncode == 0, process.stderr
    result = value["result"]
    assert result["mode"] == "local_import"
    assert [x["rows"] for x in result["products"]] == [24, 24]
    assert Path(result["bundle"]).parent == tmp_path / "gtdataloader-data"
    assert len(result["source_records"]) == 1
    _, inspected = run(tmp_path, "inspect", "--bundle", result["bundle"], "--rows", "5", "--json")
    assert len(inspected["result"]["head"]) == 5 and inspected["result"]["head"][0]["t89"] == 3
    checked, validated = run(tmp_path, "validate", "--bundle", result["bundle"], "--json")
    assert checked.returncode == 0 and validated["result"]["passed"]


def test_ta15_cli_and_convert_export_commands(tmp_path):
    data = F["write"](tmp_path / "input")
    process, value = run(
        tmp_path,
        "fetch",
        "--source",
        "ta15",
        "--model",
        "t15b",
        "--start",
        "2023-01-01T00:30Z",
        "--end",
        "2023-01-01T01:30Z",
        "--input-dir",
        data,
        "--json",
    )
    assert process.returncode == 0, process.stderr
    assert value["result"]["products"][0]["rows"] == 12
    process, value = run(
        tmp_path,
        "convert",
        "--source",
        "omni",
        "--date",
        "2023-10-15",
        "--input",
        data / "omni2_2023.dat",
        "--format",
        "canonical",
        "--json",
    )
    assert process.returncode == 0, process.stderr
    assert all(x["gt_input_file"] is None for x in value["result"]["products"])
    process, exported = run(
        tmp_path, "export", "--bundle", value["result"]["bundle"], "--target", "gt", "--json"
    )
    assert process.returncode == 0, process.stderr
    assert exported["result"]["mode"] == "offline_replay" and all(
        x["gt_input_file"] for x in exported["result"]["products"]
    )


def test_cli_corrupt_copy_data_error_4(tmp_path):
    data = F["write"](tmp_path / "input")
    process, value = run(
        tmp_path, "fetch", "--source", "omni", "--date", "2023-10-15", "--input-dir", data, "--json"
    )
    assert process.returncode == 0
    root = Path(value["result"]["bundle"])
    (root / "gt/t89.npy").write_bytes(b"corrupted")
    process, failed = run(tmp_path, "validate", "--bundle", root, "--json")
    assert process.returncode == 4 and not failed["ok"] and failed["error"]["code"] == 4


def test_catalog_is_honest_and_read_only(tmp_path):
    process, value = run(tmp_path, "catalog", "--json")
    assert process.returncode == 0 and list(tmp_path.iterdir()) == []
    entries = {x["model"]: x for x in value["result"]["entries"]}
    assert entries["t89"]["status"] == "ready" and entries["nrlmsis"]["extra"] == "atmosphere"
    assert (
        entries["igrf"]["status"] == "ready" and entries["uf23"]["status"] == "not_required"
    )


def test_legacy_console_flags_still_use_legacy_main(monkeypatch):
    from gtdataloader import cli
    from gtdataloader.compat import fetcher

    calls = []
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "gtdataloader",
            "--start",
            "2023-10-15",
            "--end",
            "2023-10-16",
            "--model",
            "96",
            "--output-dir",
            "unused",
        ],
    )
    monkeypatch.setattr(fetcher, "main", lambda: calls.append("legacy"))
    assert cli.main() is None and calls == ["legacy"]


def test_cooldown_time_is_exposed_without_sleep(monkeypatch, capsys):
    from gtdataloader.errors import CooldownError

    def blocked(request):
        raise CooldownError("provider recovery", "2026-12-05T12:15:00+00:00")

    monkeypatch.setattr(api, "fetch", blocked)
    assert (
        cli_commands.main(["fetch", "--source", "celestrak", "--date", "2024-09-10", "--json"]) == 3
    )
    value = json.loads(capsys.readouterr().out)
    assert value["error"]["next_attempt_at"] == "2026-12-05T12:15:00+00:00"


def test_original_cause_is_retained_in_machine_error(monkeypatch, capsys):
    def failed(request):
        try:
            raise TimeoutError("controlled source deadline")
        except TimeoutError as error:
            raise TransportError("retrieval failed") from error

    monkeypatch.setattr(api, "fetch", failed)
    assert cli_commands.main(["fetch", "--source", "omni", "--date", "2023-10-15", "--json"]) == 3
    value = json.loads(capsys.readouterr().out)
    assert value["error"]["cause"] == {
        "kind": "TimeoutError",
        "message": "controlled source deadline",
    }
