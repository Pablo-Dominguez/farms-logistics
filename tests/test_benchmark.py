"""Tests of the fixed-cost sweep helpers and of the command line tool."""

from __future__ import annotations

import pandas as pd
import pytest

from farms_logistics.benchmark import attribute_sweep, save_grids, to_grid
from farms_logistics.cli import build_parser, main

COLUMNS = [
    "n",
    "seed",
    "prod_min",
    "prod_max",
    "drying_cost_order",
    "methane_cost_order",
    "status",
    "objective",
    "runtime_s",
    "mip_gap",
    "open_drying",
    "open_methane",
    "setup_cost",
    "transport_cost",
    "solver",
]


@pytest.fixture(scope="module")
def sweep() -> pd.DataFrame:
    return attribute_sweep(3, production_range=(100, 1_000), cost_orders=(0, 1))


def test_sweep_covers_every_cost_order_combination(sweep):
    assert list(sweep.columns) == COLUMNS
    assert len(sweep) == 4
    assert set(zip(sweep["drying_cost_order"], sweep["methane_cost_order"])) == {
        (0, 0),
        (0, 1),
        (1, 0),
        (1, 1),
    }
    assert (sweep["status"] == "Optimal").all()
    assert (sweep["objective"] > 0).all()


def test_progress_callback_receives_every_row():
    seen = []

    def progress(done, total, row):
        seen.append((done, total, row["drying_cost_order"]))

    attribute_sweep(2, production_range=(100, 1_000), cost_orders=(0,), progress=progress)
    assert seen == [(1, 1, 0)]


@pytest.mark.parametrize("metric", ["runtime_s", "mip_gap", "open_drying", "open_methane"])
def test_grids_have_the_cost_orders_on_both_axes(sweep, metric):
    grid = to_grid(sweep, metric)
    assert list(grid.index) == [0, 1]
    assert list(grid.columns) == [0, 1]
    values = grid.to_numpy()
    assert values.shape == (2, 2)
    assert not pd.isna(values).any()


def test_unknown_metric_is_rejected(sweep):
    with pytest.raises(ValueError):
        to_grid(sweep, "objective")


def test_save_grids_writes_the_thesis_file_names(sweep, tmp_path):
    written = save_grids(sweep, tmp_path, stem="vm")
    names = {path.name for path in written}
    assert names == {
        "vm_Runtime_100_1000.csv",
        "vm_MIPGap_100_1000.csv",
        "vm_nopenp1_100_1000.csv",
        "vm_nopenp2_100_1000.csv",
        "vm_sweep_100_1000.csv",
    }
    runtime = pd.read_csv(tmp_path / "vm_Runtime_100_1000.csv", index_col=0)
    assert runtime.shape == (2, 2)


def test_command_line_defaults():
    args = build_parser().parse_args([])
    assert args.n == 50
    assert args.solver == "highs"
    assert args.orders == [-4, 4]


def test_command_line_runs_a_small_sweep(tmp_path):
    output = tmp_path / "sweep"
    exit_code = main(
        [
            "--n",
            "2",
            "--prod-min",
            "100",
            "--prod-max",
            "1000",
            "--orders",
            "0",
            "0",
            "--output",
            str(output),
        ]
    )
    assert exit_code == 0
    assert (output / "Runtime_100_1000.csv").exists()
    frame = pd.read_csv(output / "sweep_100_1000.csv")
    assert len(frame) == 1
