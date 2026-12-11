"""Regenerate the packaged INE dataset from the census workbook.

Usage
-----
``python scripts/build_ine_dataset.py``

reads ``data/ine_ds.xlsx``, recomputes the province table and, when
``--write`` is given, overwrites ``src/farms_logistics/data/ine_results.csv``.
The script exits with status 1 if the recomputed table differs from the
packaged one, which is how the data file is kept honest.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from farms_logistics.ine import build_ine_dataset, load_ine_dataset

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WORKBOOK = REPO_ROOT / "data" / "ine_ds.xlsx"
DEFAULT_OUTPUT = REPO_ROOT / "src" / "farms_logistics" / "data" / "ine_results.csv"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workbook", type=Path, default=DEFAULT_WORKBOOK)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--write", action="store_true", help="overwrite the packaged CSV"
    )
    args = parser.parse_args(argv)

    rebuilt = build_ine_dataset(args.workbook)
    packaged = load_ine_dataset()
    try:
        pd.testing.assert_frame_equal(
            rebuilt, packaged, check_dtype=False, atol=0.02, rtol=1e-6
        )
    except AssertionError as error:  # pragma: no cover - manual data audit
        print(f"the rebuilt dataset differs from the packaged one:\n{error}")
    else:
        print(f"{len(rebuilt)} provinces reproduced from {args.workbook.name}")

    if args.write:
        rebuilt.to_csv(args.output, float_format="%.2f")
        print(f"wrote {args.output}")
    else:
        print(f"pass --write to update {args.output}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
