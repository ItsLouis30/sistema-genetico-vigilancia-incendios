"""Grafo bipartito derivado exclusivamente de la matriz de cobertura."""

from __future__ import annotations

import math
from typing import Literal, TypeAlias

import networkx as nx

from .coverage import CoverageMatrix

NodeKind: TypeAlias = Literal["site", "target"]
GraphNode: TypeAlias = tuple[NodeKind, str]


def site_node(site_id: str) -> GraphNode:
    return ("site", site_id)


def target_node(target_id: str) -> GraphNode:
    return ("target", target_id)


def _check_matrix_shape(matrix: CoverageMatrix) -> None:
    rows, columns = len(matrix.target_ids), len(matrix.site_ids)
    if not math.isfinite(matrix.radius_km) or matrix.radius_km <= 0 or \
       rows < 1 or columns < 1 or \
       len(set(matrix.target_ids)) != rows or len(set(matrix.site_ids)) != columns or \
       len(matrix.target_positions) != rows or len(matrix.site_positions) != columns or \
       len(matrix.covered) != rows or len(matrix.distances_km) != rows:
        raise ValueError("la matriz de cobertura tiene IDs o dimensiones incoherentes")
    for covered_row, distance_row in zip(matrix.covered, matrix.distances_km):
        if len(covered_row) != columns or len(distance_row) != columns:
            raise ValueError("la matriz de cobertura tiene dimensiones incoherentes")
        if any(type(value) is not bool for value in covered_row):
            raise ValueError("la matriz de cobertura debe contener valores booleanos")
        if any(not math.isfinite(distance) or distance < 0 for distance in distance_row):
            raise ValueError("la matriz contiene distancias inválidas")
        if any(covered != (distance <= matrix.radius_km)
               for covered, distance in zip(covered_row, distance_row)):
            raise ValueError("la matriz contiene cobertura incoherente con radio y distancias")


def build_coverage_graph(matrix: CoverageMatrix) -> nx.Graph:
    """Crea una arista por cada `True` de a_ij; no recalcula distancias."""
    _check_matrix_shape(matrix)
    graph = nx.Graph(radius_km=matrix.radius_km, source="coverage_matrix")
    for site_id, (latitude, longitude) in zip(matrix.site_ids, matrix.site_positions):
        graph.add_node(site_node(site_id), bipartite=0, kind="site", id=site_id,
                       latitude=latitude, longitude=longitude)
    for target_id, (latitude, longitude) in zip(matrix.target_ids, matrix.target_positions):
        graph.add_node(target_node(target_id), bipartite=1, kind="target", id=target_id,
                       latitude=latitude, longitude=longitude)
    for i, target_id in enumerate(matrix.target_ids):
        for j, site_id in enumerate(matrix.site_ids):
            if matrix.covered[i][j]:
                graph.add_edge(site_node(site_id), target_node(target_id),
                               distance_km=matrix.distances_km[i][j])
    return graph


def verify_graph_matches_matrix(graph: nx.Graph, matrix: CoverageMatrix) -> None:
    """Falla si algún vecino, arista, posición o distancia discrepa de la matriz."""
    _check_matrix_shape(matrix)
    expected_nodes = {site_node(site_id) for site_id in matrix.site_ids} | \
                     {target_node(target_id) for target_id in matrix.target_ids}
    if graph.is_directed() or graph.is_multigraph() or set(graph.nodes) != expected_nodes or \
       graph.graph.get("radius_km") != matrix.radius_km:
        raise ValueError("el grafo no coincide con los nodos o el radio de la matriz")
    if any(left[0] == right[0] for left, right in graph.edges):
        raise ValueError("el grafo contiene una arista dentro del mismo conjunto")
    for j, site_id in enumerate(matrix.site_ids):
        node = site_node(site_id)
        if graph.nodes[node].get("bipartite") != 0 or \
           (graph.nodes[node].get("latitude"), graph.nodes[node].get("longitude")) != matrix.site_positions[j]:
            raise ValueError(f"sitio {site_id} incoherente con la matriz")
        expected_neighbors = {target_node(target_id) for i, target_id in enumerate(matrix.target_ids)
                              if matrix.covered[i][j]}
        if set(graph.neighbors(node)) != expected_neighbors:
            raise ValueError(f"vecinos de {site_id} no coinciden con la matriz")
        for i, target_id in enumerate(matrix.target_ids):
            if matrix.covered[i][j] and graph.edges[node, target_node(target_id)].get("distance_km") != \
               matrix.distances_km[i][j]:
                raise ValueError(f"distancia de arista {site_id}-{target_id} incoherente")
    for i, target_id in enumerate(matrix.target_ids):
        node = target_node(target_id)
        if graph.nodes[node].get("bipartite") != 1 or \
           (graph.nodes[node].get("latitude"), graph.nodes[node].get("longitude")) != matrix.target_positions[i]:
            raise ValueError(f"celda {target_id} incoherente con la matriz")
