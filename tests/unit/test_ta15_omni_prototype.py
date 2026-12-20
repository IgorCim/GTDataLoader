import csv
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from gtdataloader import api
from gtdataloader.cli_commands import main
from gtdataloader.converters.ta15_geometry import gse_to_gsw
from gtdataloader.converters.ta15_omni import b_index
from gtdataloader.gauss_types import natural_indices
from gtdataloader.parsers.igrf import parse_igrf


START = datetime(2023, 10, 15, 2)


def igrf_text():
    years = list(range(1900, 2026, 5))
    labels = ["DGRF" if 1945 <= year < 2025 else "IGRF" for year in years]
    lines = [
        "# 14th Generation International Geomagnetic Reference Field Schmidt semi-normalised spherical harmonic coefficients, degree n=1,13",
        "# in units nanoTesla for IGRF and definitive DGRF main-field models (degree n=1,8 nanoTesla/year for secular variation (SV))",
        "c/s deg ord " + " ".join(labels) + " SV",
        "g/h n m " + " ".join(f"{year}.0" for year in years) + " 2025-30",
    ]
    dipole = {(1, 0, 0): -29_500, (1, 1, 0): -1_500, (1, 1, 1): 4_600}
    for n, m, kind in zip(*natural_indices()):
        value = dipole.get((n, m, kind), 0)
        lines.append(" ".join(["h" if kind else "g", str(n), str(m), *[str(value)] * len(years), "0"]))
    return "\n".join(lines).encode("ascii")


def omni_row(stamp, *, gse=(4.0, 3.0, -5.0), gsm=(3.0, -5.0), wind=(-400.0, -25.0, 10.0)):
    fields = [0] * 49
    fields[:4] = stamp.year, stamp.timetuple().tm_yday, stamp.hour, stamp.minute
    fields[8] = 15
    fields[14:17] = gse
    fields[17:19] = gsm
    fields[21] = 400.0
    fields[22:25] = wind
    fields[25] = 5.0
    fields[27] = 1.60
    return " ".join(map(str, fields))


@pytest.fixture
def trial(tmp_path, capsys):
    source = tmp_path / "omni_5min2023.asc"
    igrf = tmp_path / "igrf14coeffs.txt"
    igrf.write_bytes(igrf_text())
    directory = tmp_path / "exports"

    def run(lines, velocity="as-provided", frame="gsm", *, start=START, expected=0, extra=()):
        source.write_text("\n".join(lines), encoding="ascii")
        flags = [
            "derive-ta15", "--omni", str(source), "--igrf14", str(igrf),
            "--start", start.isoformat(), "--end", (start + timedelta(minutes=5)).isoformat(),
            "--output-dir", str(directory), "--json",
        ]
        if velocity is not None:
            flags.extend(("--gsw-velocity", velocity))
        if frame is not None:
            flags.extend(("--b-index-frame", frame))
        assert main(flags + list(extra)) == expected
        message = json.loads(capsys.readouterr().out)
        if expected != 0:
            return message["error"]
        result = message["result"]
        with open(result["csv"], newline="", encoding="utf-8") as stream:
            row, = csv.DictReader(stream)
        with open(result["csv"], "rb") as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == result["csv_sha256"]
        return result, row

    return run, directory


def series(start=START):
    return [omni_row(start + timedelta(minutes=offset)) for offset in range(-30, 1, 5)]


def test_gsw_modes_change_basis_but_not_pressure_or_gsm_index(trial):
    run, _ = trial
    unshifted, a = run(series())
    shifted, b = run(series(), "restore-aberration")
    assert unshifted["gsw_velocity"] == "as-provided"
    assert shifted["gsw_velocity"] == "restore-aberration"
    assert unshifted["csv"] != shifted["csv"]
    assert a["status"] == b["status"] == "complete"
    assert float(a["vy_used_gse_km_s"]) == -25.0
    assert float(b["vy_used_gse_km_s"]) == pytest.approx(4.78)
    assert abs(float(a["by_gsw_nt"]) - float(b["by_gsw_nt"])) > 0.1
    assert abs(float(a["tilt_gsw_rad"]) - float(b["tilt_gsw_rad"])) > 1e-3
    assert a["pdyn_npa"] == b["pdyn_npa"]
    assert float(a["pdyn_npa"]) == pytest.approx(1.552)
    assert a["b_index"] == b["b_index"]
    assert a["omni_pfn_percent_interpolated"] == "15"


def test_gsw_index_changes_when_its_basis_changes(trial):
    run, _ = trial
    _, a = run(series(), "as-provided", "gsw")
    _, b = run(series(), "restore-aberration", "gsw")
    assert abs(float(a["b_index"]) - float(b["b_index"])) > 1e-4


@pytest.mark.parametrize(("by", "bz", "expected"), [(0, 0, 0), (0, 5, 0), (0, -5, 1), (5, 0, 0.125), (-5, 0, 0.125)])
def test_b_index_exact_analytic_cases(by, bz, expected):
    assert b_index(5, 400, by, bz) == pytest.approx(expected)


def test_seven_samples_across_year_boundary_exclude_future(trial):
    run, _ = trial
    start = datetime(2024, 1, 1)
    lines = [
        omni_row(start + timedelta(minutes=offset), gsm=(0, -(i + 1)))
        for i, offset in enumerate(range(-30, 1, 5))
    ]
    lines.append(omni_row(start + timedelta(minutes=5), gsm=(0, -80)))
    result, row = run(lines, start=start)
    assert result["history_start"] == "2023-12-31T23:30:00Z"
    assert row["b_index_window_count"] == "7"
    assert float(row["b_index"]) == pytest.approx(0.8)
    assert float(row["b_index_instant"]) == pytest.approx(1.4)


def test_missing_imf_and_missing_timestamp_are_not_silently_averaged(trial):
    run, _ = trial
    lines = series()
    lines[2] = omni_row(START - timedelta(minutes=20), gse=(9999.99, 3, -5))
    del lines[0]
    _, row = run(lines)
    assert row["field_window_count"] == "5"
    assert row["b_index_window_count"] == "6"
    assert row["by_gsw_nt"] == row["bz_gsw_nt"] == row["b_index"] == ""
    assert row["status"] == "incomplete-field-window|incomplete-b-index-window"


def test_index_outside_model_is_visible_at_its_actual_value(trial):
    run, _ = trial
    lines = [
        omni_row(START + timedelta(minutes=offset), gsm=(0, -30))
        for offset in range(-30, 1, 5)
    ]
    _, row = run(lines)
    assert float(row["b_index"]) == pytest.approx(6)
    assert row["status"] == "b-index-outside-gt-range"


def test_velocity_gap_affects_gsw_but_does_not_change_pressure_or_gsm_index(trial):
    run, _ = trial
    lines = series()
    lines[-1] = omni_row(START, wind=(-400, 99999.9, 10))
    _, gsm = run(lines, "restore-aberration", "gsm")
    _, gsw = run(lines, "restore-aberration", "gsw")
    assert gsm["pdyn_npa"] == gsw["pdyn_npa"] != ""
    assert gsm["tilt_gsw_rad"] == gsw["tilt_gsw_rad"] == ""
    assert gsm["b_index_window_count"] == "7"
    assert gsw["b_index_window_count"] == "6"
    assert gsm["b_index"] != "" and gsw["b_index"] == ""


def test_duplicate_time_and_ambiguous_choices_leave_no_output(trial):
    run, directory = trial
    rows = series()
    assert "duplicate" in run(rows + [rows[-1]], expected=4)["message"]
    assert "--gsw-velocity" in run(rows, velocity=None, expected=2)["message"]
    assert "--b-index-frame" in run(rows, frame=None, expected=2)["message"]
    assert not directory.exists()


def test_gse_to_gsw_is_right_handed_and_preserves_vector_norm():
    igrf = parse_igrf(igrf_text(), 14)
    wind = np.array([-400.0, -25.0, 10.0])
    rotation, tilt = gse_to_gsw(START, igrf, wind)
    np.testing.assert_allclose(rotation @ rotation.T, np.eye(3), atol=1e-14)
    assert np.linalg.det(rotation) == pytest.approx(1)
    np.testing.assert_allclose(rotation @ wind, [-np.linalg.norm(wind), 0, 0], atol=1e-12)
    assert abs(tilt) < np.pi / 2


@pytest.mark.parametrize("mode", ["as-provided", "restore-aberration"])
def test_derived_t15b_passes_existing_public_gt_input_protocol(trial, mode):
    run, directory = trial
    result, row = run(series(), mode, "gsw", extra=("--for-gt",))
    packet = api.prepare_gt(result["bundle"], directory / "handoff", model="T15B")
    ready = api.validate_gt_input(packet["gt_input_file"])
    assert ready["identity"]["model"] == "T15B"
    assert ready["time"]["step_seconds"] == 300
    packet_root = Path(packet["bundle"])
    with np.load(packet_root / "input.npz", allow_pickle=False) as arrays:
        assert arrays["t15b"][0].tolist() == [float(row[k]) for k in (
            "pdyn_npa", "by_gsw_nt", "bz_gsw_nt", "b_index"
        )]
        assert arrays["velocity_gse_km_s"][0, 1] == float(row["vy_used_gse_km_s"])
        assert arrays["tilt_gsw_rad"][0] == float(row["tilt_gsw_rad"])
        assert arrays["imf_flag"][0] == arrays["sw_flag"][0] == 1
    manifest = json.loads((packet_root / "source/manifest.json").read_text(encoding="utf-8"))
    request = manifest["processing"][0]["request"]
    assert request["gsw_velocity"] == mode
    assert request["upstream"] == "NASA OMNI HRO 5-min ASCII"
    assert (packet_root / "source/raw/igrf14coeffs.txt").read_bytes() == igrf_text()


def test_simulation_export_refuses_gsm_and_incomplete_windows(trial):
    run, directory = trial
    assert "requires --b-index-frame gsw" in run(series(), expected=2, extra=("--for-gt",))["message"]
    error = run(series()[1:], frame="gsw", expected=4, extra=("--for-gt",))
    assert "incomplete-field-window" in error["message"]
    assert list(directory.iterdir()) == []


def test_simulation_export_refuses_outside_gt_index_limit(trial):
    run, directory = trial
    lines = [omni_row(START + timedelta(minutes=offset), gse=(0, 0, -30)) for offset in range(-30, 1, 5)]
    error = run(lines, frame="gsw", expected=4, extra=("--for-gt",))
    assert "b-index-outside-gt-range" in error["message"]
    assert list(directory.iterdir()) == []
