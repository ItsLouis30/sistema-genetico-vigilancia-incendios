"""Rutas FastAPI del prototipo: cobertura geométrica, no detección."""

from __future__ import annotations

import math
import hashlib
import json

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from ..core.coverage import build_coverage_matrix
from ..core.domain import GAConfig, Scenario
from ..core.graph import build_coverage_graph, verify_graph_matches_matrix
from ..core.optimization import (
    OptimizationResult, exhaustive_baseline, genetic_optimize, greedy_baseline,
    random_baseline,
)
from .scenarios import load_scenario, read_preloaded_manifest
from .schemas import (
    CoverageSummary, ExperimentRun, FourRunsRequest, FourRunsResponse,
    GraphEdgeView, GraphNodeView, GraphPreviewResponse, HistoricalRecord,
    HistoricalRecordsResponse, INTERPRETATION, OptimizeRequest, OptimizeResponse,
    PreviewResponse, ScenarioInput,
)
from ..core.domain import DEFAULT_SCENARIO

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


@app.get("/api/v1/datasets/records", response_model=HistoricalRecordsResponse)
def historical_records() -> HistoricalRecordsResponse:
    try:
        _, raw = read_preloaded_manifest()
        path = DEFAULT_SCENARIO.parents[2] / "raw" / "minam_amazonas_2024_v1" / "page_0000.json"
        content = path.read_bytes()
        entry = next(item for item in raw["files"] if item["name"] == path.name)
        if hashlib.sha256(content).hexdigest() != entry["sha256"]:
            raise ValueError("La página de registros no coincide con el manifiesto original")
        features = json.loads(content)["features"]
    except (OSError, ValueError, KeyError, StopIteration, json.JSONDecodeError) as error:
        raise HTTPException(status_code=503, detail=f"Registros históricos no disponibles: {error}") from error
    return HistoricalRecordsResponse(
        source_snapshot_id=raw["snapshot_id"],
        records=tuple(HistoricalRecord(
            object_id=feature["attributes"]["OBJECTID"],
            latitude=feature["geometry"]["y"],
            longitude=feature["geometry"]["x"],
            recorded_date=feature["attributes"].get("FEC_EMERGE"),
        ) for feature in features),
        note="Registros históricos; no representan necesariamente incendios independientes.",
    )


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


@app.post("/api/v1/scenarios/graph", response_model=GraphPreviewResponse)
def graph_preview(source: ScenarioInput) -> GraphPreviewResponse:
    scenario, _ = load_scenario(source)
    matrix = build_coverage_matrix(scenario)
    graph = build_coverage_graph(matrix)
    verify_graph_matches_matrix(graph, matrix)
    readable = graph.number_of_nodes() <= 40 and graph.number_of_edges() <= 120
    return GraphPreviewResponse(
        available=readable,
        node_count=graph.number_of_nodes(),
        edge_count=graph.number_of_edges(),
        nodes=tuple(GraphNodeView(key=f"{kind}:{identifier}", id=identifier, kind=kind)
                    for kind, identifier in graph.nodes) if readable else (),
        edges=tuple(GraphEdgeView(site_id=left[1] if left[0] == "site" else right[1],
                                  target_id=right[1] if right[0] == "target" else left[1])
                    for left, right in graph.edges) if readable else (),
        reason=None if readable else "El grafo completo es demasiado denso; use el mapa geográfico.",
        note="Aristas derivadas de la matriz de cobertura, sin nuevos cálculos geográficos.",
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
