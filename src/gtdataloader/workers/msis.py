"""Isolated pymsis worker source. Importing this module does not import pymsis."""

_WORKER = """
import sys, warnings, numpy as np, pymsis
from pymsis.utils import use_space_weather_file, get_f107_ap
from importlib.metadata import version
use_space_weather_file(sys.argv[1])
dates = np.arange(np.datetime64(sys.argv[2]), np.datetime64(sys.argv[3]), np.timedelta64(1, "h"))
with warnings.catch_warnings():
    warnings.simplefilter("error")
    f107, f107a, ap = get_f107_ap(dates, interpolate=False)
rows = np.empty(len(dates), dtype=[("date","datetime64[s]"),("f107","f8"),("f107a","f8"),("ap","f8",(7,))])
rows["date"], rows["f107"], rows["f107a"], rows["ap"] = dates, f107, f107a, ap
np.save(sys.argv[4], rows, allow_pickle=False)
print(version("pymsis"))
"""
