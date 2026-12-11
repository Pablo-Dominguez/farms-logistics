"""Smoke tests of the plotly figures."""

from __future__ import annotations

import pytest

plotly = pytest.importorskip("plotly")

from farms_logistics import plot_instance, save_html  # noqa: E402


def test_instance_figure_has_one_trace_per_node_set(instance):
    figure = plot_instance(instance)
    names = [trace.name for trace in figure.data]
    assert names == ["farms", "injection points", "drying candidates", "biomethane candidates"]
    assert "farms" in figure.layout.title.text


def test_solution_figure_draws_flows_and_open_plants(instance, solution):
    figure = plot_instance(instance, solution)
    names = [trace.name for trace in figure.data]
    assert "drying plants opened" in names
    assert "biomethane plants opened" in names
    assert any(name.startswith("slurry:") for name in names)
    assert f"{solution.objective:,.0f}" in figure.layout.title.text


def test_flows_can_be_hidden(instance, solution):
    without_flows = plot_instance(instance, solution, show_flows=False)
    assert not any(trace.name.startswith("slurry:") for trace in without_flows.data)


def test_save_html_links_plotly_instead_of_embedding_it(instance, tmp_path):
    figure = plot_instance(instance)
    path = save_html(figure, tmp_path / "figures" / "network.html")
    assert path.exists()
    # Embedding plotly.js would make the file several megabytes.
    assert path.stat().st_size < 200_000
    content = path.read_text()
    assert "cdn.plot.ly" in content
