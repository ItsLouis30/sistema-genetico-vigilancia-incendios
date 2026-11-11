"""Contratos de entrada y salida de la API, separados del dominio."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

from ..core.domain import CandidateSite, GAConfig, Scenario, TargetCell
from ..core.optimization import OptimizationResult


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


class HistoricalRecord(ApiModel):
    object_id: int
    latitude: float
    longitude: float
    recorded_date: str | None


class HistoricalRecordsResponse(ApiModel):
    source_snapshot_id: str
    source: Literal["MINAM"] = "MINAM"
    year: Literal[2024] = 2024
    coordinate_system: Literal["WGS84"] = "WGS84"
    records: tuple[HistoricalRecord, ...]
    note: str


class GraphNodeView(ApiModel):
    key: str
    id: str
    kind: Literal["site", "target"]


class GraphEdgeView(ApiModel):
    site_id: str
    target_id: str


class GraphPreviewResponse(ApiModel):
    available: bool
    node_count: int
    edge_count: int
    nodes: tuple[GraphNodeView, ...]
    edges: tuple[GraphEdgeView, ...]
    reason: str | None
    note: str


INTERPRETATION = (
    "Cobertura geométrica de celdas históricas con un radio experimental; "
    "no demuestra visibilidad, detección ni incendios evitados."
)
