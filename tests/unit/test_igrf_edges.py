"""Additional independent boundary and untrusted-object envelope checks."""

from copy import deepcopy
import io
from pathlib import Path
import numpy as np
import pytest
from gtdataloader import api
from gtdataloader.bundle_types import BundleFile
from gtdataloader.errors import BundleError, DriverDataError, RequestError

FIXTURES = Path(__file__).resolve().parents[1] / "reference/igrf"


@pytest.mark.parametrize("timeout", [True, 0, -1, float("nan"), float("inf")])
def test_igrf_timeout_before_any_output(tmp_path, timeout):
    with pytest.raises(RequestError):
        api.fetch(api.IGRFRequest(14, output_dir=tmp_path / "out", timeout=timeout))
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("mutation", ["epoch", "coefficient", "utc_after_endpoint"])
def test_snapshot_crosslinks_after_hashes_are_recreated(tmp_path, mutation):
    base = api.fetch(
        api.IGRFRequest(14, output_dir=tmp_path / "out", input_file=FIXTURES / "igrf14coeffs.txt")
    )
    snapshot = api.export(base["bundle"], tmp_path / "snapshots", at="2030-01-01T00:00Z")
    root = Path(snapshot["bundle"])
    m = api.inspect(root)["metadata"]
    metadata = deepcopy(
        {k: v for k, v in m.items() if k not in {"schema", "id", "created_at", "files"}}
    )
    replacements = {}
    if mutation == "utc_after_endpoint":
        metadata["processing"][-1]["at_utc"] = "2030-01-01T00:00:00.000001Z"
    else:
        from gtdataloader.validation.gauss import load_arrays
        from gtdataloader.converters.igrf import npz_bytes

        a = load_arrays((root / "canonical/snapshot.npz").read_bytes())
        if mutation == "epoch":
            a["epoch"][...] = 2029.0
        else:
            a["coefficients"][0] += 0.01
        replacements["canonical/snapshot.npz"] = npz_bytes(a)
    declarations = [
        BundleFile(
            x["path"],
            replacements.get(x["path"], (root / x["path"]).read_bytes()),
            x["role"],
            x["schema"],
        )
        for x in m["files"]
    ]
    with pytest.raises(BundleError):
        api.create_bundle(tmp_path / "invalid", declarations, metadata)
    assert not list((tmp_path / "invalid").glob("bundle-*"))


def test_snapshot_distinguishes_utc_instants_below_decimal_year_resolution(tmp_path):
    base = api.fetch(
        api.IGRFRequest(14, output_dir=tmp_path / "out", input_file=FIXTURES / "igrf14coeffs.txt")
    )
    snapshot = api.export(base["bundle"], tmp_path / "snapshots", at="2026-01-01T00:00:00.000001Z")
    assert (
        api.select_coefficients(snapshot["bundle"], "2026-01-01T03:00:00.000001+03:00")["at_utc"]
        == "2026-01-01T00:00:00.000001Z"
    )
    with pytest.raises(DriverDataError, match="Snapshot"):
        api.select_coefficients(snapshot["bundle"], "2026-01-01T00:00:00.000002Z")


def test_igrf_npz_object_member_refused_without_execution(tmp_path):
    base = api.fetch(
        api.IGRFRequest(14, output_dir=tmp_path / "out", input_file=FIXTURES / "igrf14coeffs.txt")
    )
    m = api.inspect(base["bundle"])["metadata"]
    root = Path(base["bundle"])
    metadata = {k: v for k, v in m.items() if k not in {"schema", "id", "created_at", "files"}}
    marker = tmp_path / "EXECUTED"

    class Hostile:
        def __reduce__(self):
            return (Path.write_text, (marker, "bad"))

    stream = io.BytesIO()
    np.savez(stream, coefficients=np.array([Hostile()], dtype=object))
    files = [
        BundleFile(
            x["path"],
            (
                stream.getvalue()
                if x["path"] == "canonical/igrf.npz"
                else (root / x["path"]).read_bytes()
            ),
            x["role"],
            x["schema"],
        )
        for x in m["files"]
    ]
    with pytest.raises(BundleError):
        api.create_bundle(tmp_path / "invalid", files, metadata)
    assert not marker.exists()
