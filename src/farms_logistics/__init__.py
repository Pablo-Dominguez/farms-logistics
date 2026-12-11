"""MILP model of a farm-to-biomethane logistics network.

Quick start
-----------
>>> from farms_logistics import Instance, build_model, solve
>>> instance = Instance(n=5)
>>> solution = solve(build_model(instance), solver="highs")
>>> solution.status
'Optimal'
>>> len(solution.open_drying) >= 1
True
"""

from .ine import (
    MANURE_T_PER_HEAD_YEAR,
    PROVINCE_AREAS_KM2,
    available_provinces,
    build_ine_dataset,
    load_ine_dataset,
    province_instance,
)
from .instance import DEFAULT_SEED, Instance, euclidean_cost_matrix
from .io import (
    load_instance,
    load_solution,
    save_instance,
    save_solution,
    write_lp,
)
from .model import SOLVERS, LogisticsModel, build_model, make_solver, solve
from .plotting import plot_instance, save_html
from .solution import Solution

__version__ = "1.0.0"

__all__ = [
    "DEFAULT_SEED",
    "MANURE_T_PER_HEAD_YEAR",
    "PROVINCE_AREAS_KM2",
    "SOLVERS",
    "Instance",
    "LogisticsModel",
    "Solution",
    "available_provinces",
    "build_ine_dataset",
    "build_model",
    "euclidean_cost_matrix",
    "load_ine_dataset",
    "load_instance",
    "load_solution",
    "make_solver",
    "plot_instance",
    "province_instance",
    "save_html",
    "save_instance",
    "save_solution",
    "solve",
    "write_lp",
    "__version__",
]
