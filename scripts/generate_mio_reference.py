"""Generate controls solely with unmodified ESA-VirES; never import Loader."""

from pathlib import Path
import hashlib, json, sys
from datetime import datetime, timezone
import numpy as np
from eoxmagmod.magnetic_model.parser_mio import parse_swarm_mio_file
from eoxmagmod.magnetic_model.loader_mio import (
    load_coeff_swarm_mio_internal,
    load_coeff_swarm_mio_external,
    load_model_swarm_mio_internal,
    load_model_swarm_mio_external,
)
from eoxmagmod.time_util import mjd2000_to_year_fraction
from eoxmagmod.magnetic_time import mjd2000_to_magnetic_universal_time
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source-dir", type=Path, required=True)
parser.add_argument("--output-dir", type=Path, required=True)
parser.add_argument("--reference-source-dir", type=Path, required=True)
args = parser.parse_args()
F = args.source_dir.resolve()
OUT = args.output_dir.resolve()
OUT.mkdir(parents=True, exist_ok=False)
REFERENCE = args.reference_source_dir.resolve()
assert "gtdataloader" not in sys.modules
commit = "fd99eec3feac1248c22079c74e4ea744925c5234"
checks = json.loads((F / "eox-source-sha.json").read_text())
for rel, digest in checks.items():
    assert hashlib.sha256((REFERENCE / rel).read_bytes()).hexdigest() == digest
EPOCH = datetime(2000, 1, 1, tzinfo=timezone.utc)


def mjd(s):
    return (datetime.fromisoformat(s.replace("Z", "+00:00")) - EPOCH).total_seconds() / 86400


phase_inputs = [
    ("2016-01-01T00:00:00Z", 0.0, 0.0),
    ("2016-02-29T12:34:56Z", 3.25, 70.0),
    ("2016-06-21T00:00:00Z", 6.0, 140.0),
    ("2015-09-23T23:59:59Z", 12.0, 240.0),
    ("2020-12-31T23:59:59Z", 23.999, 120.0),
    ("2017-03-20T00:00:00Z", 18.0, 180.0),
]
manifest = {
    "generator": "pinned unmodified ESA-VirES parser + compiled C Fourier2D + original loaders/model/Sun/dipole SH",
    "commit": commit,
    "version": "0.15.1",
    "coefficient_atol_nt": 1e-10,
    "field_atol_nt": 0.01,
    "products": {},
    "source_file_count": len(checks),
    "phase_inputs": phase_inputs,
    "no_Loader_import": True,
}
for model, filename in [("difi6", "SW_TEST_MIO_SHA_2D_XXXX_0701.txt"), ("cm6-mio", "MIO_CM6.DBL")]:
    path = F / filename
    with path.open(encoding="ascii") as stream:
        d = parse_swarm_mio_file(stream)
    nm = d["nm"]
    idx = nm[:, 0] * (nm[:, 0] + 1) // 2 + abs(nm[:, 1])
    kind = (nm[:, 1] < 0).astype(int)
    a = {
        "nm": nm.astype("<i2"),
        "qs": d["qs"],
        "gh": d["gh"],
        "phase_cases": np.array(
            [[float(mjd2000_to_year_fraction(mjd(t))), mut, flux] for t, mut, flux in phase_inputs]
        ),
    }
    for component in ["primary", "induced"]:
        for region in ["below", "above"]:
            coeff, _ = (
                load_coeff_swarm_mio_internal(path)
                if component == "induced"
                else load_coeff_swarm_mio_external(path, above_ionosphere=region == "above")
            )
            a[component + "_" + region] = np.array(
                [
                    coeff(mjd(t), mut)[0][idx, kind] * (1 + d["wolf_ratio"] * flux)
                    for t, mut, flux in phase_inputs
                ]
            )
    coordinates = []
    times = []
    fluxes = []
    for date in ["2016-01-01T00:00:00Z", "2016-02-29T12:34:56Z", "2016-06-21T18:00:00Z"]:
        for flux in [70.0, 180.0]:
            for altitude in [0.0, 109.999, 110.001, 450.0]:
                for lat in [-50.0, 0.0, 50.0]:
                    for lon in [-120.0, 0.0, 120.0]:
                        coordinates.append([lat, lon, 6371.2 + altitude])
                        times.append(mjd(date))
                        fluxes.append(flux)
    a.update(coordinates=np.array(coordinates), mjd2000=np.array(times), f107=np.array(fluxes))
    a["season"] = mjd2000_to_year_fraction(a["mjd2000"])
    a["mut"] = mjd2000_to_magnetic_universal_time(a["mjd2000"], d["lat_NGP"], d["lon_NGP"])
    for component in ["primary", "induced"]:
        m = (
            load_model_swarm_mio_external(path)
            if component == "primary"
            else load_model_swarm_mio_internal(path)
        )
        a["field_" + component] = m.eval(a["mjd2000"], a["coordinates"], f107=a["f107"])
        assert np.all(np.isfinite(a["field_" + component]))
    out = OUT / (model + "-eox-reference.npz")
    assert not out.exists()
    np.savez_compressed(out, **a)
    manifest["products"][model] = {
        "raw_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "reference_file": out.name,
        "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
        "shapes": {k: list(v.shape) for k, v in a.items()},
        "field_points_per_component": len(coordinates),
        "field_vector_order": "EOX geocentric spherical north/east/radial (up); nT",
    }
    print("INDEPENDENT_MIO_CONTROLS", model, len(coordinates), flush=True)
assert "gtdataloader" not in sys.modules
(OUT / "reference-provenance.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

print("INDEPENDENT_FULL_MIO_REFERENCE_GENERATED", flush=True)
