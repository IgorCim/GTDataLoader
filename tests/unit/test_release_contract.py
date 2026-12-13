"""Publication must not silently equate data provenance with permission."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest
from gtdataloader import api

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "publication_gate", ROOT / "scripts/check_publication.py"
)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def test_catalog_exposes_explicit_companion_contract_without_changing_mio_export():
    entries = api.catalog()["entries"]
    available = [e for e in entries if e["status"] != "not_required"]
    for row in available + [next(e for e in entries if e.get("source") == "cm6")["ionosphere"]]:
        assert row["gt_consumer"]["protocol"] == "gt-external-input-v1"
        assert row["gt_consumer"]["distribution"] == "0.4.1+gtdl.1"
        assert row["gt_consumer"]["automatic_builtin_replacement"] is False
    assert next(e for e in entries if e["model"] == "difi")["status"] == "raw_canonical_only"
    assert all("pending_stage10" not in e["gt_integration"] for e in available)


def test_catalog_consumer_descriptors_do_not_share_mutable_state():
    first = api.catalog()
    first["entries"][0]["gt_consumer"]["protocol"] = "bad"
    assert api.catalog()["entries"][0]["gt_consumer"]["protocol"] == "gt-external-input-v1"


def test_cli_catalog_reports_same_consumer_protocol_without_gt_import():
    result = subprocess.run(
        [sys.executable, "-B", "-I", "-m", "gtdataloader", "catalog", "--json"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    value = json.loads(result.stdout)["result"]
    assert value["entries"][0]["gt_consumer"]["protocol"] == "gt-external-input-v1"


@pytest.fixture
def rights(tmp_path):
    (tmp_path / "data.txt").write_bytes(b"coefficients")
    (tmp_path / "permission.txt").write_bytes(b"explicit permission for this fixture")
    return tmp_path, dict(
        path="data.txt",
        sha256=gate.sha(tmp_path / "data.txt"),
        status="confirmed",
        basis="test fixture only",
        evidence=[dict(path="permission.txt", sha256=gate.sha(tmp_path / "permission.txt"))],
    )


def test_gate_accepts_intact_confirmed_record(rights):
    root, row = rights
    assert gate.check_record(root, row)


def test_gate_holds_unknown_rights(rights):
    root, row = rights
    row.update(status="pending", evidence=[], basis=None)
    assert gate.check_record(root, row) is False


def test_gate_refuses_changed_data(rights):
    root, row = rights
    (root / "data.txt").write_bytes(b"changed")
    with pytest.raises(gate.IntegrityError, match="Changed file"):
        gate.check_record(root, row)


def test_gate_refuses_missing_permission_evidence(rights):
    root, row = rights
    row["evidence"] = []
    with pytest.raises(gate.IntegrityError, match="requires basis"):
        gate.check_record(root, row)


def test_gate_refuses_changed_permission_evidence(rights):
    root, row = rights
    (root / "permission.txt").write_bytes(b"changed")
    with pytest.raises(gate.IntegrityError, match="Changed rights evidence"):
        gate.check_record(root, row)


def test_gate_refuses_path_escape(rights):
    root, row = rights
    row["path"] = "../data.txt"
    with pytest.raises(gate.IntegrityError, match="Unsafe relative path"):
        gate.check_record(root, row)
