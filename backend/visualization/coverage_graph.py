"""Diagrama bipartito didáctico; el mapa geográfico corresponde al frontend."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import networkx as nx
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from ..core.coverage import CoverageMatrix, evaluate_chromosome
from ..core.domain import Scenario
from ..core.graph import build_coverage_graph, site_node, target_node


def plot_coverage_graph(scenario: Scenario, matrix: CoverageMatrix,
                        chromosome: Sequence[int], *, max_nodes: int = 40,
                        max_edges: int = 120) -> Figure:
    """Muestra sitios seleccionados y celdas cubiertas sin cambiar el fitness."""
    result = evaluate_chromosome(scenario, matrix, chromosome)
    graph = build_coverage_graph(matrix)
    if graph.number_of_nodes() > max_nodes or graph.number_of_edges() > max_edges:
        raise ValueError("grafo demasiado grande para el diagrama; use el mapa geográfico")

    sites = [site_node(site_id) for site_id in matrix.site_ids]
    targets = [target_node(target_id) for target_id in matrix.target_ids]
    selected_ids = set(result.selected_site_ids)
    covered_ids = set(result.covered_target_ids)
    positions = {
        **{node: (0, 1 - (index + 1) / (len(sites) + 1)) for index, node in enumerate(sites)},
        **{node: (1, 1 - (index + 1) / (len(targets) + 1)) for index, node in enumerate(targets)},
    }
    selected_edges = [edge for edge in graph.edges
                      if (edge[0][1] if edge[0][0] == "site" else edge[1][1]) in selected_ids]
    selected_edge_set = {frozenset(edge) for edge in selected_edges}
    other_edges = [edge for edge in graph.edges if frozenset(edge) not in selected_edge_set]

    figure = Figure(figsize=(9, max(4.5, 0.35 * max(len(sites), len(targets)) + 1.5)))
    FigureCanvasAgg(figure)
    axis = figure.subplots()
    nx.draw_networkx_edges(graph, positions, edgelist=other_edges, ax=axis,
                           edge_color="#cbd5e1", alpha=0.55, width=1.0)
    nx.draw_networkx_edges(graph, positions, edgelist=selected_edges, ax=axis,
                           edge_color="#15803d", alpha=0.85, width=2.0)
    nx.draw_networkx_nodes(graph, positions, nodelist=sites, ax=axis, node_shape="s",
                           node_color=["#15803d" if node[1] in selected_ids else "#94a3b8"
                                       for node in sites], node_size=800)
    nx.draw_networkx_nodes(graph, positions, nodelist=targets, ax=axis, node_shape="o",
                           node_color=["#f59e0b" if node[1] in covered_ids else "#e2e8f0"
                                       for node in targets], node_size=650)
    nx.draw_networkx_labels(graph, positions, labels={node: node[1] for node in graph.nodes},
                            ax=axis, font_size=8, font_color="#0f172a")
    axis.set_xlim(-0.18, 1.18)
    axis.set_ylim(-0.08, 1.12)
    axis.text(0, 1.07, "Sitios candidatos", ha="center", weight="bold")
    axis.text(1, 1.07, "Celdas históricas", ha="center", weight="bold")
    axis.set_title(f"Cobertura geométrica: {result.covered_count}/{result.total_targets} celdas · "
                   f"K={scenario.parameters.k} · r={scenario.parameters.radius_km:g} km")
    axis.legend(handles=[
        Line2D([0], [0], marker="s", color="w", markerfacecolor="#15803d", markersize=10,
               label="Sitio seleccionado"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#f59e0b", markersize=10,
               label="Celda cubierta"),
        Line2D([0], [0], color="#15803d", linewidth=2, label="Cobertura por sitio seleccionado"),
    ], loc="lower center", bbox_to_anchor=(0.5, -0.08), ncol=3, fontsize=8)
    axis.axis("off")
    figure.tight_layout()
    return figure


def save_coverage_graph(scenario: Scenario, matrix: CoverageMatrix,
                        chromosome: Sequence[int], output_path: str | Path, *,
                        max_nodes: int = 40, max_edges: int = 120) -> Path:
    """Guarda PNG/SVG/PDF según la extensión indicada por Matplotlib."""
    path = Path(output_path)
    figure = plot_coverage_graph(scenario, matrix, chromosome,
                                 max_nodes=max_nodes, max_edges=max_edges)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=170, bbox_inches="tight")
    return path
