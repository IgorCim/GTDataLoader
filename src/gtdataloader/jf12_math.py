"""Pinned GT stochastic math with local RandomState; no I/O or global RNG changes.

Derived from GTsimulation be4bf16... generate_jf12_turbulence.py (GPL-3.0-only).
Only explicit parameters and local RNG replace the script's global assignments.
"""

import numpy as np
from gtdataloader.errors import RequestError


def realize(p):
    seed = p["seed"]
    n = p["grid"]
    boxSize = p["box_size"]
    lMin = p["l_min"]
    lMax = p["l_max"]
    sIndex = p["spectral_index"]
    rng = np.random.RandomState(seed)
    dl = boxSize / n
    kMin = dl / lMax
    kMax = dl / lMin
    alpha = -(sIndex + 2)
    n2 = int(np.floor(n / 2)) + 1
    K = np.arange(n) / n - np.arange(n) // (n / 2)
    ek = np.array(np.meshgrid(K, K, K[:n2], indexing="ij"))
    k = np.linalg.norm(ek, axis=0)
    k[0, 0, 0] = 1.0e-8
    n0 = np.array([1.0, 1.0, 1.0]) / np.sqrt(3)
    e1 = np.cross(n0, ek, axisb=0, axisc=0)
    e2 = np.cross(ek, e1, axis=0)
    area = (ek[0] == ek[1]) & (ek[1] == ek[2])
    e1[0, area] = -1.0
    e1[1, area] = 1.0
    e1[2, area] = 0.0
    e2[0, area] = 1.0
    e2[1, area] = 1.0
    e2[2, area] = -2.0
    e1 = e1 / (np.linalg.norm(e1, axis=0) + 1.0e-8)
    e2 = e2 / (np.linalg.norm(e2, axis=0) + 1.0e-8)
    theta = rng.uniform(0.0, 2 * np.pi, ek[0].shape)
    phase = rng.uniform(0.0, 2 * np.pi, ek[0].shape)
    b = e1 * np.cos(theta[None, :]) + e2 * np.sin(theta[None, :])
    b = b * rng.randn(*theta.shape)[None, :] * k[None, :] ** (alpha / 2)
    Bk = b * np.exp(1.0j * phase)[None, :]
    Bk[:, k < kMin] = 0
    Bk[:, k > kMax] = 0
    Gx = np.fft.irfftn(Bk[0])
    Gy = np.fft.irfftn(Bk[1])
    Gz = np.fft.irfftn(Bk[2])
    rms = np.sqrt(np.sum(Gx**2 + Gy**2 + Gz**2) / n**3)
    if not np.isfinite(rms) or rms <= 0:
        raise RequestError("Requested JF12 band contains no nonzero discrete modes")
    return {
        key: np.asarray(value / rms, dtype="<f4")
        for key, value in [("Gx", Gx), ("Gy", Gy), ("Gz", Gz)]
    }


def statistics(a):
    n = int(a["grid"])
    g = np.stack([a[k].astype("f8") for k in ["Gx", "Gy", "Gz"]])
    rms = float(np.sqrt(np.mean((g * g).sum(axis=0))))
    means = g.mean(axis=(1, 2, 3))
    f = np.fft.fftn(g, axes=(1, 2, 3))
    k = np.array(
        np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n), np.fft.fftfreq(n), indexing="ij")
    )
    k2 = (k * k).sum(axis=0)
    energy = (abs(f) ** 2).sum(axis=0)
    weight = float(np.sum(k2 * energy))
    div = (
        float(np.sqrt(np.sum(abs((k * f).sum(axis=0)) ** 2) / weight))
        if weight > 0
        else float("inf")
    )
    kmag = np.sqrt(k2)
    low = float(a["box_size"]) / n / float(a["l_max"])
    high = float(a["box_size"]) / n / float(a["l_min"])
    # Small floating roundoff in grid cutoff comparisons has the same 1e-14 slack.
    mask = (kmag < low - 1e-14) | (kmag > high + 1e-14)
    return dict(
        vector_rms=rms,
        mean=means.tolist(),
        component_rms=np.sqrt(np.mean(g * g, axis=(1, 2, 3))).tolist(),
        spectral_divergence_relative=div,
        out_of_band_energy_fraction=(
            float(energy[mask].sum() / energy.sum()) if energy.sum() > 0 else float("inf")
        ),
        scope="periodic unit grid after float32 rounding; full FFT derivative, not finite differences or full Galactic envelope",
    )
