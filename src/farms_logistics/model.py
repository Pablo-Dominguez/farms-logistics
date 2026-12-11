"""Mixed-integer programming model of the farm-to-biomethane logistics network.

Formulation
-----------
Sets
    ``N`` farms, ``M`` drying plant candidates, ``L`` biomethane plant
    candidates, ``R`` pipeline injection points.
Parameters
    ``p_i`` slurry production of farm ``i``; ``P = sum_i p_i``
    ``delta`` fraction of slurry converted into dried product
    ``gamma1``, ``gamma2`` fractions of dried product converted into methane
    and fertiliser
    ``f1``, ``f2`` fixed opening costs
    ``c^gp1_ij``, ``c^p1p2_jk``, ``c^p2r_ks``, ``c^p2g_ki`` unit transport costs
Variables
    ``y1_j in {0,1}``, ``y2_k in {0,1}``              plants opened
    ``x1_ij >= 0`` slurry farm -> drying plant
    ``x2_jk >= 0`` dried product drying -> biomethane plant
    ``z1_ks >= 0`` methane biomethane plant -> injection point
    ``z2_ki >= 0`` fertiliser biomethane plant -> farm
Objective
    ``min f1 sum_j y1_j + f2 sum_k y2_k + sum c^gp1 x1 + sum c^p1p2 x2
         + sum c^p2r z1 + sum c^p2g z2``
Constraints
    ====================  ==========================================  ==========
    farms flow            ``sum_j x1_ij = p_i``                      ``i in N``
    drying capacity       ``sum_i x1_ij <= P y1_j``                  ``j in M``
    drying flow           ``sum_k x2_jk = delta sum_i x1_ij``        ``j in M``
    biomethane capacity   ``sum_j x2_jk <= delta P y2_k``            ``k in L``
    methane flow          ``sum_s z1_ks = gamma1 sum_j x2_jk``       ``k in L``
    fertiliser flow       ``sum_i z2_ki = gamma2 sum_j x2_jk``       ``k in L``
    split plants*         ``y1_j + y2_j <= 1``                       ``j in M``
    ====================  ==========================================  ==========

``*`` only added when ``split_plants=True``: forbids opening a drying plant and
a biomethane plant at the same location.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import pulp

from .instance import Instance
from .solution import Solution


@dataclass(eq=False)
class LogisticsModel:
    """The PuLP model plus the variable maps needed to read a solution."""

    instance: Instance
    problem: pulp.LpProblem
    split_plants: bool
    y1: dict[int, pulp.LpVariable]
    x1: dict[tuple[int, int], pulp.LpVariable]
    y2: dict[int, pulp.LpVariable]
    x2: dict[tuple[int, int], pulp.LpVariable]
    z1: dict[tuple[int, int], pulp.LpVariable]
    z2: dict[tuple[int, int], pulp.LpVariable]

    def solve(self, **kwargs) -> Solution:
        """Solve the model; see :func:`solve` for the accepted arguments."""
        return solve(self, **kwargs)

    @property
    def num_variables(self) -> int:
        return sum(
            len(variables)
            for variables in (self.y1, self.x1, self.y2, self.x2, self.z1, self.z2)
        )

    @property
    def num_constraints(self) -> int:
        return len(self.problem.constraints)

    def __repr__(self) -> str:
        return (
            f"LogisticsModel(n={self.instance.n}, split_plants={self.split_plants}, "
            f"variables={self.num_variables}, constraints={self.num_constraints})"
        )


def build_model(
    instance: Instance,
    *,
    split_plants: bool = True,
    name: str = "farms-logistics",
) -> LogisticsModel:
    """Build the MILP for ``instance``.

    Parameters
    ----------
    instance:
        Instance to model.
    split_plants:
        When True, a drying plant and a biomethane plant cannot share a site.
    name:
        Name given to the underlying ``pulp.LpProblem``.

    Returns
    -------
    LogisticsModel
        Wrapper around the ``pulp`` problem. ``model.problem`` is the plain PuLP
        object, so it can be dumped, modified or solved with any PuLP solver.
    """
    n, m, l, r = instance.n, instance.m, instance.l, instance.r
    problem = pulp.LpProblem(name, pulp.LpMinimize)

    y1 = {j: pulp.LpVariable(f"y1_{j}", cat=pulp.LpBinary) for j in range(m)}
    y2 = {k: pulp.LpVariable(f"y2_{k}", cat=pulp.LpBinary) for k in range(l)}
    x1 = {
        (i, j): pulp.LpVariable(f"x1_{i}_{j}", lowBound=0)
        for i in range(n)
        for j in range(m)
    }
    x2 = {
        (j, k): pulp.LpVariable(f"x2_{j}_{k}", lowBound=0)
        for j in range(m)
        for k in range(l)
    }
    z1 = {
        (k, s): pulp.LpVariable(f"z1_{k}_{s}", lowBound=0)
        for k in range(l)
        for s in range(r)
    }
    z2 = {
        (k, i): pulp.LpVariable(f"z2_{k}_{i}", lowBound=0)
        for k in range(l)
        for i in range(n)
    }

    total_prod = instance.total_prod
    costs_gp1, costs_p1p2 = instance.costs_gp1, instance.costs_p1p2
    costs_p2r, costs_p2g = instance.costs_p2r, instance.costs_p2g

    # Objective: fixed opening costs plus the four transport layers.
    problem += (
        instance.f1 * pulp.lpSum(y1[j] for j in range(m))
        + instance.f2 * pulp.lpSum(y2[k] for k in range(l))
        + pulp.lpSum(
            float(costs_gp1[i, j]) * x1[i, j] for i in range(n) for j in range(m)
        )
        + pulp.lpSum(
            float(costs_p1p2[j, k]) * x2[j, k] for j in range(m) for k in range(l)
        )
        + pulp.lpSum(
            float(costs_p2r[k, s]) * z1[k, s] for k in range(l) for s in range(r)
        )
        + pulp.lpSum(
            float(costs_p2g[k, i]) * z2[k, i] for k in range(l) for i in range(n)
        )
    )

    # Farm supply has to leave the farm: no slurry is discarded.
    for i in range(n):
        problem += (
            pulp.lpSum(x1[i, j] for j in range(m)) == float(instance.prod[i]),
            f"farms_flow_{i}",
        )
    # Only opened plants can process slurry / dried product.
    for j in range(m):
        problem += (
            pulp.lpSum(x1[i, j] for i in range(n)) <= total_prod * y1[j],
            f"drying_capacity_{j}",
        )
    # Mass balance of the drying stage.
    for j in range(m):
        problem += (
            pulp.lpSum(x2[j, k] for k in range(l))
            == instance.delta * pulp.lpSum(x1[i, j] for i in range(n)),
            f"drying_flow_{j}",
        )
    for k in range(l):
        problem += (
            pulp.lpSum(x2[j, k] for j in range(m))
            <= instance.delta * total_prod * y2[k],
            f"methane_capacity_{k}",
        )
    # Mass balance of the biomethane stage: methane to the pipeline, fertiliser
    # back to the farms.
    for k in range(l):
        problem += (
            pulp.lpSum(z1[k, s] for s in range(r))
            == instance.gamma1 * pulp.lpSum(x2[j, k] for j in range(m)),
            f"methane_flow_{k}",
        )
        problem += (
            pulp.lpSum(z2[k, i] for i in range(n))
            == instance.gamma2 * pulp.lpSum(x2[j, k] for j in range(m)),
            f"fertiliser_flow_{k}",
        )
    if split_plants:
        for j in range(min(m, l)):
            problem += (y1[j] + y2[j] <= 1, f"split_plants_{j}")

    return LogisticsModel(
        instance=instance,
        problem=problem,
        split_plants=split_plants,
        y1=y1,
        x1=x1,
        y2=y2,
        x2=x2,
        z1=z1,
        z2=z2,
    )


#: Open-source solvers supported out of the box, with their display name.
SOLVERS = {"highs": "HiGHS", "cbc": "CBC"}


def make_solver(
    solver: str = "highs",
    *,
    time_limit: float | None = None,
    gap: float | None = None,
    msg: bool = False,
    threads: int | None = None,
) -> pulp.LpSolver:
    """Instantiate a PuLP solver object.

    Parameters
    ----------
    solver:
        ``"highs"`` (default, via ``highspy``) or ``"cbc"`` (bundled with PuLP).
    time_limit:
        Wall-clock limit in seconds.
    gap:
        Relative MIP gap that stops the search (``mip_rel_gap`` /
        ``gapRel``).
    msg:
        Print the solver log.
    threads:
        Number of threads; solver default when omitted.
    """
    options = {}
    if time_limit is not None:
        options["timeLimit"] = float(time_limit)
    if gap is not None:
        options["gapRel"] = float(gap)
    if threads is not None:
        options["threads"] = int(threads)
    key = str(solver).lower()
    if key == "highs":
        return pulp.HiGHS(msg=msg, **options)
    if key == "cbc":
        return pulp.PULP_CBC_CMD(msg=msg, **options)
    raise ValueError(f"unknown solver {solver!r}; choose one of {sorted(SOLVERS)}")


def _has_solution(problem: pulp.LpProblem) -> bool:
    """True when the solver left a feasible solution in ``problem``."""
    status = getattr(problem, "sol_status", None)
    if status is None:  # pragma: no cover - very old PuLP
        return True
    return status in (pulp.LpSolutionOptimal, pulp.LpSolutionIntegerFeasible)


def _detect_status(problem: pulp.LpProblem) -> str:
    """Map the solver status onto a short human readable string.

    HiGHS reports its own status (``kOptimal``, ``kTimeLimit``, ...), which is
    used when available because it distinguishes "optimal" from "stopped early
    with an incumbent". CBC only exposes the PuLP status, so the PuLP solution
    status is used there: ``LpSolutionOptimal`` means optimality was proved and
    ``LpSolutionIntegerFeasible`` means an incumbent was found but not proved.
    """
    solver_model = getattr(problem, "solverModel", None)
    get_status = getattr(solver_model, "getModelStatus", None)
    if callable(get_status):
        name = str(get_status()).rsplit(".", 1)[-1]
        native = {
            "kOptimal": "Optimal",
            "kInfeasible": "Infeasible",
            "kUnbounded": "Unbounded",
            "kUnboundedOrInfeasible": "Unbounded or infeasible",
            "kTimeLimit": "Time limit reached",
            "kIterationLimit": "Iteration limit reached",
            "kSolutionLimit": "Solution limit reached",
            "kInterrupt": "Interrupted",
        }.get(name)
        if native is not None:
            return native
    fallback = pulp.LpStatus.get(problem.status, "Unknown")
    return {
        pulp.LpSolutionOptimal: "Optimal",
        pulp.LpSolutionIntegerFeasible: "Feasible",
        pulp.LpSolutionInfeasible: "Infeasible",
        pulp.LpSolutionUnbounded: "Unbounded",
        pulp.LpSolutionNoSolutionFound: "No solution found",
    }.get(getattr(problem, "sol_status", None), fallback)


def _solver_info(problem: pulp.LpProblem) -> dict[str, float]:
    """Extract the MIP gap and the best bound from the HiGHS handle."""
    solver_model = getattr(problem, "solverModel", None)
    get_info = getattr(solver_model, "getInfo", None)
    if not callable(get_info):
        return {}
    try:
        info = get_info()
    except Exception:  # pragma: no cover - defensive, solver specific
        return {}
    extracted = {}
    for key in ("mip_gap", "mip_dual_bound", "mip_node_count"):
        value = getattr(info, key, None)
        if isinstance(value, (int, float)):
            extracted[key] = float(value)
    return extracted


def _vector(variables: dict[int, pulp.LpVariable], size: int) -> np.ndarray:
    values = np.zeros(size, dtype=float)
    for index, variable in variables.items():
        value = variable.value()
        values[index] = 0.0 if value is None else float(value)
    return values


def _matrix(
    variables: dict[tuple[int, int], pulp.LpVariable], rows: int, columns: int
) -> np.ndarray:
    values = np.zeros((rows, columns), dtype=float)
    for (row, column), variable in variables.items():
        value = variable.value()
        values[row, column] = 0.0 if value is None else float(value)
    return values


def solve(
    model: LogisticsModel,
    *,
    solver: str = "highs",
    time_limit: float | None = None,
    gap: float | None = None,
    msg: bool = False,
    threads: int | None = None,
) -> Solution:
    """Solve a model built by :func:`build_model`.

    Returns
    -------
    Solution
        Flows, opening decisions and run metrics. ``Solution.status`` is
        ``"Optimal"`` only when optimality was proved; when ``time_limit`` or
        ``gap`` stops the search with an incumbent the best solution found is
        returned with ``"Feasible"`` (CBC) or ``"Time limit reached"`` (HiGHS)
        and the corresponding ``mip_gap``. When no solution is found the flow
        matrices are zero and ``objective`` is ``None``.
    """
    instance = model.instance
    solver_instance = make_solver(
        solver, time_limit=time_limit, gap=gap, msg=msg, threads=threads
    )

    started = time.perf_counter()
    model.problem.solve(solver_instance)
    wall_clock = time.perf_counter() - started

    reported = float(getattr(model.problem, "solutionTime", 0.0) or 0.0)
    runtime = reported if reported > 0 else wall_clock

    status = _detect_status(model.problem)
    available = _has_solution(model.problem)
    objective = pulp.value(model.problem.objective) if available else None
    info = _solver_info(model.problem)

    y1 = np.rint(_vector(model.y1, instance.m))
    y2 = np.rint(_vector(model.y2, instance.l))
    return Solution(
        instance=instance,
        status=status,
        objective=None if objective is None else float(objective),
        y1=y1,
        x1=_matrix(model.x1, instance.n, instance.m),
        y2=y2,
        x2=_matrix(model.x2, instance.m, instance.l),
        z1=_matrix(model.z1, instance.l, instance.r),
        z2=_matrix(model.z2, instance.l, instance.n),
        runtime_s=runtime,
        mip_gap=info.get("mip_gap"),
        best_bound=info.get("mip_dual_bound"),
        solver=SOLVERS.get(str(solver).lower(), str(solver)),
    )
