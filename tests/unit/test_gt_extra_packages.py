"""Full MIO/JF12 protocol and CLI; existing ordinary exports retain their contracts."""

from pathlib import Path
import json, subprocess, sys
import pytest
from gtdataloader import api
from gtdataloader.errors import RequestError, DriverDataError

F = Path(__file__).resolve().parents[1] / "reference"


@pytest.mark.parametrize(
    "model,filename", [("difi6", "SW_TEST_MIO_SHA_2D_XXXX_0701.txt"), ("cm6-mio", "MIO_CM6.DBL")]
)
def test_full_mio_handoff_and_old_gauss_export_refusal(tmp_path, model, filename):
    original = api.fetch(
        api.MIORequest(model, output_dir=tmp_path / "source", input_file=F / "mio" / filename)
    )
    assert original["status"] == "raw_canonical_only"
    prepared = api.prepare_gt(original["bundle"], tmp_path / "GT", model=model)
    checked = api.validate_gt_input(prepared["bundle"])
    assert checked["passed"] and checked["identity"]["family"] == "mio"
    assert checked["geophysical_applicability"].startswith("unverified")
    for kw in [{"at": "2016-01-01"}, {"purpose": "earth-reference"}, {"model": "IGRF"}]:
        with pytest.raises(RequestError):
            api.prepare_gt(original["bundle"], tmp_path / "bad", **kw)
    assert not (tmp_path / "bad").exists()
    with pytest.raises(RequestError):
        api.export(original["bundle"], tmp_path / "wrong-gauss", target="gt")


@pytest.mark.parametrize(
    "row",
    json.loads((F / "jf12/reference-provenance.json").read_text())["cases"],
    ids=lambda x: str(x["case"]),
)
def test_exact_jf12_generated_grid_handoff(tmp_path, row):
    original = api.generate(
        api.JF12Request(
            **row["parameters"], algorithm="gt-randomstate-v1", output_dir=tmp_path / "source"
        )
    )
    prepared = api.prepare_gt(original["bundle"], tmp_path / "GT", model="JF12")
    checked = api.validate_gt_input(prepared["bundle"])
    assert checked["passed"] and checked["identity"]["family"] == "jf12"
    for kw in [{"at": "2020-01-01"}, {"purpose": "earth-reference"}, {"model": "IGRF"}]:
        with pytest.raises(RequestError):
            api.prepare_gt(original["bundle"], tmp_path / "bad", **kw)
    assert not (tmp_path / "bad").exists()


def run(*args):
    result = subprocess.run(
        [sys.executable, "-B", "-I", "-m", "gtdataloader", *args, "--json"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    body = json.loads(result.stdout)
    return result, body


def test_cli_prepare_validate_and_error_classification(tmp_path):
    base = api.fetch(
        api.IGRFRequest(14, input_file=F / "igrf/igrf14coeffs.txt", output_dir=tmp_path / "models")
    )
    process, response = run(
        "prepare-gt",
        "--bundle",
        base["bundle"],
        "--at",
        "2026-01-01T12:00:00Z",
        "--output-dir",
        str(tmp_path / "GT"),
    )
    assert process.returncode == 0 and response["ok"] and response["operation"] == "prepare-gt"
    filename = response["result"]["gt_input_file"]
    process, response = run("validate-gt", "--input", filename)
    assert process.returncode == 0 and response["result"]["passed"]
    process, response = run(
        "prepare-gt", "--bundle", base["bundle"], "--output-dir", str(tmp_path / "bad")
    )
    assert (
        process.returncode == 2
        and response["error"]["kind"] == "RequestError"
        and not (tmp_path / "bad").exists()
    )
    (Path(filename).parent / "input.npz").write_bytes(b"changed")
    process, response = run("validate-gt", "--input", filename)
    assert process.returncode == 4 and not response["ok"]


@pytest.mark.parametrize(
    "command,args",
    [
        ("prepare-gt", []),
        ("validate-gt", []),
        ("prepare-gt", ["--bundle", "missing", "--purpose", "invalid"]),
    ],
)
def test_new_cli_invalid_args(command, args):
    process, response = run(command, *args)
    assert process.returncode == 2 and not response["ok"]
