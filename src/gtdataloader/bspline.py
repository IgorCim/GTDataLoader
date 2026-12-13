"""Cox-de Boor basis and evaluation; NumPy only, no implicit extrapolation."""

import numpy as np
from gtdataloader.errors import DriverDataError


def basis_matrix(knots, order, times):
    if type(order) is not int or not 1 <= order <= 6:
        raise DriverDataError("B-spline order must be 1..6")
    t = np.asarray(knots, dtype="<f8")
    x = np.asarray(times, dtype="<f8")
    if (
        t.ndim != 1
        or x.ndim != 1
        or len(t) < 2 * order
        or not np.all(np.isfinite(t))
        or not np.all(np.isfinite(x))
        or np.any(np.diff(t) < 0)
    ):
        raise DriverDataError("Invalid B-spline knots or evaluation axis")
    if np.any(x < t[order - 1]) or np.any(x > t[-order]):
        raise DriverDataError("B-spline evaluation outside closed validity")
    work = ((x[:, None] >= t[:-1]) & (x[:, None] < t[1:])).astype("<f8")
    for degree in range(1, order):
        count = len(t) - degree - 1
        left = t[degree : degree + count] - t[:count]
        right = t[degree + 1 : degree + 1 + count] - t[1 : 1 + count]
        a = np.divide(x[:, None] - t[:count], left, out=np.zeros((len(x), count)), where=left != 0)
        b = np.divide(
            t[degree + 1 : degree + 1 + count] - x[:, None],
            right,
            out=np.zeros((len(x), count)),
            where=right != 0,
        )
        work = a * work[:, :count] + b * work[:, 1 : count + 1]
    endpoint = x == t[-order]
    work[endpoint] = 0.0
    work[endpoint, -1] = 1.0
    return work


def evaluate_spline(knots, coefficients, order, times):
    matrix = basis_matrix(knots, order, times)
    c = np.asarray(coefficients, dtype="<f8")
    if c.ndim != 2 or c.shape[0] != matrix.shape[1] or not np.all(np.isfinite(c)):
        raise DriverDataError("B-spline coefficient dimensions/values mismatch")
    return matrix @ c
