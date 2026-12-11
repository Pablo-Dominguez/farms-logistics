"""Tests of the instance generator."""

from __future__ import annotations

import math
import random

import numpy as np
import pytest

from farms_logistics import Instance, euclidean_cost_matrix


def test_generator_reproduces_the_original_seeded_stream():
    """The generator must reproduce the instances of the original thesis runs."""
    n = 7
    random.seed(1998)
    expected_locations = np.array(
        [(random.uniform(0, 100), random.uniform(0, 100)) for _ in range(n)]
    )
    expected_prod = np.array([random.randrange(100, 10_001) for _ in range(n)]).astype(float)
    expected_delta = random.uniform(0, 1)
    expected_gamma1 = random.uniform(0, 1)
    expected_gamma2 = random.uniform(0, 1)
    expected_fixed_cost = math.floor(math.sqrt(expected_prod.sum())) / 10

    instance = Instance(7)

    np.testing.assert_allclose(instance.g, expected_locations)
    np.testing.assert_array_equal(instance.prod, expected_prod)
    assert instance.delta == pytest.approx(expected_delta)
    assert instance.gamma1 == pytest.approx(expected_gamma1)
    assert instance.gamma2 == pytest.approx(expected_gamma2)
    assert instance.f1 == pytest.approx(expected_fixed_cost)
    assert instance.f2 == pytest.approx(expected_fixed_cost)
    assert instance.total_prod == pytest.approx(expected_prod.sum())


def test_layers_share_locations_and_matrices_are_square(instance):
    assert instance.m == instance.l == instance.r == instance.n
    for layer in (instance.p1, instance.p2, instance.i):
        np.testing.assert_array_equal(layer, instance.g)
    for matrix in (
        instance.costs_gp1,
        instance.costs_p1p2,
        instance.costs_p2r,
        instance.costs_p2g,
    ):
        assert matrix.shape == (instance.n, instance.n)
        np.testing.assert_allclose(np.diag(matrix), 0.0)


def test_cost_matrices_are_symmetric_and_match_the_norm(instance):
    matrix = instance.costs_gp1
    np.testing.assert_allclose(matrix, matrix.T)
    expected = np.linalg.norm(instance.g[:, None, :] - instance.g[None, :, :], axis=2)
    np.testing.assert_allclose(matrix, expected)


def test_fixed_costs_follow_the_cost_order():
    cheap = Instance(5, drying_cost_order=0, methane_cost_order=2)
    dear = Instance(5, drying_cost_order=2, methane_cost_order=0)
    base = math.floor(math.sqrt(cheap.total_prod))
    assert cheap.f1 == pytest.approx(base)
    assert dear.f2 == pytest.approx(base)
    assert Instance(5, drying_cost_order=-1).f1 == pytest.approx(base * 10)


def test_custom_production_is_used_verbatim():
    instance = Instance(3, production=[10.0, 20.0, 30.0])
    assert instance.total_prod == pytest.approx(60.0)
    np.testing.assert_array_equal(instance.prod, [10.0, 20.0, 30.0])


def test_same_seed_gives_the_same_instance():
    first, second = Instance(6, seed=42), Instance(6, seed=42)
    np.testing.assert_array_equal(first.g, second.g)
    np.testing.assert_array_equal(first.prod, second.prod)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"n": 0},
        {"n": 2, "side": -1},
        {"n": 2, "prod_min": 10, "prod_max": 5},
        {"n": 3, "production": [1.0, 2.0]},
        {"n": 2, "production": [1.0, -2.0]},
    ],
)
def test_invalid_arguments_raise(kwargs):
    with pytest.raises(ValueError):
        Instance(**kwargs)


def test_from_components_rebuilds_the_same_instance(instance):
    rebuilt = Instance.from_components(
        locations=instance.g,
        production=instance.prod,
        delta=instance.delta,
        gamma1=instance.gamma1,
        gamma2=instance.gamma2,
        f1=instance.f1,
        f2=instance.f2,
        seed=instance.seed,
    )
    np.testing.assert_allclose(rebuilt.costs_gp1, instance.costs_gp1)
    np.testing.assert_allclose(rebuilt.costs_p2g, instance.costs_p2g)
    assert rebuilt.total_prod == pytest.approx(instance.total_prod)
    assert rebuilt.describe() == instance.describe()


def test_from_components_supports_independent_layers(instance):
    shifted = instance.g + 1.5
    rebuilt = Instance.from_components(
        locations=instance.g,
        production=instance.prod,
        delta=instance.delta,
        gamma1=instance.gamma1,
        gamma2=instance.gamma2,
        f1=instance.f1,
        f2=instance.f2,
        injection_locations=shifted,
    )
    np.testing.assert_allclose(rebuilt.i, shifted)
    assert rebuilt.costs_p2r[0, 0] == pytest.approx(np.sqrt(2) * 1.5)


def test_euclidean_cost_matrix_validates_shapes():
    with pytest.raises(ValueError):
        euclidean_cost_matrix([[0.0, 0.0, 0.0]], [[0.0, 0.0]])
    matrix = euclidean_cost_matrix([[0.0, 0.0]], [[3.0, 4.0]])
    assert matrix.shape == (1, 1)
    assert matrix[0, 0] == pytest.approx(5.0)


def test_repr_contains_the_main_parameters(instance):
    text = repr(instance)
    assert "Instance(" in text
    assert f"n={instance.n}" in text
    assert "seed=1998" in text
