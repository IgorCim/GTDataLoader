"""Synthetic installation acceptance; no live fetch or GT model execution.

Only transport is replaced by known synthetic bytes. The installed package's
conversion, real pymsis worker, export and readers run unchanged. These generated
inputs are test fixtures and must not be used for scientific calculations.
"""

import argparse
import csv
from datetime import datetime, timedelta
import importlib.util
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from gtdataloader import api
from gtdataloader.compat import fetcher

HEADER = "DATE,BSRN,ND,KP1,KP2,KP3,KP4,KP5,KP6,KP7,KP8,KP_SUM,AP1,AP2,AP3,AP4,AP5,AP6,AP7,AP8,AP_AVG,CP,C9,ISN,F10.7_OBS,F10.7_ADJ,F10.7_DATA_TYPE,F10.7_OBS_CENTER81,F10.7_OBS_LAST81,F10.7_ADJ_CENTER81,F10.7_ADJ_LAST81".split(
    ","
)


def omni_fixture():
    fields = ["0"] * 57
    for index, value in {0: 2024, 1: 1, 2: 0, 38: 23, 28: 2.3, 40: -25, 15: 4, 16: -3}.items():
        fields[index] = str(value)
    return (" ".join(fields) + "\n").encode("ascii")


def ta15_fixture():
    return (
        "2023 1 0 30 -1 4 -2 -600 -20 -10 2 100000 -20 1 1 -0.4 1.8 0.6 0.3\n"
        "2023 1 0 35 -1 5 -3 -600 -20 -10 2 100000 -20 1 1 -0.4 2.0 0.6 0.4\n"
    ).encode("ascii")


def weather_fixture():
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=HEADER)
    writer.writeheader()
    for index in range(5):
        row = dict.fromkeys(HEADER, "0")
        row.update(DATE=str((datetime(2024, 9, 7) + timedelta(days=index)).date()))
        row.update(
            {
                "F10.7_OBS": str(100 + index),
                "F10.7_OBS_CENTER81": "110",
                "F10.7_DATA_TYPE": "OBS",
                "AP_AVG": str(index + 1),
            }
        )
        for slot in range(1, 9):
            row[f"AP{slot}"] = str(index * 8 + slot)
        writer.writerow(row)
    return stream.getvalue().encode("ascii")


def fixture_transport(url, *args, **kwargs):
    if url.endswith("omni2_2024.dat"):
        return omni_fixture()
    if url.endswith("2023_OMNI_5m_with_TA15_drivers.dat"):
        return ta15_fixture()
    if url in (fetcher.MSIS_URL, fetcher.MSIS_RECENT_URL):
        return weather_fixture()
    raise AssertionError("Unexpected synthetic source: " + url)


def generate_products(output, module=fetcher):
    output = Path(output).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=False)
    (output / "SYNTHETIC_TEST_DATA_ONLY.txt").write_text(
        "Synthetic test inputs. No live requests. Not for scientific use.\n", encoding="utf-8"
    )
    functions = api if module is fetcher else module
    results = {}
    with patch.object(module, "_download", fixture_transport):
        for model in ("89", "96"):
            results[model] = functions.download_tsyganenko_inputs(
                "2024-01-01", "2024-01-01T01:00", output / model, model=model
            )
        results["15B"] = functions.download_ta15_inputs(
            "2023-01-01T00:30", "2023-01-01T00:40", output / "15B"
        )
        results["nrlmsis"] = functions.download_atmosphere_inputs(
            "2024-09-10", "2024-09-10T01:00", output / "nrlmsis"
        )
    return results


def verify_products(results):
    rows89 = api.load_inputs(results["89"]["input_file"], "89")
    rows96 = api.load_inputs(results["96"]["input_file"], "96")
    rows15 = api.load_ta15_inputs(results["15B"]["input_file"])
    rowsmsis = api.load_atmosphere_inputs(results["nrlmsis"]["input_file"])
    np.testing.assert_array_equal(rows89["T89_input"], [3])
    np.testing.assert_array_equal(rows96["T96_input"], [[2.3, -25, 4, -3]])
    np.testing.assert_array_equal(rows15["T15B_input"], [[1.8, 4, -2, 0.3], [2, 5, -3, 0.4]])
    np.testing.assert_array_equal(rowsmsis["f107"], [102])
    np.testing.assert_array_equal(rowsmsis["f107a"], [110])
    np.testing.assert_array_equal(rowsmsis["ap"], [[4, 25, 24, 23, 22, 17.5, 9.5]])
    return {"89": len(rows89), "96": len(rows96), "15B": len(rows15), "nrlmsis": len(rowsmsis)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    results = generate_products(args.output)
    rows = verify_products(results)
    report = {
        "mode": "synthetic_fixture",
        "passed": True,
        "rows": rows,
        "products": results,
        "package_file": fetcher.__file__,
        "python": sys.version,
        "GT_installed": importlib.util.find_spec("gtsimulation") is not None,
        "pymsis_imported_in_parent": "pymsis" in sys.modules,
        "legacy_manifest_note": "Legacy source_mode fields are preserved. No external download was made; all inputs are synthetic.",
    }
    (args.output / "acceptance.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if report["GT_installed"] or report["pymsis_imported_in_parent"]:
        raise AssertionError(
            "Standalone install must not depend on GT or import pymsis in the parent"
        )
    print("FOUR_PRODUCTS PASS: T89=1; T96=1; T15B=2; NRLMSIS=1; mode=synthetic_fixture")
    print("REPORT", str((args.output / "acceptance.json").resolve()))


if __name__ == "__main__":
    main()
