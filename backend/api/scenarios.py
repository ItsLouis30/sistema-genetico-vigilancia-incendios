"""Carga y trazabilidad de escenarios para solicitudes de la API."""

from __future__ import annotations

import hashlib
import json

from fastapi import HTTPException
from pydantic import ValidationError

from ..core.domain import DEFAULT_SCENARIO, Scenario, load_preloaded_scenario
from .schemas import ScenarioInput, ScenarioTrace


def read_preloaded_manifest() -> tuple[dict, dict]:
    directory = DEFAULT_SCENARIO.parent
    processed_manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    raw_manifest_path = directory.parents[1] / "raw" / "minam_amazonas_2024_v1" / "manifest.json"
    raw_bytes = raw_manifest_path.read_bytes()
    if hashlib.sha256(raw_bytes).hexdigest() != processed_manifest["raw_manifest_sha256"]:
        raise ValueError("El manifiesto original no coincide con el hash del caso procesado")
    return processed_manifest, json.loads(raw_bytes)


def load_scenario(source: ScenarioInput) -> tuple[Scenario, ScenarioTrace]:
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
            processed_manifest, raw_manifest = read_preloaded_manifest()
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
