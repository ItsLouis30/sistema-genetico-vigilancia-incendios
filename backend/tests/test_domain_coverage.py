"""Riesgos del contrato y de la cuenta de objetivos únicos."""

import json

import pytest
from pydantic import ValidationError

from backend.core.coverage import build_coverage_matrix, evaluate_chromosome, haversine_km
from backend.core.domain import GAConfig, Scenario, load_preloaded_scenario, manual_scenario


def scenario(*, targets=None, sites=None, k=1, radius=20.0):
    return manual_scenario(
        targets=targets or [{"id": "T1", "latitude": 0.0, "longitude": 0.0}],
        candidate_sites=sites or [{"id": "S1", "latitude": 0.0, "longitude": 0.0}],
        k=k,
        radius_km=radius,
    )


def test_preloaded_and_manual_share_domain_contract():
    preloaded = load_preloaded_scenario()
    manual = scenario()
    assert isinstance(preloaded, Scenario) and isinstance(manual, Scenario)
    assert len(preloaded.targets) == 129
    assert len(preloaded.candidate_sites) == 60
    assert preloaded.mode == "preloaded" and manual.mode == "manual"
    assert preloaded.targets[0].weight == manual.targets[0].weight == 1
    assert len(build_coverage_matrix(preloaded).covered) == len(preloaded.targets)
    # Ambos se pueden serializar al contrato que recibirá el backend HTTP.
    assert {"targets", "candidate_sites", "parameters", "mode"} <= set(preloaded.model_dump())
    assert {"targets", "candidate_sites", "parameters", "mode"} <= set(manual.model_dump())


def test_overlapping_sites_count_target_only_once():
    case = scenario(
        targets=[{"id": "T1", "latitude": 0.0, "longitude": 0.0},
                 {"id": "T2", "latitude": 2.0, "longitude": 2.0}],
        sites=[{"id": "S1", "latitude": 0.0, "longitude": 0.0},
               {"id": "S2", "latitude": 0.0, "longitude": 0.1}],
        k=2, radius=20.0,
    )
    result = evaluate_chromosome(case, build_coverage_matrix(case), [1, 1])
    assert result.fitness == result.covered_count == 1
    assert result.covered_target_ids == ("T1",)
    assert result.uncovered_target_ids == ("T2",)
    assert result.coverage_percentage == 50.0


def test_no_site_near_and_all_targets_covered():
    far = scenario(targets=[{"id": "T1", "latitude": 5.0, "longitude": 5.0}], radius=1.0)
    result_far = evaluate_chromosome(far, build_coverage_matrix(far), [1])
    assert result_far.fitness == 0 and result_far.coverage_percentage == 0

    near = scenario(
        targets=[{"id": "T1", "latitude": 0.0, "longitude": 0.0},
                 {"id": "T2", "latitude": 0.0, "longitude": 0.01}],
        radius=2.0,
    )
    result_near = evaluate_chromosome(near, build_coverage_matrix(near), [1])
    assert result_near.fitness == 2 and result_near.coverage_percentage == 100


def test_k_and_radius_change_results_consistently():
    targets = [{"id": "T1", "latitude": 0.0, "longitude": 0.0},
               {"id": "T2", "latitude": 0.0, "longitude": 1.0}]
    sites = [{"id": "S1", "latitude": 0.0, "longitude": 0.0},
             {"id": "S2", "latitude": 0.0, "longitude": 1.0}]
    one = scenario(targets=targets, sites=sites, k=1, radius=10.0)
    two = scenario(targets=targets, sites=sites, k=2, radius=10.0)
    wide = scenario(targets=targets, sites=sites, k=1, radius=120.0)
    assert evaluate_chromosome(one, build_coverage_matrix(one), [1, 0]).fitness == 1
    assert evaluate_chromosome(two, build_coverage_matrix(two), [1, 1]).fitness == 2
    assert evaluate_chromosome(wide, build_coverage_matrix(wide), [1, 0]).fitness == 2
    with pytest.raises(ValueError, match="matriz de cobertura"):
        evaluate_chromosome(wide, build_coverage_matrix(one), [1, 0])
    moved_sites = [{"id": "S1", "latitude": 1.0, "longitude": 0.0}, sites[1]]
    moved = scenario(targets=targets, sites=moved_sites, k=1, radius=10.0)
    with pytest.raises(ValueError, match="matriz de cobertura"):
        evaluate_chromosome(moved, build_coverage_matrix(one), [1, 0])


@pytest.mark.parametrize("targets,sites,k,radius,message", [
    ([{"id": "T1", "latitude": 91.0, "longitude": 0.0}], None, 1, 5.0, "latitude"),
    ([{"id": "T1", "latitude": 0.0, "longitude": 181.0}], None, 1, 5.0, "longitude"),
    ([{"id": "T1", "latitude": 0.0, "longitude": 0.0}], None, 2, 5.0, "k no puede"),
    ([{"id": "T1", "latitude": 0.0, "longitude": 0.0}], None, 1, 0.0, "radius_km"),
    ([{"id": "T1", "latitude": 0.0, "longitude": 0.0},
      {"id": "T1", "latitude": 0.0, "longitude": 1.0}], None, 1, 5.0, "IDs duplicados"),
    ([{"id": "T1", "latitude": 0.0, "longitude": 0.0},
      {"id": "T2", "latitude": 0.0, "longitude": 0.0}], None, 1, 5.0, "coordenadas duplicadas"),
    ([{"id": "T1", "latitude": float("nan"), "longitude": 0.0}], None, 1, 5.0, "latitude"),
    ([{"id": "T1", "latitude": 0.0, "longitude": 0.0}],
     [{"id": "S1", "latitude": 0.0, "longitude": 0.0},
      {"id": "S2", "latitude": 0.0, "longitude": 0.0}], 1, 5.0, "coordenadas duplicadas"),
])
def test_invalid_scenarios_rejected(targets, sites, k, radius, message):
    with pytest.raises(ValidationError, match=message):
        scenario(targets=targets, sites=sites, k=k, radius=radius)


def test_empty_collections_rejected():
    with pytest.raises(ValidationError, match="targets"):
        manual_scenario(targets=[], candidate_sites=[{"id": "S1", "latitude": 0.0, "longitude": 0.0}], k=1, radius_km=1.0)
    with pytest.raises(ValidationError, match="candidate_sites"):
        manual_scenario(targets=[{"id": "T1", "latitude": 0.0, "longitude": 0.0}], candidate_sites=[], k=1, radius_km=1.0)


@pytest.mark.parametrize("chromosome,message", [
    ([1, 0], "un bit por sitio"),
    ([0], "exactamente k"),
    ([2], "bits enteros"),
    ([True], "bits enteros"),
])
def test_invalid_chromosomes_rejected(chromosome, message):
    case = scenario()
    with pytest.raises(ValueError, match=message):
        evaluate_chromosome(case, build_coverage_matrix(case), chromosome)


def test_ga_config_validation_and_kilometre_scale():
    assert 111 < haversine_km(0.0, 0.0, 0.0, 1.0) < 112
    assert GAConfig().seed == 42
    with pytest.raises(ValidationError, match="tournament_size"):
        GAConfig(population_size=4, tournament_size=5)
    with pytest.raises(ValidationError, match="mutation_probability"):
        GAConfig(mutation_probability=1.1)


def test_preloaded_hash_is_enforced(tmp_path):
    source = load_preloaded_scenario()
    assert source.source_snapshot_id == "minam_amazonas_2024_v1"
    fake = tmp_path / "scenario.json"
    fake.write_text(json.dumps(source.model_dump()), encoding="utf-8")
    (tmp_path / "manifest.json").write_text(
        json.dumps({"artifacts": [{"name": "scenario.json", "sha256": "0" * 64}]}), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="SHA-256"):
        load_preloaded_scenario(fake)
