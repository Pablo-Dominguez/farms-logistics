"""Province-level instances built from the Spanish farm census (INE).

The census sheet used here is the INE table *"Explotaciones ganaderas por
especie y provincia"*: one block of ten rows per province (the province total
followed by nine livestock-unit size strata) and, for every animal category,
three adjacent columns holding the number of farms, the number of heads and the
livestock units.

Manure production per head and year comes from Table 3 of the spatial analysis
in the thesis: 7.3 t for bovine, 0.5 t for sheep, 0.5 t for goat and 1.6 t for
pig, which converts heads into tonnes of slurry per province and year.
"""

from __future__ import annotations

import math
import random
from importlib.resources import files
from pathlib import Path
from typing import Sequence

import numpy as np
import pandas as pd

from .instance import DEFAULT_SEED, Instance

#: Worksheet holding the census table.
SHEET_NAME = "tabla-0"

#: Census column of the four animal categories that are taken into account.
ANIMAL_COLUMNS = {
    "bovinos": "1 Bovinos",
    "ovinos": "2 Ovinos",
    "caprinos": "3 Caprinos",
    "porcinos": "4 Porcinos",
}

#: Manure yield in tonnes per head and year (Table 3 of the spatial analysis).
MANURE_T_PER_HEAD_YEAR = {
    "bovinos": 7.3,
    "ovinos": 0.5,
    "caprinos": 0.5,
    "porcinos": 1.6,
}

#: Provinces covered by the study, with their area in km2.
PROVINCE_AREAS_KM2 = {
    "01 Andalucía": 87599.0,
    "04 Almería": 8774.0,
    "11 Cádiz": 7435.85,
    "14 Córdoba": 13771.0,
    "18 Granada": 12531.0,
    "21 Huelva": 10128.0,
    "23 Jaén": 13496.0,
    "29 Málaga": 7308.0,
    "41 Sevilla": 14036.0,
    "09 Cataluña": 32106.5,
    "08 Barcelona": 7726.0,
    "17 Girona": 5910.0,
    "25 Lleida": 12172.0,
    "43 Tarragona": 6303.0,
}

#: Minimum fraction of the mean used when the normal distribution is asked for,
#: to avoid negative or zero farm sizes (the per-province standard deviation of
#: the strata is larger than their mean).
NORMAL_ABSOLUTE_FLOOR = 0.05


def _columns_for(frame: pd.DataFrame, animal: str) -> tuple[int, int, int]:
    """Positions of the (farms, heads, livestock units) columns of ``animal``."""
    column = frame.columns.get_loc(ANIMAL_COLUMNS[animal])
    if isinstance(column, slice):  # pragma: no cover - duplicated headers
        raise ValueError(f"ambiguous column header {ANIMAL_COLUMNS[animal]!r}")
    return column, column + 2, column + 4


def build_ine_dataset(
    workbook: str | Path,
    *,
    provinces: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Aggregate the raw INE workbook into one row per province.

    Parameters
    ----------
    workbook:
        Path of the ``ine_ds.xlsx`` download.
    provinces:
        Provinces to keep; defaults to :data:`PROVINCE_AREAS_KM2`.

    Returns
    -------
    pandas.DataFrame
        Indexed by province name with the columns ``n_min``, ``n_agg``,
        ``ugt_total``, ``head_yield``, ``yield_mean``, ``yield_std`` and
        ``area``:

        ``n_min``
            Smallest number of farms among the four animal categories.
        ``n_agg``
            Total number of farms of the four animal categories.
        ``ugt_total``
            Livestock units, summed over the four categories.
        ``head_yield``
            Slurry production in tonnes per year, ``sum(heads * manure yield)``.
        ``yield_mean``, ``yield_std``
            Mean and standard deviation of the slurry production of the size
            strata (used to spread the province total over the farms).
        ``area``
            Province area in km2.
    """
    frame = pd.read_excel(
        workbook, sheet_name=SHEET_NAME, skiprows=6, skipfooter=10, index_col=0
    )
    provinces = list(PROVINCE_AREAS_KM2 if provinces is None else provinces)

    records = []
    for province in provinces:
        if province not in frame.index:
            raise ValueError(f"province {province!r} is not in the workbook")
        start = int(frame.index.get_loc(province))
        # Row start + 1 is the province total, start + 2 ... start + 9 are the
        # strata up to 499.99 livestock units.
        block = frame.iloc[start + 1 : start + 10]

        farms, heads, units = {}, {}, {}
        for animal in ANIMAL_COLUMNS:
            farms_column, heads_column, units_column = _columns_for(frame, animal)
            farms[animal] = float(block.iloc[0, farms_column])
            heads[animal] = block.iloc[:, heads_column].astype(float)
            units[animal] = float(block.iloc[0, units_column])

        totals = sum(
            heads[animal] * MANURE_T_PER_HEAD_YEAR[animal] for animal in ANIMAL_COLUMNS
        )
        records.append(
            {
                "province": province,
                "n_min": int(min(farms.values())),
                "n_agg": int(sum(farms.values())),
                "ugt_total": sum(units.values()),
                "head_yield": float(totals.iloc[0]),
                "yield_mean": float(totals.iloc[1:].mean()),
                "yield_std": float(totals.iloc[1:].std()),
                "area": PROVINCE_AREAS_KM2[province],
            }
        )

    dataset = pd.DataFrame.from_records(records).set_index("province")
    return dataset.round(2)


def load_ine_dataset(path: str | Path | None = None) -> pd.DataFrame:
    """Load the aggregated dataset shipped with the package.

    Parameters
    ----------
    path:
        Optional CSV file (indexed by province) overriding the packaged copy.
    """
    if path is None:
        resource = files("farms_logistics").joinpath("data", "ine_results.csv")
        with resource.open("r", encoding="utf-8") as handle:
            return pd.read_csv(handle, index_col=0)
    return pd.read_csv(path, index_col=0)


def available_provinces(dataset: pd.DataFrame | None = None) -> list[str]:
    """Province names present in the dataset."""
    dataset = load_ine_dataset() if dataset is None else dataset
    return list(dataset.index)


def _farm_weights(
    count: int,
    distribution: str,
    rng: random.Random,
    *,
    mean: float,
    std: float,
) -> np.ndarray:
    """Draw ``count`` positive weights that add up to one."""
    distribution = str(distribution).lower()
    if distribution == "uniform":
        weights = np.array([rng.uniform(0, 1) for _ in range(count)])
    elif distribution == "exponential":
        weights = np.array([rng.expovariate(1.0) for _ in range(count)])
    elif distribution == "normal":
        if std <= 0:
            raise ValueError("the normal distribution needs a positive yield_std")
        weights = np.array([rng.normalvariate(mean, std) for _ in range(count)])
        weights = np.clip(weights, NORMAL_ABSOLUTE_FLOOR * mean, None)
    else:
        raise ValueError(
            f"unknown distribution {distribution!r}; "
            "choose 'uniform', 'exponential' or 'normal'"
        )
    return weights / weights.sum()


def province_instance(
    province: str,
    *,
    n: int | None = None,
    dataset: pd.DataFrame | None = None,
    distribution: str = "uniform",
    drying_cost_order: int = 1,
    methane_cost_order: int = 1,
    seed: int = DEFAULT_SEED,
) -> Instance:
    """Build an instance for ``province`` from the census data.

    The ``n`` farms are placed uniformly at random on a square with the area of
    the province (``side = sqrt(area)``, so coordinates are kilometres) and the
    province slurry production ``head_yield`` is split between them.

    Parameters
    ----------
    province:
        Province name, as in :func:`available_provinces`.
    n:
        Number of farms. Defaults to ``n_agg``, the number of farms in the
        census; keep in mind that the number of variables grows with ``n**2``
        and the number of constraints with ``n``, so studies usually pick a
        smaller representative ``n``.
    dataset:
        Alternative dataset; defaults to :func:`load_ine_dataset`.
    distribution:
        How the province total is spread over the farms: ``"uniform"``
        (default), ``"exponential"`` or ``"normal"``. Per-farm production is
        unknown at province level, so uniform is the neutral choice; the normal
        distribution uses the mean and standard deviation of the census size
        strata and is floored to avoid negative farm sizes.
    seed:
        Seed for both the farm sizes and the geography.
    """
    dataset = load_ine_dataset() if dataset is None else dataset
    if province not in dataset.index:
        raise KeyError(
            f"unknown province {province!r}; available: {', '.join(map(str, dataset.index))}"
        )
    row = dataset.loc[province]
    farms = int(row["n_agg"]) if n is None else int(n)
    if farms < 1:
        raise ValueError(f"n must be a positive integer, got {farms!r}")

    weights = _farm_weights(
        farms,
        distribution,
        random.Random(seed),
        mean=float(row["yield_mean"]),
        std=float(row["yield_std"]),
    )
    production = float(row["head_yield"]) * weights
    return Instance(
        farms,
        production=production,
        drying_cost_order=drying_cost_order,
        methane_cost_order=methane_cost_order,
        side=math.sqrt(float(row["area"])),
        seed=seed,
    )
