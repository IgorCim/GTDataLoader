"""Read explicit Loader packets in GT; save a field and a 501-point proton track."""

import argparse
from datetime import datetime
from pathlib import Path

import numpy as np
from gtsimulation.common import Regions
from gtsimulation.magnetic_field.magnetosphere import Gauss, Tsyganenko
from gtsimulation.particle import Flux
from gtsimulation.particle.generator import distribution, spectrum
from gtsimulation.pusher import BunemanBorisSimulator


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=["89", "96", "15B"], required=True)
    parser.add_argument("--at", required=True, help="Exact UTC epoch, e.g. 2023-10-15T02:35:00Z")
    parser.add_argument("--drivers", required=True, type=Path)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not args.at.endswith("Z"):
        parser.error("--at must explicitly end with Z (UTC)")
    date = datetime.fromisoformat(args.at[:-1])
    external = Tsyganenko(date, args.model, input_file=str(args.drivers),
                         reference_file=str(args.reference))
    internal = Gauss(date, "IGRF", "core", 14, coefficients_file=str(args.snapshot))
    field = internal + external
    point = (25_484_800., 1_000_000., 500_000.)  # GEO, metres
    external_nt = np.asarray(external.get_field(*point)) * 1e9
    total_nt = np.asarray(field.get_field(*point)) * 1e9
    particles = Flux(
        Spectrum=spectrum.Monolines(energy=100.),
        Distribution=distribution.UserInput(
            R0=np.array([[4 * 6378137.1, 1_000_000., 500_000.]]),
            V0=np.array([[0., 0.8, 0.6]])),
        Names="proton", Nevents=1)
    simulation = BunemanBorisSimulator(
        particles, Num=501, Step=1e-6, Bfield=field, Date=date,
        Region=Regions.Magnetosphere, Save=[1, {"Clock": True, "Energy": True}],
        Verbose=0, Output=None)
    track = simulation()[0][0]["Track"]
    table = np.column_stack([track["Clock"], track["Coordinates"], track["Energy"]])
    if len(table) != 501 or not np.isfinite(table).all():
        raise RuntimeError("Expected 501 finite trajectory samples")
    args.output.mkdir(parents=True, exist_ok=False)
    np.savetxt(args.output / "field.csv", np.array([[*point, *external_nt, *total_nt]]),
               delimiter=",", comments="",
               header="x_m,y_m,z_m,Bx_external_nT,By_external_nT,Bz_external_nT,Bx_total_nT,By_total_nT,Bz_total_nT")
    np.savetxt(args.output / "trajectory.csv", table, delimiter=",", comments="",
               header="time_s,x_m,y_m,z_m,energy_MeV")
    # A dependency-free plot that can be opened in a browser.
    xy = table[:, 1:3]
    low, span = xy.min(axis=0), np.ptp(xy, axis=0)
    span[span == 0] = 1.
    xy = (xy - low) / span
    points = " ".join(f"{40+720*x:.3f},{360-320*y:.3f}" for x, y in xy)
    (args.output / "trajectory.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="410" viewBox="0 0 800 410">'
        '<rect width="800" height="410" fill="white"/>'
        '<text x="40" y="24" font-size="16">Proton 100 MeV; GEO x-y projection; independent axis scales</text>'
        f'<polyline points="{points}" fill="none" stroke="#125a9c" stroke-width="2"/>'
        '<text x="40" y="395" font-size="14">Numeric coordinates and SI units: trajectory.csv</text></svg>',
        encoding="utf-8")
    print("UTC", args.at, "model", args.model, "drivers", np.atleast_1d(external.parmod)[:4])
    print("EXTERNAL_GEO_nT", external_nt)
    print("TOTAL_GEO_nT", total_nt)
    print("GT_READER_PASS", args.output, "trajectory_rows=501")


if __name__ == "__main__":
    main()
