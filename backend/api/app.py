"""Rutas FastAPI del prototipo: cobertura geométrica, no detección."""

from __future__ import annotations

import math

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..core.coverage import build_coverage_matrix
from ..core.domain import GAConfig, Scenario
from ..core.optimization import (
    OptimizationResult, exhaustive_baseline, genetic_optimize, greedy_baseline,
    random_baseline,
)
from .scenarios import load_scenario, read_preloaded_manifest
from .schemas import (
    CoverageSummary, ExperimentRun, FourRunsRequest, FourRunsResponse,
    INTERPRETATION, OptimizeRequest, OptimizeResponse, PreviewResponse,
    ScenarioInput,
)

app = FastAPI(title="Vigilancia exploratoria de incendios — ODS 13", version="0.4.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def _exact_if_small(scenario: Scenario, matrix) -> OptimizationResult | None:
    if math.comb(len(scenario.candidate_sites), scenario.parameters.k) <= 100_000:
        return exhaustive_baseline(scenario, matrix)
    return None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/datasets")
def datasets() -> dict:
    scenario, trace = load_scenario(ScenarioInput())
    processed, raw = read_preloaded_manifest()
    return {
        "datasets": [{
            "id": scenario.scenario_id,
            "region": scenario.region,
            "publisher": raw["publisher"],
            "retrieved_at_utc": raw["retrieved_at_utc"],
            "catalog_url": raw["catalog_url"],
            "license_note": raw["catalog_license_label"],
            "observed_record_count": scenario.observed_record_count,
            "target_count": len(scenario.targets),
            "candidate_count": len(scenario.candidate_sites),
            "default_parameters": scenario.parameters.model_dump(),
            "trace": trace.model_dump(),
            "processed_manifest_raw_hash": processed["raw_manifest_sha256"],
            "candidate_kind": "experimental; feasibility not validated",
        }]
    }


@app.post("/api/v1/scenarios/preview", response_model=PreviewResponse)
def preview(source: ScenarioInput) -> PreviewResponse:
    scenario, trace = load_scenario(source)
    matrix = build_coverage_matrix(scenario)
    reachable = tuple(any(row) for row in matrix.covered)
    return PreviewResponse(
        scenario=scenario,
        trace=trace,
        coverage_summary=CoverageSummary(
            target_count=len(scenario.targets),
            candidate_count=len(scenario.candidate_sites),
            k=scenario.parameters.k,
            radius_km=scenario.parameters.radius_km,
            matrix_rows=len(matrix.target_ids),
            matrix_columns=len(matrix.site_ids),
            individually_coverable_target_count=sum(reachable),
            unreachable_target_ids=tuple(target_id for target_id, can_reach
                                         in zip(matrix.target_ids, reachable) if not can_reach),
            targets_within_radius_by_site={
                site_id: sum(row[j] for row in matrix.covered)
                for j, site_id in enumerate(matrix.site_ids)
            },
        ),
        interpretation=INTERPRETATION,
    )


@app.post("/api/v1/optimize", response_model=OptimizeResponse)
def optimize(request: OptimizeRequest) -> OptimizeResponse:
    scenario, trace = load_scenario(request.scenario)
    matrix = build_coverage_matrix(scenario)
    return OptimizeResponse(
        scenario=scenario,
        trace=trace,
        genetic=genetic_optimize(scenario, matrix, request.ga),
        random=random_baseline(scenario, matrix, samples=request.random_samples,
                               seed=request.ga.seed),
        greedy=greedy_baseline(scenario, matrix),
        exact=_exact_if_small(scenario, matrix),
        interpretation=INTERPRETATION,
    )


@app.post("/api/v1/experiments/four-runs", response_model=FourRunsResponse)
def four_runs(request: FourRunsRequest) -> FourRunsResponse:
    scenario, trace = load_scenario(request.scenario)
    matrix = build_coverage_matrix(scenario)
    settings = (
        (1, "base", GAConfig(population_size=50, generations=100, mutation_probability=0.02, seed=42)),
        (2, "population_size", GAConfig(population_size=100, generations=100, mutation_probability=0.02, seed=42)),
        (3, "mutation_probability", GAConfig(population_size=50, generations=100, mutation_probability=0.05, seed=42)),
        (4, "generations", GAConfig(population_size=50, generations=300, mutation_probability=0.02, seed=42)),
    )
    runs = tuple(ExperimentRun(run_number=number, changed_parameter=parameter,
                               result=genetic_optimize(scenario, matrix, config))
                 for number, parameter, config in settings)
    return FourRunsResponse(
        scenario=scenario,
        trace=trace,
        runs=runs,
        random=random_baseline(scenario, matrix, samples=50, seed=42),
        greedy=greedy_baseline(scenario, matrix),
        exact=_exact_if_small(scenario, matrix),
        interpretation=INTERPRETATION,
    )
