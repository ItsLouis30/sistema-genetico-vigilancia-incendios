"""El grafo es una vista exacta de a_ij, también con IDs repetidos entre conjuntos."""

import networkx as nx
import pytest

from backend.core.coverage import build_coverage_matrix, evaluate_chromosome
from backend.core.domain import load_preloaded_scenario, manual_scenario
from backend.core.graph import (
    build_coverage_graph, site_node, target_node, verify_graph_matches_matrix,
)
from backend.visualization.coverage_graph import plot_coverage_graph, save_coverage_graph


def small_case():
    scenario = manual_scenario(
        targets=[
            {"id": "A", "latitude": 0.0, "longitude": 0.0},
            {"id": "B", "latitude": 0.0, "longitude": 0.06},
            {"id": "C", "latitude": 2.0, "longitude": 2.0},
        ],
        candidate_sites=[
            {"id": "A", "latitude": 0.0, "longitude": 0.01},
            {"id": "S2", "latitude": 0.0, "longitude": 0.07},
        ],
        k=1,
        radius_km=5.0,
    )
    return scenario, build_coverage_matrix(scenario)


def test_graph_neighbors_are_exactly_matrix_columns():
    _, matrix = small_case()
    graph = build_coverage_graph(matrix)
    verify_graph_matches_matrix(graph, matrix)
    assert nx.is_bipartite(graph)
    assert graph.number_of_nodes() == len(matrix.site_ids) + len(matrix.target_ids) == 5
    assert graph.number_of_edges() == sum(sum(row) for row in matrix.covered) == 2
    assert site_node("A") != target_node("A")
    for j, site_id in enumerate(matrix.site_ids):
        expected = {target_node(matrix.target_ids[i]) for i in range(len(matrix.target_ids))
                    if matrix.covered[i][j]}
        assert set(graph.neighbors(site_node(site_id))) == expected
        for i, target_id in enumerate(matrix.target_ids):
            if matrix.covered[i][j]:
                assert graph.edges[site_node(site_id), target_node(target_id)]["distance_km"] == \
                       matrix.distances_km[i][j]
    assert target_node("C") in graph and graph.degree[target_node("C")] == 0


def test_graph_detects_missing_and_extra_edges():
    _, matrix = small_case()
    graph = build_coverage_graph(matrix)
    graph.remove_edge(site_node("A"), target_node("A"))
    with pytest.raises(ValueError, match="vecinos"):
        verify_graph_matches_matrix(graph, matrix)
    graph = build_coverage_graph(matrix)
    graph.add_edge(site_node("A"), target_node("C"))
    with pytest.raises(ValueError, match="vecinos"):
        verify_graph_matches_matrix(graph, matrix)
    graph = build_coverage_graph(matrix)
    graph.add_edge(target_node("A"), target_node("B"))
    with pytest.raises(ValueError, match="mismo conjunto"):
        verify_graph_matches_matrix(graph, matrix)


def test_visualization_marks_solution_and_saves_small_case(tmp_path):
    scenario, matrix = small_case()
    chromosome = (1, 0)
    result = evaluate_chromosome(scenario, matrix, chromosome)
    assert result.covered_target_ids == ("A",)
    figure = plot_coverage_graph(scenario, matrix, chromosome)
    assert "1/3 celdas" in figure.axes[0].get_title()
    output = save_coverage_graph(scenario, matrix, chromosome, tmp_path / "grafo.png")
    assert output.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert output.stat().st_size > 5_000


def test_large_case_builds_graph_but_rejects_unreadable_diagram():
    scenario = load_preloaded_scenario()
    matrix = build_coverage_matrix(scenario)
    graph = build_coverage_graph(matrix)
    verify_graph_matches_matrix(graph, matrix)
    assert graph.number_of_nodes() == 189
    assert graph.number_of_edges() == sum(sum(row) for row in matrix.covered)
    chromosome = tuple(int(index < scenario.parameters.k)
                       for index in range(len(scenario.candidate_sites)))
    with pytest.raises(ValueError, match="use el mapa geográfico"):
        plot_coverage_graph(scenario, matrix, chromosome)
