"""JSON serialisation, so instances and solutions are portable artefacts.

The original project stored instances with :mod:`pickle`, which is unsafe to
share and breaks when the class definition changes. Everything here is plain
JSON.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from .instance import Instance
from .model import LogisticsModel
from .solution import Solution

#: Version of the on-disk layout; bumped when the JSON keys change.
SCHEMA_VERSION = 1


def instance_to_dict(instance: Instance) -> dict[str, Any]:
    """Convert an instance into a JSON-serialisable dictionary."""
    data: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "n": instance.n,
        "m": instance.m,
        "l": instance.l,
        "r": instance.r,
        "seed": instance.seed,
        "side": instance.side,
        "production": np.asarray(instance.prod, dtype=float).tolist(),
        "delta": instance.delta,
        "gamma1": instance.gamma1,
        "gamma2": instance.gamma2,
        "f1": instance.f1,
        "f2": instance.f2,
        "locations": np.asarray(instance.g, dtype=float).tolist(),
    }
    # The four layers share their coordinates in generated instances; store the
    # others only when they were changed, to keep the files readable.
    for key, attribute in (
        ("drying_locations", "p1"),
        ("methane_locations", "p2"),
        ("injection_locations", "i"),
    ):
        values = np.asarray(getattr(instance, attribute), dtype=float)
        if not np.array_equal(values, np.asarray(instance.g, dtype=float)):
            data[key] = values.tolist()
    return data


def instance_from_dict(data: dict[str, Any]) -> Instance:
    """Rebuild an instance from :func:`instance_to_dict` output."""
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"unsupported instance schema_version {version!r} "
            f"(this version of farms-logistics reads {SCHEMA_VERSION})"
        )
    return Instance.from_components(
        locations=data["locations"],
        production=data["production"],
        delta=data["delta"],
        gamma1=data["gamma1"],
        gamma2=data["gamma2"],
        f1=data["f1"],
        f2=data["f2"],
        seed=data.get("seed"),
        drying_locations=data.get("drying_locations"),
        methane_locations=data.get("methane_locations"),
        injection_locations=data.get("injection_locations"),
    )


def save_instance(instance: Instance, path: str | Path) -> Path:
    """Write ``instance`` to ``path`` as JSON and return the path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(instance_to_dict(instance), indent=2) + "\n")
    return path


def load_instance(path: str | Path) -> Instance:
    """Read an instance written by :func:`save_instance`."""
    return instance_from_dict(json.loads(Path(path).read_text()))


def solution_to_dict(solution: Solution) -> dict[str, Any]:
    """Convert a solution and the instance it belongs to into a dictionary.

    The flow matrices are stored sparsely (``[row, column, quantity]`` triples)
    so the files stay small; the instance is embedded so a solution is
    self-contained.
    """
    flows: dict[str, list[list[float]]] = {}
    for name, matrix in (
        ("x1", solution.x1),
        ("x2", solution.x2),
        ("z1", solution.z1),
        ("z2", solution.z2),
    ):
        rows, columns = np.nonzero(np.asarray(matrix) > 0)
        flows[name] = [
            [int(row), int(column), float(matrix[row, column])]
            for row, column in zip(rows, columns)
        ]
    return {
        "schema_version": SCHEMA_VERSION,
        "instance": instance_to_dict(solution.instance),
        "status": solution.status,
        "objective": solution.objective,
        "runtime_s": solution.runtime_s,
        "mip_gap": solution.mip_gap,
        "best_bound": solution.best_bound,
        "solver": solution.solver,
        "open_drying": solution.open_drying,
        "open_methane": solution.open_methane,
        "flows": flows,
    }


def solution_from_dict(data: dict[str, Any]) -> Solution:
    """Rebuild a :class:`~farms_logistics.solution.Solution` from a dictionary."""
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"unsupported solution schema_version {version!r} "
            f"(this version of farms-logistics reads {SCHEMA_VERSION})"
        )
    instance = instance_from_dict(data["instance"])
    shapes = {
        "x1": (instance.n, instance.m),
        "x2": (instance.m, instance.l),
        "z1": (instance.l, instance.r),
        "z2": (instance.l, instance.n),
    }
    matrices = {name: np.zeros(shape, dtype=float) for name, shape in shapes.items()}
    for name, entries in data["flows"].items():
        for row, column, quantity in entries:
            matrices[name][int(row), int(column)] = float(quantity)

    y1 = np.zeros(instance.m, dtype=float)
    y1[list(data["open_drying"])] = 1.0
    y2 = np.zeros(instance.l, dtype=float)
    y2[list(data["open_methane"])] = 1.0
    return Solution(
        instance=instance,
        status=data["status"],
        objective=data["objective"],
        y1=y1,
        x1=matrices["x1"],
        y2=y2,
        x2=matrices["x2"],
        z1=matrices["z1"],
        z2=matrices["z2"],
        runtime_s=float(data.get("runtime_s", 0.0)),
        mip_gap=data.get("mip_gap"),
        best_bound=data.get("best_bound"),
        solver=data.get("solver", "unknown"),
    )


def save_solution(solution: Solution, path: str | Path) -> Path:
    """Write ``solution`` to ``path`` as JSON and return the path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(solution_to_dict(solution), indent=2) + "\n")
    return path


def load_solution(path: str | Path) -> Solution:
    """Read a solution written by :func:`save_solution`."""
    return solution_from_dict(json.loads(Path(path).read_text()))


def write_lp(model: LogisticsModel, path: str | Path) -> Path:
    """Dump the model in LP format, for debugging or external solvers."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    model.problem.writeLP(str(path))
    return path
