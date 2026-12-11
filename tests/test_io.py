"""Tests of the JSON serialisation helpers."""

from __future__ import annotations

import json

import pytest

from farms_logistics import build_model, load_instance, load_solution, save_instance
from farms_logistics import save_solution, solve, write_lp
from farms_logistics.io import SCHEMA_VERSION


def test_instance_roundtrip(instance, tmp_path):
    path = save_instance(instance, tmp_path / "instance.json")
    restored = load_instance(path)
    assert restored.describe() == instance.describe()
    assert restored.n == instance.n
    assert restored.seed == instance.seed
    for attribute in ("g", "prod", "costs_gp1", "costs_p2r", "costs_p2g"):
        assert getattr(restored, attribute) == pytest.approx(getattr(instance, attribute))


def test_instance_file_is_plain_json(instance, tmp_path):
    path = save_instance(instance, tmp_path / "instance.json")
    payload = json.loads(path.read_text())
    assert payload["schema_version"] == SCHEMA_VERSION
    assert payload["n"] == instance.n
    assert len(payload["locations"]) == instance.n


def test_instance_loader_rejects_a_future_schema(instance, tmp_path):
    path = save_instance(instance, tmp_path / "instance.json")
    payload = json.loads(path.read_text())
    payload["schema_version"] = SCHEMA_VERSION + 1
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError):
        load_instance(path)


def test_solution_roundtrip(solution, tmp_path):
    path = save_solution(solution, tmp_path / "solution.json")
    restored = load_solution(path)
    assert restored.status == solution.status
    assert restored.objective == pytest.approx(solution.objective)
    assert restored.solver == solution.solver
    for attribute in ("y1", "y2", "x1", "x2", "z1", "z2"):
        assert getattr(restored, attribute) == pytest.approx(getattr(solution, attribute))
    assert restored.instance.describe() == solution.instance.describe()


def test_solution_file_embeds_the_instance(solution, tmp_path):
    path = save_solution(solution, tmp_path / "solution.json")
    payload = json.loads(path.read_text())
    assert payload["schema_version"] == SCHEMA_VERSION
    assert payload["instance"]["n"] == solution.instance.n
    # Flows are stored sparsely so the files stay small.
    assert isinstance(payload["flows"], dict)
    assert len(payload["flows"]["x1"]) <= solution.x1.size
    assert all(len(entry) == 3 for entry in payload["flows"]["x1"])


def test_instance_save_and_load_methods(instance, tmp_path):
    path = instance.save(tmp_path / "autosave.json")
    restored = instance.load(path)
    assert restored.describe() == instance.describe()


def test_write_lp(instance, tmp_path):
    path = write_lp(build_model(instance), tmp_path / "model.lp")
    assert path.exists()
    assert "x1_0_0" in path.read_text()
