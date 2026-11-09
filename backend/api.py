"""API local del prototipo: cobertura geométrica, no detección ni riesgo evitado."""

from __future__ import annotations

import hashlib
import json
import math
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, StrictInt, ValidationError, model_validator

from .coverage import build_coverage_matrix
from .domain import (
    DEFAULT_SCENARIO, CandidateSite, GAConfig, Scenario, ScenarioParameters,
    TargetCell, load_preloaded_scenario,
)
from .optimization import (
    OptimizationResult, exhaustive_baseline, genetic_optimize, greedy_baseline,
    random_baseline,
)


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class ScenarioInput(ApiModel):
    mode: Literal["manual", "preloaded"] = "preloaded"
    targets: list[TargetCell] | None = None
    candidate_sites: list[CandidateSite] | None = None
    k: StrictInt | None = Field(default=None, ge=1)
    radius_km: float | None = Field(default=None, gt=0)
    scenario_id: str | None = None

    @model_validator(mode="after")
    def validate_mode(self) -> ScenarioInput:
        if self.mode == "manual":
            if self.targets is None or self.candidate_sites is None or \
               self.k is None or self.radius_km is None:
                raise ValueError("modo manual requiere targets, candidate_sites, k y radius_km")
        elif self.targets is not None or self.candidate_sites is not None or self.scenario_id is not None:
            raise ValueError("modo precargado no admite targets, candidate_sites ni scenario_id")
        return self


class OptimizeRequest(ApiModel):
    scenario: ScenarioInput = Field(default_factory=ScenarioInput)
    ga: GAConfig = Field(default_factory=GAConfig)
    random_samples: StrictInt = Field(default=50, ge=1, le=100_000)


class FourRunsRequest(ApiModel):
    scenario: ScenarioInput = Field(default_factory=ScenarioInput)


class ScenarioTrace(ApiModel):
    scenario_id: str | None
    scenario_sha256: str
    source_snapshot_id: str | None
    source_snapshot_manifest_sha256: str | None
    processed_scenario_sha256: str | None
    data_origin: Literal["user_input", "minam_2024_derived"]
    radius_kind: Literal["experimental"] = "experimental"
    fitness_unit: Literal["distinct_historical_target_cells"] = "distinct_historical_target_cells"


class CoverageSummary(ApiModel):
    target_count: int
    candidate_count: int
    k: int
    radius_km: float
    matrix_rows: int
    matrix_columns: int
    individually_coverable_target_count: int
    unreachable_target_ids: tuple[str, ...]
    targets_within_radius_by_site: dict[str, int]


class PreviewResponse(ApiModel):
    scenario: Scenario
    trace: ScenarioTrace
    coverage_summary: CoverageSummary
    interpretation: str


class OptimizeResponse(ApiModel):
    scenario: Scenario
    trace: ScenarioTrace
    genetic: OptimizationResult
    random: OptimizationResult
    greedy: OptimizationResult
    exact: OptimizationResult | None
    interpretation: str


class ExperimentRun(ApiModel):
    run_number: int
    changed_parameter: str
    result: OptimizationResult


class FourRunsResponse(ApiModel):
    scenario: Scenario
    trace: ScenarioTrace
    runs: tuple[ExperimentRun, ...]
    random: OptimizationResult
    greedy: OptimizationResult
    exact: OptimizationResult | None
    interpretation: str


INTERPRETATION = (
    "Cobertura geométrica de celdas históricas con un radio experimental; "
    "no demuestra visibilidad, detección ni incendios evitados."
)

app = FastAPI(title="Vigilancia exploratoria de incendios — ODS 13", version="0.4.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def _read_preloaded_manifest() -> tuple[dict, dict]:
    directory = DEFAULT_SCENARIO.parent
    processed_manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    raw_manifest_path = directory.parents[1] / "raw" / "minam_amazonas_2024_v1" / "manifest.json"
    raw_bytes = raw_manifest_path.read_bytes()
    if hashlib.sha256(raw_bytes).hexdigest() != processed_manifest["raw_manifest_sha256"]:
        raise ValueError("El manifiesto original no coincide con el hash del caso procesado")
    return processed_manifest, json.loads(raw_bytes)


def _load_scenario(source: ScenarioInput) -> tuple[Scenario, ScenarioTrace]:
    if source.mode == "manual":
        try:
            scenario = Scenario.model_validate({
                "mode": "manual",
                "scenario_id": source.scenario_id,
                "targets": [target.model_dump() for target in source.targets or []],
                "candidate_sites": [site.model_dump() for site in source.candidate_sites or []],
                "parameters": {"k": source.k, "radius_km": source.radius_km},
            })
        except ValidationError as error:
            raise HTTPException(status_code=422, detail=error.errors(
                include_context=False, include_url=False)) from error
        trace_data = {
            "data_origin": "user_input",
            "source_snapshot_id": None,
            "source_snapshot_manifest_sha256": None,
            "processed_scenario_sha256": None,
        }
    else:
        try:
            frozen = load_preloaded_scenario()
            processed_manifest, raw_manifest = _read_preloaded_manifest()
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
            raise HTTPException(status_code=503, detail=f"Caso precargado no disponible: {error}") from error
        data = frozen.model_dump()
        data["parameters"]["k"] = source.k if source.k is not None else frozen.parameters.k
        data["parameters"]["radius_km"] = (
            source.radius_km if source.radius_km is not None else frozen.parameters.radius_km
        )
        try:
            scenario = Scenario.model_validate(data)
        except ValidationError as error:
            raise HTTPException(status_code=422, detail=error.errors(
                include_context=False, include_url=False)) from error
        trace_data = {
            "data_origin": "minam_2024_derived",
            "source_snapshot_id": raw_manifest["snapshot_id"],
            "source_snapshot_manifest_sha256": processed_manifest["raw_manifest_sha256"],
            "processed_scenario_sha256": next(
                item["sha256"] for item in processed_manifest["artifacts"]
                if item["name"] == DEFAULT_SCENARIO.name
            ),
        }
    canonical = json.dumps(scenario.model_dump(mode="json"), sort_keys=True,
                           ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return scenario, ScenarioTrace(
        scenario_id=scenario.scenario_id,
        scenario_sha256=hashlib.sha256(canonical).hexdigest(),
        **trace_data,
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
    scenario, trace = _load_scenario(ScenarioInput())
    processed, raw = _read_preloaded_manifest()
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
    scenario, trace = _load_scenario(source)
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
    scenario, trace = _load_scenario(request.scenario)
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
    scenario, trace = _load_scenario(request.scenario)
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
