"""Plotly figures of an instance and of a solution.

Figures are plain ``plotly.graph_objects.Figure`` objects, so they render in
Jupyter, can be exported with :func:`save_html` (which loads plotly.js from a CDN
instead of embedding ~3 MB per file) or written to PNG with ``kaleido``.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import plotly.graph_objects as go

from .instance import Instance
from .solution import Solution

#: Colour and label of each transport layer.
LAYER_STYLE = {
    "slurry": ("#8c564b", "slurry: farm -> drying plant"),
    "dried_product": ("#e377c2", "dried product: drying -> biomethane plant"),
    "methane": ("#2ca02c", "methane: biomethane plant -> injection point"),
    "fertiliser": ("#7f7f7f", "fertiliser: biomethane plant -> farm"),
}


def _line_trace(
    origins: np.ndarray,
    destinations: np.ndarray,
    matrix: np.ndarray,
    layer: str,
    threshold: float,
) -> go.Scatter | None:
    """One trace holding every non-zero flow of a layer as disconnected segments."""
    rows, columns = np.nonzero(np.asarray(matrix) > threshold)
    if len(rows) == 0:
        return None
    x_coords: list[float | None] = []
    y_coords: list[float | None] = []
    hover: list[str | None] = []
    for row, column in zip(rows, columns):
        quantity = float(matrix[row, column])
        for point in (origins[row], destinations[column]):
            x_coords.append(float(point[0]))
            y_coords.append(float(point[1]))
            hover.append(f"{layer}: {quantity:,.1f}")
        x_coords.append(None)
        y_coords.append(None)
        hover.append(None)
    color, label = LAYER_STYLE[layer]
    return go.Scatter(
        x=x_coords,
        y=y_coords,
        mode="lines",
        name=label,
        line={"color": color, "width": 1.2},
        opacity=0.65,
        text=hover,
        hoverinfo="text",
    )


def _nodes_trace(
    points: np.ndarray,
    name: str,
    *,
    symbol: str,
    size: float,
    color: str,
    hover: list[str] | None = None,
    opacity: float = 1.0,
    open_marker: bool = False,
) -> go.Scatter:
    """Marker trace for one set of nodes."""
    points = np.asarray(points, dtype=float)
    marker = {"symbol": symbol, "size": size, "color": color, "opacity": opacity}
    if open_marker:
        marker["line"] = {"width": 1.0, "color": color}
        marker["color"] = "rgba(255,255,255,0.9)"
    return go.Scatter(
        x=points[:, 0],
        y=points[:, 1],
        mode="markers",
        name=name,
        marker=marker,
        text=hover,
        hoverinfo="text" if hover else "name",
    )


def plot_instance(
    instance: Instance,
    solution: Solution | None = None,
    *,
    show_flows: bool = True,
    threshold: float = 1e-6,
    title: str | None = None,
) -> go.Figure:
    """Plot the network and, when given, the flows of ``solution``.

    Parameters
    ----------
    instance:
        Instance to draw (farms, candidate plants and injection points).
    solution:
        Optional solution. Opened plants are highlighted and the flows of the
        four layers are drawn when ``show_flows`` is True.
    threshold:
        Flows below this value are not drawn.
    """
    figure = go.Figure()

    if solution is not None and show_flows:
        layers = (
            ("slurry", instance.g, instance.p1, solution.x1),
            ("dried_product", instance.p1, instance.p2, solution.x2),
            ("methane", instance.p2, instance.i, solution.z1),
            ("fertiliser", instance.p2, instance.g, solution.z2),
        )
        for layer, origins, destinations, matrix in layers:
            trace = _line_trace(origins, destinations, matrix, layer, threshold)
            if trace is not None:
                figure.add_trace(trace)

    farm_hover = [
        f"farm {i}<br>slurry: {production:,.1f}"
        for i, production in enumerate(instance.prod)
    ]
    figure.add_trace(
        _nodes_trace(
            instance.g,
            "farms",
            symbol="circle",
            size=9,
            color="#1f4e79",
            hover=farm_hover,
        )
    )
    figure.add_trace(
        _nodes_trace(
            instance.i,
            "injection points",
            symbol="diamond",
            size=8,
            color="#d62728",
            hover=[f"injection point {s}" for s in range(instance.r)],
        )
    )

    opened_drying = set() if solution is None else set(solution.open_drying)
    opened_methane = set() if solution is None else set(solution.open_methane)
    if solution is None:
        figure.add_trace(
            _nodes_trace(
                instance.p1,
                "drying candidates",
                symbol="square",
                size=8,
                color="#ff7f0e",
                open_marker=True,
            )
        )
        figure.add_trace(
            _nodes_trace(
                instance.p2,
                "biomethane candidates",
                symbol="triangle-up",
                size=8,
                color="#9467bd",
                open_marker=True,
            )
        )
    else:
        opened_1 = [j for j in range(instance.m) if j in opened_drying]
        opened_2 = [k for k in range(instance.l) if k in opened_methane]
        figure.add_trace(
            _nodes_trace(
                instance.p1,
                "closed drying candidates",
                symbol="x",
                size=6,
                color="#c7c7c7",
                opacity=0.7,
            )
        )
        figure.add_trace(
            _nodes_trace(
                instance.p2,
                "closed biomethane candidates",
                symbol="x",
                size=6,
                color="#c7c7c7",
                opacity=0.7,
            )
        )
        if opened_1:
            figure.add_trace(
                _nodes_trace(
                    instance.p1[opened_1],
                    "drying plants opened",
                    symbol="square",
                    size=13,
                    color="#ff7f0e",
                    hover=[f"drying plant {j}" for j in opened_1],
                )
            )
        if opened_2:
            figure.add_trace(
                _nodes_trace(
                    instance.p2[opened_2],
                    "biomethane plants opened",
                    symbol="triangle-up",
                    size=15,
                    color="#9467bd",
                    hover=[f"biomethane plant {k}" for k in opened_2],
                )
            )

    if title is None:
        title = f"Biomethane logistics network ({instance.n} farms)"
        if solution is not None and solution.objective is not None:
            title += f" - objective {solution.objective:,.0f}"
    figure.update_layout(
        title=title,
        template="plotly_white",
        xaxis={"title": None, "showticklabels": False, "showgrid": False},
        yaxis={
            "title": None,
            "showticklabels": False,
            "showgrid": False,
            "scaleanchor": "x",
        },
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
        margin={"l": 20, "r": 20, "t": 80, "b": 20},
    )
    return figure


def save_html(figure: go.Figure, path: str | Path) -> Path:
    """Write ``figure`` to an HTML file that loads plotly.js from a CDN."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.write_html(str(path), include_plotlyjs="cdn")
    return path
