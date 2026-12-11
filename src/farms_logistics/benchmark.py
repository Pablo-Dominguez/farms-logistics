"""Parameter sweeps used in the thesis.

The computational study varies the fixed-cost orders ``f1 = floor(sqrt(P)) /
10**k1`` and ``f2`` over ``-4 ... 4`` (81 combinations) for several instance
sizes and slurry production ranges, and records the runtime, the MIP gap and the
number of open plants. :func:`to_grid` and :func:`save_grids` turn the long
result table into the wide tables used in the write-up (``Runtime_*.csv``,
``MIPGap_*.csv``, ``nopenp1_*.csv``, ``nopenp2_*.csv``).
"""

from __future__ import annotations

import itertools
from pathlib import Path
from typing import Callable, Iterable

import pandas as pd

from .instance import DEFAULT_SEED, Instance
from .model import build_model
from .model import solve as solve_model

#: Cost orders swept in the fixed-cost sensitivity analysis.
COST_ORDERS: tuple[int, ...] = tuple(range(-4, 5))

#: Slurry production ranges (tonnes per farm) used in the attribute study.
PRODUCTION_RANGES: tuple[tuple[int, int], ...] = (
    (100, 1_000),
    (1_000, 10_000),
    (10_000, 100_000),
    (100_000, 500_000),
)

#: Metric name used in the long table -> column name used in the wide tables.
GRID_METRICS = {
    "runtime_s": "Runtime",
    "mip_gap": "MIPGap",
    "open_drying": "nopenp1",
    "open_methane": "nopenp2",
}


def attribute_sweep(
    n: int,
    *,
    production_range: tuple[int, int] = (100, 10_000),
    cost_orders: Iterable[int] = COST_ORDERS,
    seed: int = DEFAULT_SEED,
    solver: str = "highs",
    time_limit: float | None = None,
    split_plants: bool = True,
    progress: Callable[[int, int, dict], None] | None = None,
) -> pd.DataFrame:
    """Solve every combination of drying and biomethane cost orders.

    Parameters
    ----------
    n:
        Number of farms of the instance.
    production_range:
        ``(prod_min, prod_max)`` slurry production per farm.
    cost_orders:
        Cost orders ``k`` to sweep; the sweep solves their Cartesian product.
    progress:
        Optional callback ``progress(done, total, row)``, handy in notebooks.

    Returns
    -------
    pandas.DataFrame
        One row per solved model with the instance parameters, the solver
        status, the objective, the runtime, the MIP gap and the number of open
        plants.
    """
    low, high = production_range
    combinations = list(itertools.product(cost_orders, cost_orders))
    rows: list[dict] = []
    for done, (order_1, order_2) in enumerate(combinations, start=1):
        instance = Instance(
            n,
            prod_min=low,
            prod_max=high,
            drying_cost_order=order_1,
            methane_cost_order=order_2,
            seed=seed,
        )
        model = build_model(instance, split_plants=split_plants)
        solution = solve_model(model, solver=solver, time_limit=time_limit)
        row = {
            "n": n,
            "seed": seed,
            "prod_min": low,
            "prod_max": high,
            "drying_cost_order": order_1,
            "methane_cost_order": order_2,
            "status": solution.status,
            "objective": solution.objective,
            "runtime_s": round(solution.runtime_s, 3),
            "mip_gap": solution.mip_gap,
            "open_drying": len(solution.open_drying),
            "open_methane": len(solution.open_methane),
            "setup_cost": solution.setup_cost,
            "transport_cost": solution.transport_cost,
            "solver": solution.solver,
        }
        rows.append(row)
        if progress is not None:
            progress(done, len(combinations), row)
    return pd.DataFrame(rows)


def to_grid(frame: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Pivot a sweep result into the wide table of the write-up.

    Parameters
    ----------
    frame:
        Output of :func:`attribute_sweep`.
    metric:
        One of ``runtime_s``, ``mip_gap``, ``open_drying`` or ``open_methane``.

    Returns
    -------
    pandas.DataFrame
        Drying cost orders as the index, biomethane cost orders as the columns.
    """
    if metric not in GRID_METRICS:
        raise ValueError(
            f"unknown metric {metric!r}; choose one of {sorted(GRID_METRICS)}"
        )
    return frame.pivot_table(
        index="drying_cost_order",
        columns="methane_cost_order",
        values=metric,
        aggfunc="first",
    )


def save_grids(
    frame: pd.DataFrame,
    directory: str | Path,
    *,
    stem: str | None = None,
    metrics: Iterable[str] = tuple(GRID_METRICS),
) -> list[Path]:
    """Write the wide tables (and the raw sweep) to ``directory``.

    File names follow the convention of the thesis artefacts, such as
    ``Runtime_100_1000.csv``; ``stem`` is prepended when given.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    low, high = int(frame["prod_min"].iloc[0]), int(frame["prod_max"].iloc[0])
    prefix = "" if stem is None else f"{stem}_"
    written = []
    for metric in metrics:
        path = directory / f"{prefix}{GRID_METRICS[metric]}_{low}_{high}.csv"
        to_grid(frame, metric).to_csv(path)
        written.append(path)
    raw = directory / f"{prefix}sweep_{low}_{high}.csv"
    frame.to_csv(raw, index=False)
    written.append(raw)
    return written
