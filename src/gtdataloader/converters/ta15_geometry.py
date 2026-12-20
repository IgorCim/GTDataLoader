"""GEOPACK-compatible GSE to GSW for the TA15-B comparison.

Solar ephemeris and basis construction are adapted from the accepted GT
companion geometry and GEOPACK by Sheng Tian (MIT), commit
ab7efdc824b6613036648e21c18ee2ea413cf080.
"""

# MIT License
#
# Copyright (c) 2018 Sheng Tian
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

from datetime import datetime

import numpy as np

from gtdataloader.converters.igrf import coefficients_at
from gtdataloader.errors import DriverDataError


GSW_VELOCITIES = {"as-provided": 0.0, "restore-aberration": 29.78}


def solar_basis(date):
    # date is naive UTC, as normalized by the Loader interval parser.
    d = (date - datetime(2000, 1, 1, 12)).total_seconds() / 86400
    obliquity = 0.4090877233749509 - 6.2831853e-9 * d
    anomaly = (6.2400582213628066 + 0.0172019699945780 * d) % (2 * np.pi)
    longitude = (
        4.8949329668507771
        + 0.0172027916955899 * d
        + 0.0334230551756914 * np.sin(anomaly)
        + 0.0003490658503989 * np.sin(2 * anomaly)
    )
    dec = np.arcsin(np.sin(obliquity) * np.sin(longitude))
    ra = np.arctan2(np.cos(obliquity) * np.sin(longitude), np.cos(longitude))
    x = np.array([np.cos(ra) * np.cos(dec), np.sin(ra) * np.cos(dec), np.sin(dec)])
    z = np.array([0.0, -np.sin(obliquity), np.cos(obliquity)])
    y = np.cross(z, x)
    gmst = (4.894961212735792 + 6.30038809898489 * d) % (2 * np.pi)
    c, s = np.cos(gmst), np.sin(gmst)
    geo = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    return geo, np.column_stack((x, y, z))


def gse_to_gsw(date, igrf, velocity_gse):
    """Return the orthogonal matrix and the dipole tilt in this same GSW frame."""
    geo, gse = solar_basis(date)
    g10, g11, h11 = coefficients_at(igrf, date)["coefficients"][:3]
    dipole_geo = -np.array([g11, h11, g10])
    norm = np.linalg.norm(dipole_geo)
    if norm == 0:
        raise DriverDataError("IGRF dipole is degenerate")
    dipole = geo @ (dipole_geo / norm)
    x = -(gse @ velocity_gse)
    x /= np.linalg.norm(x)
    y = np.cross(dipole, x)
    norm = np.linalg.norm(y)
    if norm <= 1e-12:
        raise DriverDataError("GSW axes are degenerate: flow parallel to dipole")
    y /= norm
    z = np.cross(x, y)
    matrix = np.column_stack((x, y, z)).T @ gse
    tilt = float(np.arcsin(np.clip(np.dot(dipole, x), -1.0, 1.0)))
    return matrix, tilt
