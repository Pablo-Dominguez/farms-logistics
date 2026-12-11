"""Random instance generation for the farm-to-biomethane logistics network.

The network has four layers:

``farms`` (n)  --slurry-->  ``drying plants`` (m)  --dried product-->  ``biomethane plants`` (l)
                --methane-->  ``pipeline injection points`` (r)
                ``biomethane plants`` --fertiliser--> ``farms``

Every farm is a candidate site for a drying plant and every injection point is a
candidate site for a biomethane plant, so the generated instances use the same
``n`` locations for the four node sets (``m == l == r == n``) and the
distances are measured on a ``side x side`` square.
"""

from __future__ import annotations

import math
import random
from typing import Sequence

import numpy as np

#: Seed used by the original research runs, kept as the default so the
#: published numbers can be reproduced.
DEFAULT_SEED = 1998


def euclidean_cost_matrix(
    origins: Sequence[Sequence[float]], destinations: Sequence[Sequence[float]]
) -> np.ndarray:
    """Unit transport cost between every origin and every destination.

    Parameters
    ----------
    origins, destinations:
        ``(k, 2)`` arrays of planar coordinates.

    Returns
    -------
    numpy.ndarray
        ``(len(origins), len(destinations))`` matrix of Euclidean distances.
    """
    origins = np.asarray(origins, dtype=float)
    destinations = np.asarray(destinations, dtype=float)
    for name, array in (("origins", origins), ("destinations", destinations)):
        if array.ndim != 2 or array.shape[1] != 2:
            raise ValueError(f"{name} must be an array of shape (k, 2), got {array.shape}")
    differences = origins[:, None, :] - destinations[None, :, :]
    return np.sqrt(np.sum(differences**2, axis=2))


class Instance:
    """A generated instance of the farm-to-biomethane logistics network.

    Parameters
    ----------
    n:
        Number of farms. The same ``n`` locations are used as candidate drying
        plants, candidate biomethane plants and injection points, hence
        ``m == l == r == n``.
    prod_min, prod_max:
        Inclusive bounds of the integer slurry production sampled for each farm.
        Ignored when ``production`` is given.
    production:
        Explicit slurry production per farm (length ``n``). Used by the
        province-based generator in :mod:`farms_logistics.ine`.
    drying_cost_order, methane_cost_order:
        Exponents ``k`` of the setup cost rule ``floor(sqrt(total_prod)) / 10**k``
        for drying and biomethane plants. The research sweeps use -4..4, which
        scales the fixed costs over eight orders of magnitude.
    side:
        Length of the side of the square where the locations are sampled.
    seed:
        Seed of the instance generator. The random stream is consumed in a
        fixed order (locations, production, ``delta``, ``gamma1``, ``gamma2``),
        so two instances built with the same arguments are identical.

    Attributes
    ----------
    g, p1, p2, i:
        ``(n, 2)`` coordinates of the farms, drying plant candidates, biomethane
        plant candidates and injection points.
    prod:
        ``(n,)`` slurry produced by each farm.
    total_prod:
        Total slurry production.
    delta:
        Fraction of slurry converted into dried product.
    gamma1, gamma2:
        Fractions of dried product converted into methane and fertiliser.
    f1, f2:
        Fixed opening cost of a drying plant and of a biomethane plant.
    costs_gp1, costs_p1p2, costs_p2r, costs_p2g:
        Unit transport cost matrices of shapes ``(n, m)``, ``(m, l)``,
        ``(l, r)`` and ``(l, n)``.
    """

    def __init__(
        self,
        n: int,
        *,
        prod_min: float = 100,
        prod_max: float = 10_000,
        production: Sequence[float] | None = None,
        drying_cost_order: int = 1,
        methane_cost_order: int = 1,
        side: float = 100.0,
        seed: int = DEFAULT_SEED,
    ) -> None:
        if int(n) != n or n < 1:
            raise ValueError(f"n must be a positive integer, got {n!r}")
        if side <= 0:
            raise ValueError(f"side must be positive, got {side!r}")
        if production is None and prod_max < prod_min:
            raise ValueError(f"prod_max ({prod_max}) must be >= prod_min ({prod_min})")

        n = int(n)
        self.n = n
        self.m = n
        self.l = n
        self.r = n
        self.seed = seed
        self.side = float(side)

        rng = random.Random(seed)

        # Locations of the farms (the other three node sets share them).
        self.g = np.array(
            [(rng.uniform(0, self.side), rng.uniform(0, self.side)) for _ in range(n)],
            dtype=float,
        )
        self.p1 = self.g.copy()
        self.p2 = self.g.copy()
        self.i = self.g.copy()

        # Slurry production.
        if production is None:
            low, high = int(prod_min), int(prod_max)
            self.prod = np.array(
                [rng.randrange(low, high + 1) for _ in range(n)], dtype=float
            )
        else:
            self.prod = np.asarray(production, dtype=float)
            if self.prod.shape != (n,):
                raise ValueError(
                    f"production must have shape ({n},), got {self.prod.shape}"
                )
            if np.any(self.prod < 0):
                raise ValueError("production cannot contain negative values")
        self.total_prod = float(self.prod.sum())

        # Conversion factors and fixed costs.
        self.delta = rng.uniform(0, 1)
        self.gamma1 = rng.uniform(0, 1)
        self.gamma2 = rng.uniform(0, 1)
        self.f1 = self._setup_cost(drying_cost_order)
        self.f2 = self._setup_cost(methane_cost_order)

        self._build_cost_matrices()

    # ------------------------------------------------------------------ helpers
    def _setup_cost(self, cost_order: int) -> float:
        """``floor(sqrt(total_prod)) / 10**cost_order``, as in the thesis runs."""
        return math.floor(math.sqrt(self.total_prod)) / 10**cost_order

    def _build_cost_matrices(self) -> None:
        self.costs_gp1 = euclidean_cost_matrix(self.g, self.p1)
        self.costs_p1p2 = euclidean_cost_matrix(self.p1, self.p2)
        self.costs_p2r = euclidean_cost_matrix(self.p2, self.i)
        self.costs_p2g = euclidean_cost_matrix(self.p2, self.g)

    @classmethod
    def from_components(
        cls,
        *,
        locations: Sequence[Sequence[float]],
        production: Sequence[float],
        delta: float,
        gamma1: float,
        gamma2: float,
        f1: float,
        f2: float,
        seed: int | None = None,
        drying_locations: Sequence[Sequence[float]] | None = None,
        methane_locations: Sequence[Sequence[float]] | None = None,
        injection_locations: Sequence[Sequence[float]] | None = None,
    ) -> "Instance":
        """Rebuild an instance from explicit components (used by :mod:`.io`).

        Unlike ``Instance(...)`` this samples nothing: locations and production
        are taken verbatim. ``locations`` are the farm coordinates; the three
        other layers default to the same coordinates.
        """
        locations = np.asarray(locations, dtype=float)
        production = np.asarray(production, dtype=float)
        if locations.ndim != 2 or locations.shape[1] != 2:
            raise ValueError(f"locations must have shape (n, 2), got {locations.shape}")
        if production.shape != (len(locations),):
            raise ValueError(
                "production must have one value per location, got "
                f"{production.shape} for {len(locations)} locations"
            )

        layers = {
            "p1": drying_locations,
            "p2": methane_locations,
            "i": injection_locations,
        }
        for attribute, values in layers.items():
            if values is None:
                layers[attribute] = locations.copy()
            else:
                array = np.asarray(values, dtype=float)
                if array.shape != locations.shape:
                    raise ValueError(
                        f"{attribute} locations must have shape {locations.shape}, "
                        f"got {array.shape}"
                    )
                layers[attribute] = array.copy()

        instance = cls.__new__(cls)
        instance.n = len(locations)
        instance.m = instance.l = instance.r = instance.n
        instance.seed = seed
        instance.side = float(np.ptp(locations)) if len(locations) > 1 else 0.0
        instance.g = locations.copy()
        instance.p1 = layers["p1"]
        instance.p2 = layers["p2"]
        instance.i = layers["i"]
        instance.prod = production.copy()
        instance.total_prod = float(instance.prod.sum())
        instance.delta = float(delta)
        instance.gamma1 = float(gamma1)
        instance.gamma2 = float(gamma2)
        instance.f1 = float(f1)
        instance.f2 = float(f2)
        instance._build_cost_matrices()
        return instance

    # ------------------------------------------------------------------- dunder
    def __repr__(self) -> str:
        return (
            f"Instance(n={self.n}, total_prod={self.total_prod:.0f}, "
            f"delta={self.delta:.3f}, gamma1={self.gamma1:.3f}, "
            f"gamma2={self.gamma2:.3f}, f1={self.f1:.3f}, f2={self.f2:.3f}, "
            f"seed={self.seed!r})"
        )

    # --------------------------------------------------------------------- util
    def describe(self) -> dict[str, float | int | None]:
        """Return a flat summary of the instance, useful for logging and tests."""
        return {
            "farms": self.n,
            "total_production": self.total_prod,
            "mean_production": float(self.prod.mean()),
            "delta": self.delta,
            "gamma1": self.gamma1,
            "gamma2": self.gamma2,
            "drying_setup_cost": self.f1,
            "methane_setup_cost": self.f2,
            "seed": self.seed,
        }

    def save(self, path) -> "Path":  # noqa: F821 - Path is imported lazily
        """Serialise the instance to a JSON file (see :mod:`.io`)."""
        from .io import save_instance

        return save_instance(self, path)

    @classmethod
    def load(cls, path) -> "Instance":
        """Load an instance from a JSON file (see :mod:`.io`)."""
        from .io import load_instance

        return load_instance(path)

    def plot(self, solution=None, **kwargs):
        """Plot the instance (and optionally a solution); see :mod:`.plotting`."""
        from .plotting import plot_instance

        return plot_instance(self, solution, **kwargs)
