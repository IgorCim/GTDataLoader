from copy import deepcopy
from pathlib import Path
import io
import numpy as np
import pytest
from gtdataloader import api
from gtdataloader.bundle_types import BundleFile
from gtdataloader.errors import BundleError, RequestError

F = Path(__file__).resolve().parents[1] / "reference/chaos"


@pytest.mark.parametrize("timeout", [True, 0, float("nan"), float("inf")])
def test_chaos_timeout_before_io(timeout, tmp_path):
    with pytest.raises(RequestError):
        api.fetch(api.CHAOSRequest("8.5", "core", timeout=timeout, output_dir=tmp_path / "out"))
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(
    "mutation", ["snapshot_value", "snapshot_time", "fit_note", "npz_object", "finite_overflow"]
)
def test_semantic_crosslinks_and_nonexecuting_npz(mutation, tmp_path):
    from gtdataloader.validation.gauss import load_arrays
    from gtdataloader.converters.igrf import npz_bytes

    base = api.fetch(
        api.CHAOSRequest(
            "8.5", "core", input_file=F / "CHAOS-8.5_core.shc", output_dir=tmp_path / "source"
        )
    )
    if mutation.startswith("snapshot"):
        base = api.export(base["bundle"], tmp_path / "snapshot", at="2020-01-01T12:00Z")
    root = Path(base["bundle"])
    m = api.inspect(root)["metadata"]
    meta = deepcopy(
        {k: v for k, v in m.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    replacement = {}
    marker = tmp_path / "EXECUTED"
    if mutation == "fit_note":
        meta["processing"][0]["max_snapshot_fit_error_nt"] = [0.1]
    elif mutation.startswith("snapshot"):
        a = load_arrays((root / "canonical/snapshot.npz").read_bytes())
        if mutation == "snapshot_value":
            a["coefficients"][0] += 0.001
        else:
            a["epoch_mjd"][...] += 1
        replacement["canonical/snapshot.npz"] = npz_bytes(a)
    elif mutation == "npz_object":

        class Hostile:
            def __reduce__(self):
                return (Path.write_text, (marker, "bad"))

        stream = io.BytesIO()
        np.savez(stream, b0_samples=np.array([Hostile()], dtype=object))
        replacement["canonical/chaos.npz"] = stream.getvalue()
    else:
        a = load_arrays((root / "canonical/chaos.npz").read_bytes())
        a["b0_samples"][...] = -1e308
        a["b0_spline_coefficients"][...] = 1e308
        replacement["canonical/chaos.npz"] = npz_bytes(a)
    declarations = [
        BundleFile(
            x["path"],
            replacement.get(x["path"], (root / x["path"]).read_bytes()),
            x["role"],
            x["schema"],
        )
        for x in m["files"]
    ]
    with pytest.raises(BundleError):
        api.create_bundle(tmp_path / "invalid", declarations, meta)
    assert not marker.exists() and not list((tmp_path / "invalid").glob("bundle-*"))
