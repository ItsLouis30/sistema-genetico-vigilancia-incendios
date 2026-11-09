"""Distancia y cobertura geométrica; no modela visibilidad ni detección."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from pydantic import BaseModel, ConfigDict, Field

from .domain import Scenario


def haversine_km(latitude_a: float, longitude_a: float,
                 latitude_b: float, longitude_b: float) -> float:
    """Distancia de círculo máximo sobre esfera de radio medio 6371.0088 km."""
    phi_a, phi_b = math.radians(latitude_a), math.radians(latitude_b)
    d_phi = phi_b - phi_a
    d_lambda = math.radians(longitude_b - longitude_a)
    h = math.sin(d_phi / 2) ** 2 + math.cos(phi_a) * math.cos(phi_b) * math.sin(d_lambda / 2) ** 2
    return 2 * 6371.0088 * math.asin(min(1.0, math.sqrt(h)))


@dataclass(frozen=True)
class CoverageMatrix:
    target_ids: tuple[str, ...]
    site_ids: tuple[str, ...]
    target_positions: tuple[tuple[float, float], ...]
    site_positions: tuple[tuple[float, float], ...]
    radius_km: float
    distances_km: tuple[tuple[float, ...], ...]  # [objetivo][sitio]
    covered: tuple[tuple[bool, ...], ...]  # a_ij


class CoverageResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    selected_site_ids: tuple[str, ...]
    covered_target_ids: tuple[str, ...]
    uncovered_target_ids: tuple[str, ...]
    covered_count: int = Field(ge=0)
    total_targets: int = Field(ge=1)
    coverage_percentage: float = Field(ge=0, le=100)
    fitness: int = Field(ge=0, description="Cantidad de celdas objetivo distintas cubiertas")


def build_coverage_matrix(scenario: Scenario) -> CoverageMatrix:
    distances = tuple(tuple(
        haversine_km(target.latitude, target.longitude, site.latitude, site.longitude)
        for site in scenario.candidate_sites
    ) for target in scenario.targets)
    covered = tuple(tuple(distance <= scenario.parameters.radius_km for distance in row)
                    for row in distances)
    return CoverageMatrix(
        target_ids=tuple(target.id for target in scenario.targets),
        site_ids=tuple(site.id for site in scenario.candidate_sites),
        target_positions=tuple((target.latitude, target.longitude) for target in scenario.targets),
        site_positions=tuple((site.latitude, site.longitude) for site in scenario.candidate_sites),
        radius_km=scenario.parameters.radius_km,
        distances_km=distances,
        covered=covered,
    )


def evaluate_chromosome(scenario: Scenario, matrix: CoverageMatrix,
                        chromosome: Sequence[int]) -> CoverageResult:
    """Evalúa una selección factible de exactamente K bits, sin doble conteo."""
    if matrix.target_ids != tuple(target.id for target in scenario.targets) or \
       matrix.site_ids != tuple(site.id for site in scenario.candidate_sites) or \
       matrix.target_positions != tuple((target.latitude, target.longitude) for target in scenario.targets) or \
       matrix.site_positions != tuple((site.latitude, site.longitude) for site in scenario.candidate_sites) or \
       matrix.radius_km != scenario.parameters.radius_km:
        raise ValueError("la matriz de cobertura no corresponde al escenario")
    if len(chromosome) != len(matrix.site_ids):
        raise ValueError("el cromosoma debe tener un bit por sitio candidato")
    if any(type(bit) is not int or bit not in (0, 1) for bit in chromosome):
        raise ValueError("el cromosoma solo admite bits enteros 0 o 1")
    selected = tuple(j for j, bit in enumerate(chromosome) if bit == 1)
    if len(selected) != scenario.parameters.k:
        raise ValueError("el cromosoma debe seleccionar exactamente k sitios")
    covered = tuple(target_id for i, target_id in enumerate(matrix.target_ids)
                    if any(matrix.covered[i][j] for j in selected))
    covered_set = set(covered)
    uncovered = tuple(target_id for target_id in matrix.target_ids if target_id not in covered_set)
    count = len(covered)
    return CoverageResult(
        selected_site_ids=tuple(matrix.site_ids[j] for j in selected),
        covered_target_ids=covered,
        uncovered_target_ids=uncovered,
        covered_count=count,
        total_targets=len(matrix.target_ids),
        coverage_percentage=100 * count / len(matrix.target_ids),
        fitness=count,
    )
