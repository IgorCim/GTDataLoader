"""Read explicit Loader packets in GT; save a field and a 501-point proton track."""

import argparse
from datetime import datetime
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(table[:, 1], table[:, 2], color="#125a9c", label="trajectory")
    ax.scatter(table[[0, -1], 1], table[[0, -1], 2], color=["green", "red"], zorder=3)
    ax.set(xlabel="GEO x, m", ylabel="GEO y, m",
           title=f"Proton 100 MeV; IGRF14 + T{args.model}; x-y projection")
    ax.set_aspect("equal", adjustable="datalim")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(args.output / "trajectory.svg", metadata={"Date": None})
    plt.close(fig)
    print("UTC", args.at, "model", args.model, "drivers", np.atleast_1d(external.parmod)[:4])
    print("EXTERNAL_GEO_nT", external_nt)
    print("TOTAL_GEO_nT", total_nt)
    print("GT_READER_PASS", args.output, "trajectory_rows=501")


if __name__ == "__main__":
    main()
