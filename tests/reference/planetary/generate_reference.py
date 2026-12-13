"""Independent SHTOOLS/PSH/PlanetMag/publication controls; no Loader or GT import.

Inputs are pinned in source-identities.json. The full raw source and the fixed
GT/resolved degree range are evaluated separately. Reproduction needs the
research checkouts and isolated reference-requirements.txt, not production deps.
"""

import argparse
import gzip
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pyshtools

assert "gtdataloader" not in sys.modules and "gtsimulation" not in sys.modules
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--input", type=Path, required=True)
parser.add_argument("--research", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
F, research, out = args.input, args.research, args.output
out.mkdir(parents=True, exist_ok=False)
identities = json.loads((F / "source-identities.json").read_text(encoding="utf-8"))
profiles = identities["profiles"]
TOL_COEFFICIENT, TOL_FIELD = 1e-9, 0.01
assert identities["coefficient_atol_nt"] == TOL_COEFFICIENT
assert identities["field_atol_nt"] == TOL_FIELD


def vector(array, nmax):
    return np.array(
        [
            array[k, n, m]
            for n in range(1, nmax + 1)
            for m in range(n + 1)
            for k in range(1 if m == 0 else 2)
        ]
    )


def archived(name):
    lines = [
        s
        for s in (F / (name + "_gt_control.txt")).read_text().splitlines()
        if s.strip() and not s.startswith("#")
    ]
    return np.array([float(s.split()[-1]) for s in lines[1:]])


def primary(p, body):
    degree = p["source_degree"]
    array = np.zeros((2, degree + 1, degree + 1))
    if p["format"] == "pds-mod":
        for row in body.decode("ascii").splitlines()[1:]:
            prefix, suffix = row.split(")")
            value = float(prefix.split("(")[0].split()[1])
            suffix = suffix.lstrip()
            if suffix[0].islower():
                array[0 if suffix[0] == "g" else 1, int(suffix[1:3]), int(suffix[3:5])] = value
    elif p["format"] == "langlais-gzip":
        for line in gzip.decompress(body).decode("ascii").splitlines()[4:]:
            row = line.split()
            n, m = int(row[0]), int(row[1])
            array[0, n, m] = float(row[2])
            if m:
                array[1, n, m] = float(row[3])
    else:
        for row in body.decode("utf-8").splitlines():
            tokens = row.split()
            if not tokens or tokens[0].startswith("#") or len(tokens) == 1:
                continue
            if len(tokens) == 4:
                tokens = tokens[1:]
            n, m = int(tokens[0]), int(tokens[1])
            array[int(m < 0), n, abs(m)] = float(tokens[2])
    return array


repos = {
    "PSH": "cf7e712e39a45a14905d13d21978043026089a4e",
    "PlanetMag": "2cb646216bba0dc4788c65167563acbda636d815",
}
for name, commit in repos.items():
    assert (
        subprocess.check_output(
            ["git", "-C", str(research / name), "rev-parse", "HEAD"], text=True
        ).strip()
        == commit
    )
report = dict(
    coefficient_atol_nt=TOL_COEFFICIENT,
    field_atol_nt=TOL_FIELD,
    reference_backend="pyshtools SHMagCoeffs; schmidt, csphase=1, nT, radii in metres",
    pyshtools_version=pyshtools.__version__,
    numpy_version=np.__version__,
    research_commits=repos,
    products=[],
)
for code, p in profiles.items():
    raw = (F / p["filename"]).read_bytes()
    assert len(raw) == p["size"] and hashlib.sha256(raw).hexdigest() == p["sha256"]
    a = primary(p, raw)
    full = vector(a, p["source_degree"])
    selected = vector(a, p["gt_degree"])
    original = archived(p["name"])
    assert np.max(abs(full - original)) <= TOL_COEFFICIENT, p["model"]
    methods = ["independent direct raw parser", "unchanged GT text numeric control"]
    if p["model"] in {"cassini11", "q3", "o8"}:
        base = research / "PlanetMag/modelCoeffs"
        nmax = p["source_degree"]
        for kind in ["g", "h"]:
            target = a[0 if kind == "g" else 1, 1:, :]
            if p["model"] == "cassini11" and kind == "h":
                assert np.all(target == 0)
                continue
            table = np.loadtxt(
                base / f"coeffs{p['body']}{p['name']}{kind}.csv", skiprows=2, delimiter=","
            )
            assert np.max(abs(target - table[:nmax, : nmax + 1] * 1e5)) <= TOL_COEFFICIENT
        methods.append("PlanetMag publication coefficient tables, Gauss to nT x100000")
    if p["model"] == "cassini11plus":
        expected = [
            21141,
            1583,
            2262,
            95,
            10.3,
            17.4,
            -68.8,
            -15.5,
            -24.2,
            9,
            11.3,
            -2.8,
            -2.4,
            -0.8,
        ]
        assert np.array_equal(a[0, 1:, 0], expected)
        assert np.count_nonzero(a) == 14
        methods.append("Cao 2020 Table 5; Moore 2021 Table A1; axisymmetric")
    if p["model"] == "mbf_a_n":
        assert np.array_equal(
            selected,
            [-215.8, 0.2, 2.7, -57, 1, -1.4, -7, -3.3, -36.7, 2.9, 0.8, 9.2, 2.6, -2.5, 0.1],
        )
        methods.append("Wardinski 2019 Table 2 MBF_a-n internal column; external terms excluded")
    if p["model"] == "magmodel4":
        assert np.array_equal(selected, [-725.6, 35.7, 6.9, 3.8, 31.9, 13.5, -9.8, -5.4])
        methods.append(
            "Jia 2025 publisher HTML Table 2 MagModel4; h22=-5.4; PDF extraction not an oracle"
        )
    r, th, ph = np.meshgrid(
        [1.0, 1.25, 2.0],
        [0.0, 0.01, 37.0, 90.0, 142.0, 179.99, 180.0],
        [0.0, 75.0, 180.0, 315.0],
        indexing="ij",
    )
    coords = np.c_[r.ravel() * p["reference_radius_km"], th.ravel(), ph.ravel()]
    model = pyshtools.SHMagCoeffs.from_array(
        a, r0=p["reference_radius_km"] * 1000, normalization="schmidt", csphase=1, units="nT"
    )
    polar = (coords[:, 1] == 0) | (coords[:, 1] == 180)

    def evaluate(nmax):
        values = np.empty((len(coords), 3))
        values[~polar] = model.expand(
            r=coords[~polar, 0] * 1000,
            colat=coords[~polar, 1],
            lon=coords[~polar, 2],
            lmax_calc=nmax,
        )
        for i in np.flatnonzero(polar):
            rr, theta, phi = coords[i]
            phi = np.deg2rad(phi)
            north = theta == 0
            br = bt = bp = 0.0
            for n in range(1, nmax + 1):
                power = (p["reference_radius_km"] / rr) ** (n + 2)
                f = np.sqrt(n * (n + 1) / 2)
                q = a[0, n, 1] * np.cos(phi) + a[1, n, 1] * np.sin(phi)
                s = a[0, n, 1] * np.sin(phi) - a[1, n, 1] * np.cos(phi)
                br += (n + 1) * power * a[0, n, 0] * (1 if north else (-1) ** n)
                bt -= power * f * q * (1 if north else (-1) ** n)
                bp += power * f * s * (1 if north else (-1) ** (n + 1))
            values[i] = [br, bt, bp]
        return values

    fields = evaluate(p["gt_degree"])
    full_fields = evaluate(p["source_degree"])
    assert np.all(np.isfinite(fields)) and np.all(np.isfinite(full_fields))
    psh_error = None
    if p["model"] in {"jrm09", "jrm33"}:
        fn = f"jovian_{p['model']}_order{p['gt_degree']}_internal_rtp"
        spec = importlib.util.spec_from_file_location(
            fn, research / "PSH/Jupiter/Python" / (fn + ".py")
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        mask = np.ones(len(coords), dtype=bool)
        other = getattr(module, fn)(
            coords[mask, 0] / p["reference_radius_km"],
            np.deg2rad(coords[mask, 1]),
            np.deg2rad(coords[mask, 2]),
        )
        psh_error = float(np.max(abs(fields[mask] - other)))
        assert psh_error <= TOL_FIELD, psh_error
        methods.append(
            "PSH standalone independently coded Jupiter evaluator, including analytic polar limits"
        )
    methods.append(
        "exact north/south analytic limits: Pn0=(+/-1)^n, Pn1/sin(theta)=parity*sqrt(n(n+1)/2)"
    )
    path = out / f"profile-{code}.npz"
    np.savez_compressed(
        path,
        source_coefficients=full,
        coefficients=selected,
        coordinates=coords,
        fields=fields,
        full_fields=full_fields,
        compared_components=np.ones((len(coords), 3), dtype=bool),
    )
    report["products"].append(
        dict(
            profile=int(code),
            model=p["model"],
            methods=methods,
            source_degree=p["source_degree"],
            gt_degree=p["gt_degree"],
            points=len(coords),
            polar_tangential_convention="all components checked against explicit analytic limits; SHTOOLS never called at poles",
            psh_max_error_nt=psh_error,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        )
    )
    print("REFERENCE", p["model"], len(full), len(selected), "PSH", psh_error, flush=True)
(out / "reference.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print("NINE_INDEPENDENT_PLANETARY_CONTROLS PASS", flush=True)
