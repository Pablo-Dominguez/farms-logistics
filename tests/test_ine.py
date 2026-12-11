"""Tests of the INE census data and of the province based generator."""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import pytest

from farms_logistics import (
    MANURE_T_PER_HEAD_YEAR,
    PROVINCE_AREAS_KM2,
    Instance,
    available_provinces,
    build_ine_dataset,
    load_ine_dataset,
    province_instance,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
INE_WORKBOOK = REPO_ROOT / "data" / "ine_ds.xlsx"

COLUMNS = ["n_min", "n_agg", "ugt_total", "head_yield", "yield_mean", "yield_std", "area"]


@pytest.fixture(scope="module")
def dataset() -> pd.DataFrame:
    return load_ine_dataset()


def test_packaged_dataset_layout(dataset):
    assert list(dataset.columns) == COLUMNS
    assert dataset.index.name == "province"
    assert len(dataset) == len(PROVINCE_AREAS_KM2)
    assert (dataset[["n_min", "n_agg", "area"]] > 0).all().all()
    assert (dataset["n_min"] <= dataset["n_agg"]).all()


def test_available_provinces_matches_the_dataset(dataset):
    provinces = available_provinces()
    assert provinces == list(dataset.index)
    assert "43 Tarragona" in provinces


def test_province_areas_and_manure_yields():
    assert PROVINCE_AREAS_KM2["43 Tarragona"] == pytest.approx(6303)
    assert set(MANURE_T_PER_HEAD_YEAR) == {"bovinos", "ovinos", "caprinos", "porcinos"}
    assert sum(MANURE_T_PER_HEAD_YEAR.values()) == pytest.approx(9.9)
    assert MANURE_T_PER_HEAD_YEAR["bovinos"] == pytest.approx(7.3)


@pytest.mark.skipif(not INE_WORKBOOK.exists(), reason="census workbook not available")
def test_dataset_rebuilds_from_the_census_workbook(dataset):
    rebuilt = build_ine_dataset(INE_WORKBOOK)
    pd.testing.assert_frame_equal(
        rebuilt, dataset, check_dtype=False, atol=0.02, rtol=1e-6
    )


def test_province_instance_uses_the_census_totals(dataset):
    province = "43 Tarragona"
    row = dataset.loc[province]
    instance = province_instance(province, n=5)
    assert isinstance(instance, Instance)
    assert instance.n == 5
    assert instance.total_prod == pytest.approx(float(row["head_yield"]), rel=1e-9)
    assert instance.side == pytest.approx(math.sqrt(float(row["area"])))
    assert (instance.prod >= 0).all()


@pytest.mark.parametrize("distribution", ["uniform", "exponential", "normal"])
def test_supported_distributions_produce_positive_production(distribution):
    instance = province_instance("04 Almería", n=6, distribution=distribution)
    assert instance.n == 6
    assert (instance.prod > 0).all()
    assert instance.total_prod == pytest.approx(
        float(load_ine_dataset().loc["04 Almería", "head_yield"]), rel=1e-9
    )


def test_same_seed_gives_the_same_province_instance():
    first = province_instance("23 Jaén", n=4, distribution="normal")
    second = province_instance("23 Jaén", n=4, distribution="normal")
    assert first.describe() == second.describe()


def test_default_n_is_the_number_of_farms_in_the_census(dataset):
    instance = province_instance("43 Tarragona")
    assert instance.n == int(dataset.loc["43 Tarragona", "n_agg"])


def test_unknown_province_and_distribution_raise():
    with pytest.raises(KeyError):
        province_instance("99 Nowhere", n=3)
    with pytest.raises(ValueError):
        province_instance("43 Tarragona", n=3, distribution="lognormal")
    with pytest.raises(ValueError):
        province_instance("43 Tarragona", n=0)
