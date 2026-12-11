"""Result of a solve: opened plants, flow matrices and cost breakdown."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .instance import Instance

#: Flows below this value are considered zero when reporting a solution.
FLOW_TOLERANCE = 1e-6


@dataclass(eq=False)
class Solution:
    """Optimal (or best found) solution of the logistics model.

    The flow matrices are ``(n, m)``, ``(m, l)``, ``(l, r)`` and ``(l, n)``
    arrays of non-negative quantities; the ``y`` arrays are the 0/1 opening
    decisions of the drying and biomethane plants.
    """

    instance: Instance
    status: str
    objective: float | None
    y1: np.ndarray
    x1: np.ndarray
    y2: np.ndarray
    x2: np.ndarray
    z1: np.ndarray
    z2: np.ndarray
    runtime_s: float = 0.0
    mip_gap: float | None = None
    best_bound: float | None = None
    solver: str = "HiGHS"

    # ------------------------------------------------------------------ status
    @property
    def is_optimal(self) -> bool:
        """True when the solver proved optimality."""
        return self.status.startswith("Optimal")

    @property
    def has_solution(self) -> bool:
        """True when the solver returned a feasible solution."""
        return self.objective is not None

    @property
    def open_drying(self) -> list[int]:
        """Indices of the drying plants that are opened."""
        return np.flatnonzero(self.y1 > 0.5).tolist()

    @property
    def open_methane(self) -> list[int]:
        """Indices of the biomethane plants that are opened."""
        return np.flatnonzero(self.y2 > 0.5).tolist()

    # ------------------------------------------------------------------- costs
    @property
    def setup_cost(self) -> float:
        """Sum of the fixed opening costs."""
        return float(
            self.instance.f1 * self.y1.sum() + self.instance.f2 * self.y2.sum()
        )

    @property
    def transport_cost(self) -> float:
        """Sum of the four transport cost components."""
        instance = self.instance
        return float(
            np.sum(instance.costs_gp1 * self.x1)
            + np.sum(instance.costs_p1p2 * self.x2)
            + np.sum(instance.costs_p2r * self.z1)
            + np.sum(instance.costs_p2g * self.z2)
        )

    def cost_breakdown(self) -> dict[str, float]:
        """Fixed and variable costs, layer by layer."""
        instance = self.instance
        return {
            "drying_setup": float(instance.f1 * self.y1.sum()),
            "methane_setup": float(instance.f2 * self.y2.sum()),
            "slurry_transport": float(np.sum(instance.costs_gp1 * self.x1)),
            "dried_product_transport": float(np.sum(instance.costs_p1p2 * self.x2)),
            "methane_transport": float(np.sum(instance.costs_p2r * self.z1)),
            "fertiliser_transport": float(np.sum(instance.costs_p2g * self.z2)),
            "total": self.setup_cost + self.transport_cost,
        }

    # ------------------------------------------------------------------- flows
    def flows(self, threshold: float = FLOW_TOLERANCE) -> pd.DataFrame:
        """Tidy table of the non-zero flows.

        Returns
        -------
        pandas.DataFrame
            Columns ``layer``, ``origin``, ``destination``, ``quantity``.
        """
        layers = (
            ("slurry", "farm", "drying", self.x1),
            ("dried_product", "drying", "methane", self.x2),
            ("methane", "methane", "injection", self.z1),
            ("fertiliser", "methane", "farm", self.z2),
        )
        frames = []
        for layer, origin_kind, destination_kind, matrix in layers:
            origins, destinations = np.nonzero(matrix > threshold)
            frames.append(
                pd.DataFrame(
                    {
                        "layer": layer,
                        "origin_kind": origin_kind,
                        "origin": origins,
                        "destination_kind": destination_kind,
                        "destination": destinations,
                        "quantity": matrix[origins, destinations],
                    }
                )
            )
        return pd.concat(frames, ignore_index=True)

    def summary(self) -> dict[str, object]:
        """Flat summary of the run, handy for logging and benchmark tables."""
        return {
            "status": self.status,
            "objective": self.objective,
            "runtime_s": round(self.runtime_s, 3),
            "mip_gap": self.mip_gap,
            "open_drying": self.open_drying,
            "open_methane": self.open_methane,
            "setup_cost": self.setup_cost,
            "transport_cost": self.transport_cost,
            "solver": self.solver,
        }

    def __repr__(self) -> str:
        objective = "n/a" if self.objective is None else f"{self.objective:,.2f}"
        return (
            f"Solution(status={self.status!r}, objective={objective}, "
            f"open_drying={len(self.open_drying)}, "
            f"open_methane={len(self.open_methane)}, "
            f"runtime={self.runtime_s:.2f}s, solver={self.solver!r})"
        )
