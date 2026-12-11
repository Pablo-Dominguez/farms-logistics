"""Tests of the :class:`farms_logistics.Solution` helper properties."""

from __future__ import annotations

import dataclasses

import pytest

from farms_logistics.solution import FLOW_TOLERANCE, Solution


def test_summary_and_repr(solution):
    summary = solution.summary()
    for key in (
        "status",
        "objective",
        "runtime_s",
        "mip_gap",
        "open_drying",
        "open_methane",
        "setup_cost",
        "transport_cost",
        "solver",
    ):
        assert key in summary
    assert summary["objective"] == pytest.approx(solution.objective)
    assert "Solution(status='Optimal'" in repr(solution)


def test_has_solution_and_is_optimal_flags(solution):
    assert solution.has_solution and solution.is_optimal
    interrupted = dataclasses.replace(solution, status="Time limit reached")
    assert not interrupted.is_optimal and interrupted.has_solution
    failed = dataclasses.replace(
        solution,
        status="Infeasible",
        objective=None,
        x1=solution.x1 * 0,
        x2=solution.x2 * 0,
        z1=solution.z1 * 0,
        z2=solution.z2 * 0,
        y1=solution.y1 * 0,
        y2=solution.y2 * 0,
    )
    assert not failed.has_solution and not failed.is_optimal
    assert failed.open_drying == [] and failed.open_methane == []


def test_cost_breakdown_layers_add_up(solution):
    breakdown = solution.cost_breakdown()
    transport = (
        breakdown["slurry_transport"]
        + breakdown["dried_product_transport"]
        + breakdown["methane_transport"]
        + breakdown["fertiliser_transport"]
    )
    assert transport == pytest.approx(solution.transport_cost)
    setup = breakdown["drying_setup"] + breakdown["methane_setup"]
    assert setup == pytest.approx(solution.setup_cost)
    assert breakdown["drying_setup"] == pytest.approx(
        solution.instance.f1 * len(solution.open_drying)
    )
    assert breakdown["methane_setup"] == pytest.approx(
        solution.instance.f2 * len(solution.open_methane)
    )


def test_flows_table(solution):
    flows = solution.flows()
    assert set(flows["layer"]) <= {"slurry", "dried_product", "methane", "fertiliser"}
    assert (flows["quantity"] > 0).all()
    # The threshold filters out the small flows.
    filtered = solution.flows(threshold=float(solution.x1.max()))
    assert set(filtered["layer"]) < set(flows["layer"]) or filtered.empty


def test_open_plants_are_the_non_zero_decisions(solution):
    assert len(solution.open_drying) == int(solution.y1.sum())
    assert len(solution.open_methane) == int(solution.y2.sum())
    assert all(isinstance(index, int) for index in solution.open_drying)


def test_flow_tolerance_default_is_small():
    assert FLOW_TOLERANCE == pytest.approx(1e-6)
    assert Solution.__dataclass_fields__["solver"].default == "HiGHS"
