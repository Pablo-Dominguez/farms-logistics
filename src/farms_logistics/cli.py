"""Command line entry point for the fixed-cost sweeps.

Example
-------
``farms-logistics-benchmark --n 50 --prod-min 100 --prod-max 1000``

writes the wide tables (runtime, MIP gap, open plants) and the raw sweep to
``out/attributes/instance_size50``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .benchmark import COST_ORDERS, PRODUCTION_RANGES, attribute_sweep, save_grids
from .instance import DEFAULT_SEED
from .model import SOLVERS


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="farms-logistics-benchmark",
        description="Sweep the fixed-cost orders of the farms-logistics model.",
    )
    parser.add_argument("--n", type=int, default=50, help="number of farms (default: 50)")
    parser.add_argument(
        "--prod-min", type=int, default=100, help="minimum slurry per farm (default: 100)"
    )
    parser.add_argument(
        "--prod-max",
        type=int,
        default=1_000,
        help="maximum slurry per farm (default: 1000)",
    )
    parser.add_argument(
        "--orders",
        type=int,
        nargs=2,
        default=[COST_ORDERS[0], COST_ORDERS[-1]],
        metavar=("MIN", "MAX"),
        help="inclusive range of cost orders (default: -4 4)",
    )
    parser.add_argument(
        "--seed", type=int, default=DEFAULT_SEED, help=f"instance seed (default: {DEFAULT_SEED})"
    )
    parser.add_argument(
        "--solver",
        choices=sorted(SOLVERS),
        default="highs",
        help="solver to use (default: highs)",
    )
    parser.add_argument(
        "--time-limit",
        type=float,
        default=None,
        help="time limit per model in seconds (default: none)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="output directory (default: out/attributes/instance_size<N>)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    orders = range(args.orders[0], args.orders[1] + 1)
    production_range = (args.prod_min, args.prod_max)
    if production_range not in PRODUCTION_RANGES:
        print(f"note: {production_range} is not one of the ranges of the thesis study")

    def progress(done: int, total: int, row: dict) -> None:
        objective = row["objective"]
        shown = "n/a" if objective is None else f"{objective:,.0f}"
        print(
            f"[{done:>3}/{total}] f1=1e{row['drying_cost_order']} "
            f"f2=1e{row['methane_cost_order']} status={row['status']:<12} "
            f"objective={shown:>16} runtime={row['runtime_s']:>8.2f}s"
        )

    frame = attribute_sweep(
        args.n,
        production_range=production_range,
        cost_orders=orders,
        seed=args.seed,
        solver=args.solver,
        time_limit=args.time_limit,
        progress=progress,
    )
    output = args.output or Path("out") / "attributes" / f"instance_size{args.n}"
    written = save_grids(frame, output)
    print(f"\nsaved {len(written)} files in {output}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
