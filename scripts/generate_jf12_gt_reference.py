"""Original GT public JF12 constructor on independent original-generator cubes."""

from pathlib import Path
import hashlib, importlib.metadata, json, os, sys
import numpy as np
import scipy.io
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source-dir", type=Path, required=True)
parser.add_argument("--output-dir", type=Path, required=True)
parser.add_argument("--gt-source-dir", type=Path, required=True)
args = parser.parse_args()
F = args.source_dir.resolve()
OUTPUT = args.output_dir.resolve()
OUTPUT.mkdir(parents=True, exist_ok=False)
OUT = OUTPUT / "work"
OUT.mkdir(exist_ok=False)
os.environ["NUMBA_CACHE_DIR"] = str(OUT / "numba-cache")
from gtsimulation.magnetic_field.galaxy import JF12mod
import gtsimulation.magnetic_field.galaxy._jf12 as module

assert importlib.metadata.version("gtsimulation") == "0.4.1" and "gtdataloader" not in sys.modules
original = args.gt_source_dir.resolve() / "src/gtsimulation/magnetic_field/galaxy/_jf12.py"
assert Path(module.__file__).read_bytes() == original.read_bytes()
module_sha = hashlib.sha256(original.read_bytes()).hexdigest()
coords = np.array(
    [
        [-8.5, 0, 0],
        [-8.51, 0.03, 0.02],
        [-4.2, 1.1, 0.5],
        [1.5, -2.3, -0.7],
        [0, 0, 0],
        [0.001, -0.001, 0.001],
        [0.5, 0.5, 0.5],
        [1, 1, 1],
        [-1, -1, -1],
        [0.999999, 0.000001, -0.000001],
        [19.5, 0, 1],
        [21, 0, 0],
        [0, 0, 21],
    ],
    dtype="f8",
)
regular = JF12mod(use_turb=False)
regular_fields = np.array([regular.calc_field(*p) for p in coords])
assert np.all(np.isfinite(regular_fields))
manifest = json.loads((F / "reference-provenance.json").read_text())
report = dict(
    passed=False,
    GT_version="0.4.1",
    GT_module_sha256=module_sha,
    scope="public original JF12mod; original GT-generated controls, not Loader; validates compatibility of chosen realization, not a new Galactic field model",
    products=[],
)
for row in manifest["cases"]:
    with np.load(F / row["filename"], allow_pickle=False) as z:
        data = {k: z[k] for k in z.files}
    mat = OUT / f"original-case-{row['case']}.mat"
    scipy.io.savemat(mat, data)
    model = JF12mod(turbulence_file=mat)
    assert model.turbulence_file == mat.resolve()
    fields = np.array([model.calc_field(*p) for p in coords])
    assert np.all(np.isfinite(fields))
    target = OUTPUT / f"case-{row['case']}-gt-fields.npz"
    assert not target.exists()
    np.savez_compressed(
        target, coordinates_kpc=coords, fields_nt=fields, regular_fields_nt=regular_fields
    )
    report["products"].append(
        dict(
            case=row["case"],
            filename=target.name,
            sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
            points=len(coords),
        )
    )
    print("ORIGINAL_GT_JF12_REFERENCE", row["case"], len(coords), flush=True)
assert (
    hashlib.sha256(original.read_bytes()).hexdigest() == module_sha
    and "gtdataloader" not in sys.modules
)
report["passed"] = True
(OUTPUT / "gt-reference-provenance.json").write_text(json.dumps(report, indent=2))
print("INDEPENDENT_PUBLIC_GT_JF12_CONTROLS_PASS")
