"""Shared fixtures for the test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

from farms_logistics import Instance, build_model, solve

REPO_ROOT = Path(__file__).resolve().parents[1]
INE_WORKBOOK = REPO_ROOT / "data" / "ine_ds.xlsx"


@pytest.fixture
def instance() -> Instance:
    """A small instance (4 farms) used by most tests."""
    return Instance(4)


@pytest.fixture
def solution(instance):
    """Optimal solution of the small instance."""
    return solve(build_model(instance))
