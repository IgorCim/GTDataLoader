"""Independent controls: original GT script, only explicit parameter assignments altered."""

from pathlib import Path
import ast, hashlib, json, sys
from unittest.mock import patch
import numpy as np
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source-dir", type=Path, required=True)
parser.add_argument("--output-dir", type=Path, required=True)
args = parser.parse_args()
SOURCE = args.source_dir.resolve()
F = args.output_dir.resolve()
F.mkdir(parents=True, exist_ok=False)
source = SOURCE / "original-generator.py"
raw = source.read_bytes()
digest = hashlib.sha256(raw).hexdigest()
assert digest == "5b177d3a4023c76af3d8b61a95583913eb8357d78609ab14f873635ade80b8f0"
assert "gtdataloader" not in sys.modules
cases = [
    dict(seed=0, grid=16, box_size=1.0, l_min=0.125, l_max=1.0, spectral_index=5 / 3),
    dict(seed=7, grid=16, box_size=0.5, l_min=0.0625, l_max=0.5, spectral_index=5 / 3),
    dict(seed=123, grid=16, box_size=1.0, l_min=0.25, l_max=0.5, spectral_index=2.0),
    dict(seed=2**32 - 1, grid=8, box_size=2.0, l_min=0.5, l_max=2.0, spectral_index=1.0),
    dict(seed=0, grid=32, box_size=1.0, l_min=0.0625, l_max=0.5, spectral_index=3.0),
    dict(seed=0, grid=64, box_size=1.0, l_min=0.03125, l_max=1.0, spectral_index=5 / 3),
    dict(seed=42, grid=8, box_size=0.1, l_min=0.025, l_max=0.08, spectral_index=1.9),
]
manifest = dict(
    generator="pinned original GT script evaluated with AST parameter overrides only; no Loader import",
    upstream_commit="be4bf16f3e699f721b26ca0c59a29e7c793ede82",
    upstream_sha256=digest,
    numpy=np.__version__,
    cases=[],
)
for i, p in enumerate(cases, 1):
    tree = ast.parse(raw)
    mapped = dict(
        seed=p["seed"],
        n=p["grid"],
        boxSize=p["box_size"],
        lMin=p["l_min"],
        lMax=p["l_max"],
        sIndex=p["spectral_index"],
    )
    changed = {}
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in mapped
        ):
            key = node.targets[0].id
            changed[key] = changed.get(key, 0) + 1
            node.value = ast.copy_location(ast.Constant(mapped[key]), node.value)
    assert changed == {k: 1 for k in mapped}
    ast.fix_missing_locations(tree)
    captured = {}

    def save(filename, mdic, **kw):
        captured.update({k: np.asarray(v).copy() for k, v in mdic.items()})

    with patch("scipy.io.savemat", save):
        exec(compile(tree, "<bounded-original-GT-generator-reference>", "exec"), {})
    target = F / f"case-{i}.npz"
    assert not target.exists()
    np.savez_compressed(target, **captured)
    manifest["cases"].append(
        dict(
            case=i,
            parameters=p,
            filename=target.name,
            sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
            array_shape=list(captured["Gx"].shape),
        )
    )
    print("ORIGINAL_JF12_REFERENCE", i, p["grid"], p["seed"], flush=True)
assert "gtdataloader" not in sys.modules and source.read_bytes() == raw
(F / "reference-provenance.json").write_text(json.dumps(manifest, indent=2))
print("INDEPENDENT_ORIGINAL_JF12_CONTROLS_PASS", len(cases))
