from dataclasses import replace
from pathlib import Path
import json, hashlib
import numpy as np
import pytest
from gtdataloader import api
from gtdataloader.jf12_math import realize, statistics
from gtdataloader.converters.jf12 import convert_jf12
from gtdataloader.jf12_requests import normalize_jf12
from gtdataloader.validation.jf12 import validate_jf12_arrays
from gtdataloader.errors import RequestError, BundleError
from gtdataloader.jf12_profiles import ALGORITHM, FLOAT32_ATOL, DIVERGENCE_RTOL

F = Path(__file__).resolve().parents[1] / "reference/jf12"
CASES = json.loads((F / "reference-provenance.json").read_text())["cases"]


def request(**kw):
    p = dict(
        seed=0,
        grid=16,
        box_size=1.0,
        l_min=0.125,
        l_max=1.0,
        spectral_index=5 / 3,
        algorithm=ALGORITHM,
    )
    p.update(kw)
    return api.JF12Request(**p)


@pytest.fixture(scope="module", params=CASES, ids=lambda x: "reference-" + str(x["case"]))
def data(request):
    row = request.param
    r = api.JF12Request(**row["parameters"], algorithm=ALGORITHM)
    path = F / row["filename"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"]
    with np.load(path, allow_pickle=False) as z:
        ref = {k: z[k] for k in z.files}
    return r, ref, convert_jf12(realize(row["parameters"]), r)


def test_exact_original_generator_realization(data):
    r, ref, a = data
    for key in ["Gx", "Gy", "Gz"]:
        assert a[key].dtype == np.dtype("<f4") and a[key].shape == (r.grid,) * 3
        assert np.array_equal(a[key], ref[key])
    assert validate_jf12_arrays(a)["vector_rms"] == pytest.approx(1, abs=5e-7)


def test_independent_full_fft_physics(data):
    r, _, a = data
    n = r.grid
    fields = np.stack([a[k].astype(float) for k in ["Gx", "Gy", "Gz"]])
    assert np.sqrt(np.sum(fields * fields) / n**3) == pytest.approx(1.0, abs=5e-7)
    assert np.max(abs(fields.mean(axis=(1, 2, 3)))) < 2e-7
    # Check the real stored field, not the pre-irfft transverse vectors.
    ft = np.array([np.fft.fftn(v) for v in fields])
    wave = np.array(np.meshgrid(*([np.fft.fftfreq(n)] * 3), indexing="ij"))
    k2 = np.einsum("i...,i...->...", wave, wave)
    power = np.einsum("i...,i...->...", ft.conj(), ft).real
    relative = np.sqrt(np.sum(abs(np.einsum("i...,i...->...", wave, ft)) ** 2) / np.sum(k2 * power))
    assert relative < DIVERGENCE_RTOL
    radius = np.sqrt(k2)
    lo = r.box_size / r.grid / r.l_max
    hi = r.box_size / r.grid / r.l_min
    outside = (radius < lo - 1e-14) | (radius > hi + 1e-14)
    assert power[outside].sum() / power.sum() < 1e-12


@pytest.mark.parametrize(
    "key",
    [
        "seed",
        "grid",
        "box_size",
        "l_min",
        "l_max",
        "spectral_index",
        "numpy_version",
        "algorithm",
        "Gx",
        "Gy",
        "Gz",
    ],
)
def test_dtype_corruption_rejected(data, key):
    _, _, a = data
    b = dict(a)
    b[key] = a[key].astype(
        "f8" if a[key].dtype.kind in "iu" or a[key].dtype.itemsize == 4 else "f4"
    )
    with pytest.raises(BundleError):
        validate_jf12_arrays(b)


def test_rng_is_local_and_repeated_values_exact(data):
    r, _, a = data
    before = np.random.get_state()
    b = realize(
        dict(
            seed=r.seed,
            grid=r.grid,
            box_size=r.box_size,
            l_min=r.l_min,
            l_max=r.l_max,
            spectral_index=r.spectral_index,
        )
    )
    after = np.random.get_state()
    assert before[0] == after[0] and np.array_equal(before[1], after[1]) and before[2:] == after[2:]
    assert all(np.array_equal(a[k], b[k]) for k in ["Gx", "Gy", "Gz"])


@pytest.mark.parametrize("seed", [0, 1, 7, 2**32 - 1])
def test_box_scaling_keeps_dimensionless_grid(seed):
    p = dict(seed=seed, grid=8, box_size=1.0, l_min=0.25, l_max=1.0, spectral_index=5 / 3)
    a = realize(p)
    b = realize(dict(p, box_size=2.0, l_min=0.5, l_max=2.0))
    assert all(np.array_equal(a[k], b[k]) for k in a)


def test_statistics_have_correct_derivative_axes():
    n = 16
    signal = np.sqrt(2) * np.cos(2 * np.pi * np.arange(n) / n)
    g = np.broadcast_to(signal[:, None, None], (n, n, n)).astype("f4")
    zero = np.zeros_like(g)
    p = dict(grid=np.array(n), box_size=np.array(1.0), l_min=np.array(0.125), l_max=np.array(1.0))
    transverse = statistics(dict(p, Gx=zero, Gy=g, Gz=zero))
    longitudinal = statistics(dict(p, Gx=g, Gy=zero, Gz=zero))
    assert transverse["spectral_divergence_relative"] < 1e-14
    assert longitudinal["spectral_divergence_relative"] == pytest.approx(1.0, abs=1e-14)
    assert transverse["vector_rms"] == pytest.approx(1.0, abs=5e-7)


@pytest.mark.parametrize("index", [0.5, 5 / 3, 2.5])
def test_ensemble_mode_power_slope(index):
    n = 64
    q = np.array(np.meshgrid(*([np.fft.fftfreq(n) * n] * 3), indexing="ij"))
    radius = np.sqrt((q * q).sum(axis=0))
    shell = np.floor(radius).astype(int)
    mean_power = np.zeros((n, n, n))
    for seed in range(8):
        a = realize(
            dict(seed=seed, grid=n, box_size=1.0, l_min=2 / n, l_max=1.0, spectral_index=index)
        )
        mean_power += sum(abs(np.fft.fftn(a[k])) ** 2 for k in ["Gx", "Gy", "Gz"]) / 8
    xx = []
    yy = []
    for j in range(3, 21):
        selected = shell == j
        xx.append(np.mean(np.log(radius[selected])))
        yy.append(np.log(np.mean(mean_power[selected])))
    slope = float(np.polyfit(xx, yy, 1)[0])
    # Per-mode variance is k^(-(s+2)); shell-energy exponent is -s.
    assert abs(slope + (index + 2)) < 0.3, (index, slope)


@pytest.mark.parametrize(
    "key,value",
    [
        ("seed", -1),
        ("seed", 2**32),
        ("seed", True),
        ("seed", 0.0),
        ("seed", None),
        ("seed", 10**1000),
        ("grid", 0),
        ("grid", 3),
        ("grid", 7),
        ("grid", 17),
        ("grid", True),
        ("grid", 16.0),
        ("grid", 16384),
        ("grid", None),
        ("box_size", 0),
        ("box_size", -1),
        ("box_size", True),
        ("box_size", float("inf")),
        ("box_size", float("nan")),
        ("box_size", 10**1000),
        ("l_min", 0),
        ("l_min", 0.01),
        ("l_min", 1.1),
        ("l_min", None),
        ("l_min", float("nan")),
        ("l_max", 0),
        ("l_max", 0.1),
        ("l_max", 1.1),
        ("l_max", float("inf")),
        ("spectral_index", 0),
        ("spectral_index", 4),
        ("spectral_index", -1),
        ("spectral_index", None),
        ("spectral_index", True),
        ("spectral_index", 10**1000),
        ("algorithm", "latest"),
        ("algorithm", "default_rng"),
        ("algorithm", None),
        ("algorithm", []),
        ("max_memory_mib", 0),
        ("max_memory_mib", True),
        ("max_memory_mib", 16385),
        ("max_disk_mib", 0),
        ("max_disk_mib", float("inf")),
    ],
)
def test_invalid_request_before_output(tmp_path, key, value):
    r = replace(request(output_dir=tmp_path / "must-not-exist"), **{key: value})
    with pytest.raises(RequestError):
        api.generate(r)
    assert not (tmp_path / "must-not-exist").exists()


@pytest.mark.parametrize(
    "changes",
    [
        dict(grid=512, l_min=2 / 512),
        dict(grid=128, l_min=2 / 128),
        dict(max_memory_mib=1),
        dict(max_disk_mib=1),
    ],
)
def test_resource_refusal_before_rng_or_grid_allocation(tmp_path, monkeypatch, changes):
    def forbidden(*a, **k):
        raise AssertionError("RNG/grid allocation reached before budget refusal")

    r = replace(request(output_dir=tmp_path / "absent"), **changes)
    with monkeypatch.context() as patch:
        patch.setattr(np.random, "RandomState", forbidden)
        with pytest.raises(RequestError):
            api.generate(r)
    assert not (tmp_path / "absent").exists()


def test_large_plan_allocates_nothing_and_tells_truth(tmp_path, monkeypatch):
    def forbidden(*a, **k):
        raise AssertionError("Planning allocated an array/RNG")

    r = request(grid=512, l_min=2 / 512, output_dir=tmp_path / "absent")
    with monkeypatch.context() as patch:
        patch.setattr(np.random, "RandomState", forbidden)
        patch.setattr(np, "array", forbidden)
        patch.setattr(np, "zeros", forbidden)
        plan = api.estimate_jf12(r)
    assert not plan["generation_allowed"] and not plan["large_grid_512_verified"]
    assert plan["field_float32_bytes"] == 3 * 4 * 512**3 and len(plan["reasons"]) == 4
    assert not (tmp_path / "absent").exists()


def test_empty_discrete_band_has_explicit_error(tmp_path):
    with pytest.raises(RequestError, match="nonzero discrete modes"):
        api.generate(request(l_min=0.17, l_max=0.1700001, output_dir=tmp_path / "absent"))
    assert not (tmp_path / "absent").exists()
