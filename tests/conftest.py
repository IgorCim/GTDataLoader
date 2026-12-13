"""Keep full scientific tests strict; expose an explicit data-free core profile."""

import json
from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from publication_support import DataError, verify_data


def pytest_addoption(parser):
    parser.addoption("--gtdl-profile", choices=["full", "core"], default="full")


def pytest_sessionstart(session):
    if session.config.getoption("--gtdl-profile") == "full":
        try:
            verify_data(ROOT)
        except (OSError, ValueError, KeyError) as exc:
            raise pytest.UsageError(
                "Full scientific tests require separately supplied, SHA-verified data. "
                "Create a private workspace with scripts/prepare_test_workspace.py "
                "--data-root <external-reference-directory> --output <new-directory>. "
                "For the explicitly limited data-free suite use --gtdl-profile core. " + str(exc)
            ) from exc


def pytest_ignore_collect(collection_path, config):
    if config.getoption("--gtdl-profile") != "core":
        return None
    path = Path(collection_path)
    if path.parent == ROOT / "tests/unit" and path.name.startswith("test"):
        allowed = json.loads((ROOT / "tests/core-profile.json").read_text())["unit_modules"]
        return path.name not in allowed
    return None


def pytest_report_header(config):
    if config.getoption("--gtdl-profile") == "core":
        return "CORE PROFILE: external-data modules are not collected; this is not full scientific acceptance."
    return "FULL PROFILE: all declared scientific inputs verified before collection."
