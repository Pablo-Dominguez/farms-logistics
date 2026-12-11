"""Tests of the MILP formulation and of the solver interface."""

from __future__ import annotations

import numpy as np
import pytest

from farms_logistics import build_model, make_solver, solve
from farms_logistics.model import LogisticsModel


def test_model_size(instance):
    model = build_model(instance)
    n = instance.n
    # 2n binaries + four n x n flow layers.
    assert model.num_variables == 2 * n + 4 * n * n
    # farms flow, drying capacity, drying flow, methane capacity, methane flow,
    # fertiliser flow and split plants.
    assert model.num_constraints == 7 * n
    assert isinstance(model, LogisticsModel)
    assert "variables=" in repr(model)


def test_split_plants_flag_controls_the_extra_constraints(instance):
    relaxed = build_model(instance, split_plants=False)
    assert relaxed.num_constraints == 6 * instance.n
    assert relaxed.split_plants is False


def test_solution_is_feasible(solution, instance):
    assert solution.is_optimal
    x1, x2, z1, z2 = solution.x1, solution.x2, solution.z1, solution.z2
    total_prod = instance.total_prod

    # Every tonne of slurry leaves its farm.
    np.testing.assert_allclose(x1.sum(axis=1), instance.prod, rtol=1e-6, atol=1e-6)
    # Only open plants process anything.
    assert np.all(x1.sum(axis=0) <= total_prod * solution.y1 + 1e-6)
    assert np.all(
        x2.sum(axis=0) <= instance.delta * total_prod * solution.y2 + 1e-6
    )
    # Mass balances of the drying and biomethane stages.
    np.testing.assert_allclose(
        x2.sum(axis=1), instance.delta * x1.sum(axis=0), rtol=1e-6, atol=1e-6
    )
    np.testing.assert_allclose(
        z1.sum(axis=1), instance.gamma1 * x2.sum(axis=0), rtol=1e-6, atol=1e-6
    )
    np.testing.assert_allclose(
        z2.sum(axis=1), instance.gamma2 * x2.sum(axis=0), rtol=1e-6, atol=1e-6
    )
    # Overall conservation along the chain.
    assert x1.sum() == pytest.approx(total_prod, rel=1e-6)
    assert x2.sum() == pytest.approx(instance.delta * total_prod, rel=1e-6)
    assert z1.sum() == pytest.approx(instance.gamma1 * instance.delta * total_prod, rel=1e-6)
    assert z2.sum() == pytest.approx(instance.gamma2 * instance.delta * total_prod, rel=1e-6)


def test_split_plants_rule_is_respected(solution):
    assert not set(solution.open_drying) & set(solution.open_methane)


def test_objective_equals_the_reported_breakdown(solution):
    breakdown = solution.cost_breakdown()
    assert breakdown["total"] == pytest.approx(solution.objective, rel=1e-9)
    assert breakdown["total"] == pytest.approx(solution.setup_cost + solution.transport_cost)


def test_solvers_reach_the_same_optimum(instance):
    results = {}
    for name in ("highs", "cbc"):
        results[name] = solve(build_model(instance), solver=name)
    base = results["highs"].objective
    assert base > 0
    for name, result in results.items():
        assert result.is_optimal, (name, result.status)
        assert result.objective == pytest.approx(base, rel=1e-6), name


def test_infeasible_model_reports_its_status(instance):
    model = build_model(instance)
    model.problem += model.y1[0] == 1, "force_open"
    model.problem += model.y1[0] == 0, "force_closed"
    result = solve(model)
    assert result.status == "Infeasible"
    assert not result.is_optimal
    assert result.objective is None
    np.testing.assert_allclose(result.x1, 0.0)


def test_unknown_solver_is_rejected():
    with pytest.raises(ValueError):
        make_solver("gurobi")


def test_solution_can_be_read_back_from_the_model(instance):
    model = build_model(instance)
    result = solve(model)
    for j, variable in model.y1.items():
        assert result.y1[j] == pytest.approx(round(variable.value()))
    for (i, j), variable in model.x1.items():
        assert result.x1[i, j] == pytest.approx(variable.value(), abs=1e-6)


def test_model_dump_contains_the_variables(instance, tmp_path):
    model = build_model(instance, name="dump")
    lp_file = model.problem.writeLP(str(tmp_path / "model.lp"))
    content = (tmp_path / "model.lp").read_text()
    assert "x1_0_0" in content
    assert "y2_0" in content
    assert lp_file is None or tmp_path.joinpath("model.lp").exists()
