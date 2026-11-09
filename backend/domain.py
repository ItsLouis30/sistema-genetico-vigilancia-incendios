"""Contrato común para escenarios precargados y manuales (distancias en km)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Position(StrictModel):
    id: str = Field(min_length=1)
    latitude: float = Field(ge=-90, le=90, description="Latitud en grados WGS84")
    longitude: float = Field(ge=-180, le=180, description="Longitud en grados WGS84")

    @field_validator("id")
    @classmethod
    def clean_id(cls, value: str) -> str:
        if value != value.strip() or any(character.isspace() for character in value):
            raise ValueError("id debe ser estable y no contener espacios")
        return value


class TargetCell(Position):
    weight: Literal[1] = 1  # v1: el fitness cuenta celdas, no pondera peligro.
    data_kind: Literal["manual", "derived_from_observed_records"] = "manual"
    grid_index: tuple[StrictInt, StrictInt] | None = None
    source_objectids: list[StrictInt] | None = None


class CandidateSite(Position):
    data_kind: Literal["manual", "experimental_candidate"] = "manual"
    derived_from_target_id: str | None = None
    site_feasibility: Literal["not_validated"] | None = None


class ScenarioParameters(StrictModel):
    k: StrictInt = Field(ge=1, description="Cantidad exacta de sitios a seleccionar")
    radius_km: float = Field(gt=0, description="Radio geométrico experimental en kilómetros")
    cell_size_km: float | None = Field(default=None, gt=0, description="Tamaño aproximado de celda en kilómetros")


class GAConfig(StrictModel):
    population_size: StrictInt = Field(default=50, ge=4)
    generations: StrictInt = Field(default=100, ge=1)
    mutation_probability: float = Field(default=0.02, ge=0, le=1, description="Probabilidad bit-flip por gen")
    crossover_probability: float = Field(default=0.8, ge=0, le=1)
    seed: StrictInt = Field(default=42, ge=0)
    tournament_size: StrictInt = Field(default=3, ge=2)
    elite_count: StrictInt = Field(default=2, ge=1)

    @model_validator(mode="after")
    def validate_population(self) -> GAConfig:
        if self.tournament_size > self.population_size:
            raise ValueError("tournament_size no puede superar population_size")
        if self.elite_count >= self.population_size:
            raise ValueError("elite_count debe ser menor que population_size")
        return self


class Scenario(StrictModel):
    schema_version: Literal["1.0.0"] = "1.0.0"
    mode: Literal["manual", "preloaded"]
    targets: list[TargetCell] = Field(min_length=1)
    candidate_sites: list[CandidateSite] = Field(min_length=1)
    parameters: ScenarioParameters
    scenario_id: str | None = None
    region: str | None = None
    derivation: dict | None = None
    source_snapshot_id: str | None = None
    source_query: str | None = None
    observed_record_count: StrictInt | None = None

    @model_validator(mode="after")
    def validate_scenario(self) -> Scenario:
        if self.parameters.k > len(self.candidate_sites):
            raise ValueError("k no puede superar el número de sitios candidatos")
        for name, items in (("targets", self.targets), ("candidate_sites", self.candidate_sites)):
            identifiers = [item.id for item in items]
            if len(identifiers) != len(set(identifiers)):
                raise ValueError(f"{name} contiene IDs duplicados")
            coordinates = [(item.latitude, item.longitude) for item in items]
            if len(coordinates) != len(set(coordinates)):
                raise ValueError(f"{name} contiene coordenadas duplicadas")
        if self.mode == "manual":
            if any(target.data_kind != "manual" for target in self.targets):
                raise ValueError("targets manuales deben declararse manuales")
            if any(site.data_kind != "manual" for site in self.candidate_sites):
                raise ValueError("sitios manuales deben declararse manuales")
        else:
            if not self.source_snapshot_id:
                raise ValueError("un escenario precargado requiere source_snapshot_id")
            if any(target.data_kind != "derived_from_observed_records" for target in self.targets):
                raise ValueError("targets precargados deben indicar procedencia derivada")
            if any(site.data_kind != "experimental_candidate" for site in self.candidate_sites):
                raise ValueError("candidatas precargadas deben indicar carácter experimental")
            target_ids = {target.id for target in self.targets}
            if any(site.derived_from_target_id not in target_ids for site in self.candidate_sites):
                raise ValueError("una candidata hace referencia a una celda inexistente")
        return self


DEFAULT_SCENARIO = (
    Path(__file__).resolve().parents[1] / "data" / "processed"
    / "amazonas_2024_cells10km_candidates60_v1" / "scenario.json"
)


def load_preloaded_scenario(path: Path = DEFAULT_SCENARIO) -> Scenario:
    """Carga sin red y comprueba el hash guardado de la versión procesada."""
    content = path.read_bytes()
    manifest = json.loads((path.parent / "manifest.json").read_text(encoding="utf-8"))
    entry = next((item for item in manifest["artifacts"] if item["name"] == path.name), None)
    if entry is None or hashlib.sha256(content).hexdigest() != entry["sha256"]:
        raise ValueError("El escenario precargado no coincide con su manifiesto SHA-256")
    return Scenario.model_validate_json(content)


def manual_scenario(*, targets: list[dict], candidate_sites: list[dict], k: int,
                    radius_km: float, scenario_id: str | None = None) -> Scenario:
    """Normaliza entradas manuales al mismo modelo que el caso precargado."""
    return Scenario.model_validate({
        "mode": "manual",
        "scenario_id": scenario_id,
        "targets": targets,
        "candidate_sites": candidate_sites,
        "parameters": {"k": k, "radius_km": radius_km},
    })
