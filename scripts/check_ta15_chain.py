"""Run both OMNI-derived inputs through the public GT API in a GT-only environment."""

import argparse
import csv
from datetime import datetime, timezone
import importlib.metadata
import importlib.util
import json
from pathlib import Path

import numpy as np

from gtsimulation.common import Regions
from gtsimulation.input_data._io import ExternalInputError
from gtsimulation.magnetic_field.magnetosphere import Gauss, Tsyganenko
from gtsimulation.particle import Flux
from gtsimulation.particle.generator import distribution, spectrum
from gtsimulation.pusher import BunemanBorisSimulator


R0 = np.array([4 * 6371200.0, 1_000_000.0, 500_000.0])
V0 = np.array([0.0, 0.8, 0.6])
ENERGY = 100.0
STEP = 1e-6
SAMPLES = 501


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_time(value):
    value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def source_manifest(packet):
    return load_json(packet.parent / "source/manifest.json")


def igrf_hash(packet):
    return next(row["sha256"] for row in source_manifest(packet)["files"] if row["path"] == "raw/igrf14coeffs.txt")


def save_csv(path, keys, rows):
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(keys)
        writer.writerows(rows)


def run(mode, packet, reference, snapshot, date):
    print(f"GT_T15B_START {mode}", flush=True)
    external = Tsyganenko(date, "15B", input_file=packet, reference_file=reference)
    assert external.coordinate_frame == "GSW" and external.provider_flags == (1, 1)
    request = source_manifest(packet)["processing"][0]["request"]
    assert request["gsw_velocity"] == mode and request["b_index_frame"] == "gsw"
    assert request["upstream"] == "NASA OMNI HRO 5-min ASCII"
    assert igrf_hash(packet) == igrf_hash(reference) == igrf_hash(snapshot)
    with np.load(packet.parent / "input.npz", allow_pickle=False) as arrays:
        assert arrays["date"].shape == (12,)
        assert external.driver_index == 0
        np.testing.assert_array_equal(external.parmod, arrays["t15b"][0])
        np.testing.assert_allclose(external.geometric_tilt, arrays["tilt_gsw_rad"][0], rtol=0, atol=1e-12)
        np.testing.assert_equal(external.provider_tilt, arrays["tilt_gsw_rad"][0])
    internal = Gauss(date, "IGRF", "core", 14, coefficients_file=snapshot)
    field = internal + external
    external_nt = np.array(external.get_field(*R0)) * 1e9
    total_nt = np.array(field.get_field(*R0)) * 1e9
    flux = Flux(
        Spectrum=spectrum.Monolines(energy=ENERGY),
        Distribution=distribution.UserInput(R0=np.array([R0]), V0=np.array([V0])),
        Names="proton",
        Nevents=1,
    )
    simulator = BunemanBorisSimulator(
        flux, Num=SAMPLES, Step=STEP, Bfield=field, Date=date, Region=Regions.Magnetosphere,
        Save=[1, {"Clock": True, "Energy": True}], Verbose=0, ForwardTrck=1,
        Output=None, reference_file=reference,
    )
    track = simulator()[0][0]["Track"]
    coords = np.asarray(track["Coordinates"])
    times = np.asarray(track["Clock"]).reshape(-1)
    energies = np.asarray(track["Energy"]).reshape(-1)
    assert coords.shape == (SAMPLES, 3) and times.shape == energies.shape == (SAMPLES,)
    assert all(np.isfinite(array).all() for array in (coords, times, energies, external_nt, total_nt))
    drift = float(np.max(np.abs(energies - ENERGY)) / ENERGY)
    assert drift <= 1e-9 and float(np.linalg.norm(coords[-1] - coords[0])) > 0
    forbidden_date = read_time(load_json(packet)["time"]["end_exclusive_utc"])
    before = external.parmod.copy()
    try:
        external.update_state(forbidden_date)
    except ExternalInputError as exc:
        assert "outside half-open driver coverage" in str(exc)
        np.testing.assert_array_equal(external.parmod, before)
    else:
        raise AssertionError("GT accepted the first UTC instant outside the package")

    print(f"GT_T15B {mode} parmod={before.tolist()} B_external_nT={external_nt.tolist()}", flush=True)
    print(f"GT_TRACK {mode} points={len(times)} relative_energy_drift={drift:.3g} end_refusal=PASS", flush=True)
    return {
        "mode": mode, "parmod": before.tolist(), "external_nT": external_nt.tolist(),
        "total_nT": total_nt.tolist(), "points": len(times), "relative_energy_drift": drift,
        "end_refusal": True,
    }, times, coords, energies


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-provided", type=Path, required=True)
    parser.add_argument("--restore-aberration", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--igrf-field", type=Path, required=True)
    parser.add_argument("--date", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    assert importlib.util.find_spec("gtdataloader") is None
    version = importlib.metadata.version("GTsimulation")
    assert version == "0.4.1+gtdl.1"
    date = read_time(args.date)
    runs = [
        run(mode, packet, args.reference, args.igrf_field, date)
        for mode, packet in [("as-provided", args.as_provided), ("restore-aberration", args.restore_aberration)]
    ]
    raw, corrected = (entry[0] for entry in runs)
    np.testing.assert_array_equal(runs[0][1], runs[1][1])
    assert raw["parmod"][0] == corrected["parmod"][0]
    assert all(a != b for a, b in zip(raw["parmod"][1:], corrected["parmod"][1:], strict=True))
    delta_b = float(np.linalg.norm(np.subtract(raw["external_nT"], corrected["external_nT"])))
    delta_x = float(np.linalg.norm(runs[0][2][-1] - runs[1][2][-1]))
    assert delta_b > 0 and delta_x > 0
    args.out.mkdir(parents=True, exist_ok=False)
    save_csv(args.out / "field.csv", ["mode", "UTC", "Pdyn_nPa", "By_GSW_nT", "Bz_GSW_nT", "B_index",
             "Bx_external_GEO_nT", "By_external_GEO_nT", "Bz_external_GEO_nT",
             "Bx_total_GEO_nT", "By_total_GEO_nT", "Bz_total_GEO_nT"],
             ([row["mode"], args.date, *row["parmod"], *row["external_nT"], *row["total_nT"]] for row in (raw, corrected)))
    save_csv(args.out / "trajectory.csv", ["mode", "time_s", "x_m", "y_m", "z_m", "energy_MeV"],
             ([row["mode"], t, *xyz, energy] for row, times, coords, energies in runs
              for t, xyz, energy in zip(times, coords, energies, strict=True)))
    summary = {"GTsimulation": version, "utc": args.date, "position_GEO_m": R0.tolist(), "Pdyn_same": True,
               "B_external_difference_nT": delta_b, "final_positions_difference_m": delta_x, "runs": [raw, corrected]}
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"TA15_FULL_CHAIN PASS field_difference_nT={delta_b:.6g} final_positions_difference_m={delta_x:.6g}")


if __name__ == "__main__":
    main()
