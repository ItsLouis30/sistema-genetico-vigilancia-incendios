"""Máxima cobertura geométrica con exactamente K sitios; métodos reproducibles."""

from __future__ import annotations

import itertools
import math
import random
import time
from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field

from .coverage import CoverageMatrix, CoverageResult, evaluate_chromosome
from .domain import GAConfig, Scenario


class GenerationRecord(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    generation: int = Field(ge=0)
    best_fitness: int = Field(ge=0, description="Mejor cobertura acumulada en celdas")
    mean_fitness: float = Field(ge=0)
    evaluations: int = Field(ge=1)


class OptimizationResult(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    method: str
    coverage: CoverageResult
    chromosome: tuple[int, ...]
    evaluations: int = Field(ge=1)
    elapsed_seconds: float = Field(ge=0)
    seed: int | None = None
    config: GAConfig | None = None
    history: tuple[GenerationRecord, ...] = ()
    repair_method: str | None = None


def random_chromosome(site_count: int, k: int, rng: random.Random) -> tuple[int, ...]:
    if not 1 <= k <= site_count:
        raise ValueError("se requiere 1 <= k <= cantidad de sitios")
    chosen = set(rng.sample(range(site_count), k))
    return tuple(int(index in chosen) for index in range(site_count))


def repair_cardinality(chromosome: Sequence[int], k: int,
                       rng: random.Random) -> tuple[int, ...]:
    """Restaura K bits activos mediante una muestra uniforme de los bits elegibles."""
    bits = list(chromosome)
    if not bits or not 1 <= k <= len(bits):
        raise ValueError("se requiere 1 <= k <= longitud del cromosoma")
    if any(type(bit) is not int or bit not in (0, 1) for bit in bits):
        raise ValueError("el cromosoma solo admite bits enteros 0 o 1")
    active = [index for index, bit in enumerate(bits) if bit]
    if len(active) > k:
        for index in rng.sample(active, len(active) - k):
            bits[index] = 0
    elif len(active) < k:
        inactive = [index for index, bit in enumerate(bits) if not bit]
        for index in rng.sample(inactive, k - len(active)):
            bits[index] = 1
    return tuple(bits)


def one_point_crossover(parent_a: Sequence[int], parent_b: Sequence[int],
                        probability: float, rng: random.Random) -> tuple[tuple[int, ...], tuple[int, ...]]:
    if len(parent_a) != len(parent_b) or not parent_a:
        raise ValueError("los padres deben tener igual longitud positiva")
    if not 0 <= probability <= 1:
        raise ValueError("la probabilidad de cruce debe estar entre 0 y 1")
    if len(parent_a) == 1 or rng.random() >= probability:
        return tuple(parent_a), tuple(parent_b)
    cut = rng.randrange(1, len(parent_a))
    return (tuple(parent_a[:cut]) + tuple(parent_b[cut:]),
            tuple(parent_b[:cut]) + tuple(parent_a[cut:]))


def bit_flip_mutation(chromosome: Sequence[int], probability: float,
                      rng: random.Random) -> tuple[int, ...]:
    if not 0 <= probability <= 1:
        raise ValueError("la probabilidad de mutación debe estar entre 0 y 1")
    if any(type(bit) is not int or bit not in (0, 1) for bit in chromosome):
        raise ValueError("el cromosoma solo admite bits enteros 0 o 1")
    return tuple(1 - bit if rng.random() < probability else bit for bit in chromosome)


def _site_masks(scenario: Scenario, matrix: CoverageMatrix) -> tuple[int, ...]:
    """Valida procedencia de la matriz una vez y codifica cada columna como bits."""
    probe = tuple(int(index < scenario.parameters.k) for index in range(len(matrix.site_ids)))
    evaluate_chromosome(scenario, matrix, probe)
    if len(matrix.covered) != len(matrix.target_ids) or any(
        len(row) != len(matrix.site_ids) for row in matrix.covered
    ):
        raise ValueError("la matriz de cobertura tiene dimensiones incoherentes")
    return tuple(sum(1 << index for index, row in enumerate(matrix.covered) if row[site])
                 for site in range(len(matrix.site_ids)))


def _fitness(chromosome: Sequence[int], masks: Sequence[int]) -> int:
    covered = 0
    for index, bit in enumerate(chromosome):
        if bit:
            covered |= masks[index]
    return covered.bit_count()


def _result(method: str, scenario: Scenario, matrix: CoverageMatrix,
            chromosome: tuple[int, ...], evaluations: int, start: float,
            *, seed: int | None = None, config: GAConfig | None = None,
            history: tuple[GenerationRecord, ...] = (),
            repair_method: str | None = None) -> OptimizationResult:
    return OptimizationResult(
        method=method,
        coverage=evaluate_chromosome(scenario, matrix, chromosome),
        chromosome=chromosome,
        evaluations=evaluations,
        elapsed_seconds=time.perf_counter() - start,
        seed=seed,
        config=config,
        history=history,
        repair_method=repair_method,
    )


def random_baseline(scenario: Scenario, matrix: CoverageMatrix, *,
                    samples: int = 50, seed: int = 42) -> OptimizationResult:
    """Mejor solución de `samples` selecciones factibles independientes."""
    if samples < 1 or seed < 0:
        raise ValueError("samples debe ser positivo y seed no negativo")
    start = time.perf_counter()
    masks = _site_masks(scenario, matrix)
    rng = random.Random(seed)
    best = random_chromosome(len(masks), scenario.parameters.k, rng)
    best_score = _fitness(best, masks)
    for _ in range(samples - 1):
        candidate = random_chromosome(len(masks), scenario.parameters.k, rng)
        score = _fitness(candidate, masks)
        if score > best_score:
            best, best_score = candidate, score
    return _result("random", scenario, matrix, best, samples, start, seed=seed)


def greedy_baseline(scenario: Scenario, matrix: CoverageMatrix) -> OptimizationResult:
    """Elige sucesivamente máxima ganancia marginal; desempata por índice de sitio."""
    start = time.perf_counter()
    masks = _site_masks(scenario, matrix)
    chosen: set[int] = set()
    covered = 0
    evaluations = 0
    for _ in range(scenario.parameters.k):
        best_index = -1
        best_gain = -1
        for index, mask in enumerate(masks):
            if index in chosen:
                continue
            gain = (mask & ~covered).bit_count()
            evaluations += 1
            if gain > best_gain:
                best_index, best_gain = index, gain
        chosen.add(best_index)
        covered |= masks[best_index]
    chromosome = tuple(int(index in chosen) for index in range(len(masks)))
    return _result("greedy_marginal", scenario, matrix, chromosome, evaluations, start)


def exhaustive_baseline(scenario: Scenario, matrix: CoverageMatrix, *,
                        max_combinations: int = 100_000) -> OptimizationResult:
    """Óptimo exacto por enumeración, solo cuando C(M,K) cabe en el límite."""
    start = time.perf_counter()
    masks = _site_masks(scenario, matrix)
    combinations = math.comb(len(masks), scenario.parameters.k)
    if max_combinations < 1 or combinations > max_combinations:
        raise ValueError(f"búsqueda exacta requiere {combinations} combinaciones; "
                         f"límite {max_combinations}")
    best_score = -1
    best: tuple[int, ...] | None = None
    for selected in itertools.combinations(range(len(masks)), scenario.parameters.k):
        chromosome = tuple(int(index in selected) for index in range(len(masks)))
        score = _fitness(chromosome, masks)
        if score > best_score:
            best, best_score = chromosome, score
    assert best is not None
    return _result("exhaustive", scenario, matrix, best, combinations, start)


def _tournament(population: Sequence[tuple[int, ...]], scores: Sequence[int],
                tournament_size: int, rng: random.Random) -> tuple[int, ...]:
    contenders = rng.sample(range(len(population)), tournament_size)
    winner = max(contenders, key=lambda index: (scores[index], -index))
    return population[winner]


def _next_generation(population: Sequence[tuple[int, ...]], scores: Sequence[int],
                     config: GAConfig, k: int, rng: random.Random) -> list[tuple[int, ...]]:
    elite_indices = sorted(range(len(population)), key=lambda i: (-scores[i], i))[:config.elite_count]
    next_population = [population[index] for index in elite_indices]
    while len(next_population) < config.population_size:
        parent_a = _tournament(population, scores, config.tournament_size, rng)
        parent_b = _tournament(population, scores, config.tournament_size, rng)
        children = one_point_crossover(parent_a, parent_b, config.crossover_probability, rng)
        for child in children:
            mutated = bit_flip_mutation(child, config.mutation_probability, rng)
            next_population.append(repair_cardinality(mutated, k, rng))
            if len(next_population) == config.population_size:
                break
    return next_population


def genetic_optimize(scenario: Scenario, matrix: CoverageMatrix,
                     config: GAConfig | None = None) -> OptimizationResult:
    """Registra generación 0 y todas las generaciones posteriores; conserva élites."""
    config = config or GAConfig()
    start = time.perf_counter()
    masks = _site_masks(scenario, matrix)
    rng = random.Random(config.seed)
    population = [random_chromosome(len(masks), scenario.parameters.k, rng)
                  for _ in range(config.population_size)]
    scores = [_fitness(chromosome, masks) for chromosome in population]
    evaluations = len(scores)
    best_index = max(range(len(scores)), key=lambda i: (scores[i], -i))
    best = population[best_index]
    best_score = scores[best_index]
    history = [GenerationRecord(generation=0, best_fitness=best_score,
                                mean_fitness=sum(scores) / len(scores),
                                evaluations=evaluations)]
    for generation in range(1, config.generations + 1):
        population = _next_generation(population, scores, config, scenario.parameters.k, rng)
        scores = [_fitness(chromosome, masks) for chromosome in population]
        evaluations += len(scores)
        best_index = max(range(len(scores)), key=lambda i: (scores[i], -i))
        if scores[best_index] > best_score:
            best, best_score = population[best_index], scores[best_index]
        history.append(GenerationRecord(generation=generation,
                                        best_fitness=best_score,
                                        mean_fitness=sum(scores) / len(scores),
                                        evaluations=evaluations))
    return _result("genetic", scenario, matrix, best, evaluations, start,
                   seed=config.seed, config=config, history=tuple(history),
                   repair_method="uniform_random_cardinality")
