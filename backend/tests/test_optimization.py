"""Comparación con óptimo exacto y conservación de factibilidad del AG."""

import random

import pytest

from backend.core.coverage import build_coverage_matrix, evaluate_chromosome
from backend.core.domain import GAConfig, load_preloaded_scenario, manual_scenario
from backend.core.optimization import (
    _next_generation,
    bit_flip_mutation,
    exhaustive_baseline,
    genetic_optimize,
    greedy_baseline,
    one_point_crossover,
    random_baseline,
    random_chromosome,
    repair_cardinality,
)


def small_case():
    # T1 y T2 se solapan en S1/S2; T3 solo está cerca de S3.
    scenario = manual_scenario(
        targets=[
            {"id": "T1", "latitude": 0.0, "longitude": 0.0},
            {"id": "T2", "latitude": 0.0, "longitude": 0.08},
            {"id": "T3", "latitude": 0.0, "longitude": 1.0},
        ],
        candidate_sites=[
            {"id": "S1", "latitude": 0.0, "longitude": 0.01},
            {"id": "S2", "latitude": 0.0, "longitude": 0.09},
            {"id": "S3", "latitude": 0.0, "longitude": 1.01},
        ],
        k=2,
        radius_km=12.0,
    )
    return scenario, build_coverage_matrix(scenario)


def test_baselines_against_exact_optimum():
    scenario, matrix = small_case()
    random_result = random_baseline(scenario, matrix, samples=15, seed=9)
    greedy = greedy_baseline(scenario, matrix)
    exact = exhaustive_baseline(scenario, matrix)
    assert exact.evaluations == 3
    assert exact.coverage.fitness == greedy.coverage.fitness == 3
    assert exact.coverage.fitness >= random_result.coverage.fitness
    for result in (random_result, greedy, exact):
        assert sum(result.chromosome) == 2
        assert result.coverage.fitness == evaluate_chromosome(scenario, matrix, result.chromosome).fitness


def test_exact_limit_is_enforced_before_enumeration():
    scenario, matrix = small_case()
    with pytest.raises(ValueError, match="3 combinaciones"):
        exhaustive_baseline(scenario, matrix, max_combinations=2)


def test_genetic_run_reproducible_and_traceable():
    scenario, matrix = small_case()
    config = GAConfig(population_size=12, generations=8, seed=42,
                      mutation_probability=0.2, elite_count=2)
    first = genetic_optimize(scenario, matrix, config)
    second = genetic_optimize(scenario, matrix, config)
    assert first.chromosome == second.chromosome
    assert first.history == second.history
    assert first.coverage.fitness == 3
    assert first.evaluations == 12 * 9
    assert [entry.evaluations for entry in first.history] == list(range(12, 109, 12))
    assert len(first.history) == 9
    assert all(a.best_fitness <= b.best_fitness for a, b in zip(first.history, first.history[1:]))
    assert first.repair_method == "uniform_random_cardinality"
    assert first.config == config
    assert first.seed == 42


def test_operators_repair_and_elites():
    rng = random.Random(17)
    population = [random_chromosome(8, 3, rng) for _ in range(10)]
    scores = list(range(10))
    config = GAConfig(population_size=10, generations=1, tournament_size=3,
                      crossover_probability=1.0, mutation_probability=1.0,
                      elite_count=2)
    next_population = _next_generation(population, scores, config, 3, rng)
    assert next_population[:2] == [population[9], population[8]]
    assert len(next_population) == 10
    assert all(sum(chromosome) == 3 for chromosome in next_population)
    assert all(set(chromosome) <= {0, 1} for chromosome in next_population)
    a, b = one_point_crossover(population[0], population[1], 1.0, rng)
    assert len(a) == len(b) == 8
    assert bit_flip_mutation((0, 1, 0), 1.0, rng) == (1, 0, 1)


def test_repair_uniformity_and_edge_cardinalities():
    rng = random.Random(42)
    assert repair_cardinality((1, 1, 1), 3, rng) == (1, 1, 1)
    assert repair_cardinality((0, 0, 0), 3, rng) == (1, 1, 1)
    assert sum(repair_cardinality((1, 1, 1), 1, rng)) == 1
    # Con simetría completa, ninguna posición debe imponerse por orden de índice.
    counts = [0, 0, 0, 0, 0]
    for seed in range(500):
        chosen = repair_cardinality((0, 0, 0, 0, 0), 1, random.Random(seed))
        counts[chosen.index(1)] += 1
    assert all(65 <= count <= 135 for count in counts)
    removed = [0, 0, 0, 0, 0]
    for seed in range(500):
        kept = repair_cardinality((1, 1, 1, 1, 1), 4, random.Random(seed))
        removed[kept.index(0)] += 1
    assert all(65 <= count <= 135 for count in removed)


def test_preloaded_run_is_feasible_without_final_four_runs():
    scenario = load_preloaded_scenario()
    matrix = build_coverage_matrix(scenario)
    config = GAConfig(population_size=8, generations=3, seed=7)
    result = genetic_optimize(scenario, matrix, config)
    greedy = greedy_baseline(scenario, matrix)
    assert sum(result.chromosome) == scenario.parameters.k == 8
    assert result.coverage.fitness <= len(scenario.targets)
    assert result.coverage.fitness == evaluate_chromosome(scenario, matrix, result.chromosome).fitness
    assert greedy.coverage.fitness <= len(scenario.targets)
    assert result.evaluations == 32
