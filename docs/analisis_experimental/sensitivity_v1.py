"""Exploración reproducible de K y radio; no son las cuatro corridas finales."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.core.coverage import build_coverage_matrix, evaluate_chromosome  # noqa: E402
from backend.core.domain import GAConfig, Scenario, load_preloaded_scenario  # noqa: E402
from backend.core.optimization import (  # noqa: E402
    exhaustive_baseline, genetic_optimize, greedy_baseline, random_baseline,
)

K_VALUES = range(2, 9)
RADII_KM = (10, 15, 20, 25, 35)
CONFIGS = (
    (1, "base", GAConfig(population_size=50, generations=100, mutation_probability=.02, seed=42)),
    (2, "poblacion", GAConfig(population_size=100, generations=100, mutation_probability=.02, seed=42)),
    (3, "mutacion", GAConfig(population_size=50, generations=100, mutation_probability=.05, seed=42)),
    (4, "generaciones", GAConfig(population_size=50, generations=300, mutation_probability=.02, seed=42)),
)


def summarize(result):
    summary = {
        "fitness": result.coverage.fitness,
        "coverage_pct": result.coverage.coverage_percentage,
        "selected_count": len(result.coverage.selected_site_ids),
        "selected_site_ids": list(result.coverage.selected_site_ids),
        "evaluations_total": result.evaluations,
        "elapsed_seconds": result.elapsed_seconds,
    }
    if result.history:
        first = next(item for item in result.history
                     if item.best_fitness == result.coverage.fitness)
        summary.update({
            "generation_first_best": first.generation,
            "evaluations_first_best_upper_bound": first.evaluations,
            "initial_best_fitness": result.history[0].best_fitness,
            "initial_mean_fitness": result.history[0].mean_fitness,
            "final_mean_fitness": result.history[-1].mean_fitness,
        })
    return summary


def main() -> None:
    base = load_preloaded_scenario()
    scenario_path = ROOT / "data/processed/amazonas_2024_cells10km_candidates60_v1/scenario.json"
    targets = base.targets
    sites = base.candidate_sites
    assert len(targets) == 129 and len(sites) == 60
    assert len({item.id for item in targets}) == len(targets)
    assert len({(item.latitude, item.longitude) for item in targets}) == len(targets)
    assert len({item.grid_index for item in targets}) == len(targets)
    assert len({item.id for item in sites}) == len(sites)
    rows = []
    for radius in RADII_KM:
        for k in K_VALUES:
            data = base.model_dump()
            data["parameters"].update({"k": k, "radius_km": float(radius)})
            scenario = Scenario.model_validate(data)
            matrix = build_coverage_matrix(scenario)
            assert matrix.target_ids == tuple(item.id for item in targets)
            assert matrix.site_ids == tuple(item.id for item in sites)
            assert matrix.radius_km == radius
            assert len(matrix.covered) == len(targets)
            assert all(len(line) == len(sites) for line in matrix.covered)
            assert all((d <= radius) == covered for line_d, line_c in
                       zip(matrix.distances_km, matrix.covered)
                       for d, covered in zip(line_d, line_c))
            reachable = sum(any(line) for line in matrix.covered)
            greedy = greedy_baseline(scenario, matrix)
            random = random_baseline(scenario, matrix, samples=50, seed=42)
            exact = exhaustive_baseline(scenario, matrix) if k <= 3 else None
            runs = []
            for number, changed, config in CONFIGS:
                result = genetic_optimize(scenario, matrix, config)
                checked = evaluate_chromosome(scenario, matrix, result.chromosome)
                assert checked == result.coverage
                assert checked.covered_count == len(set(checked.covered_target_ids))
                assert len(checked.selected_site_ids) == k
                assert result.coverage.fitness <= reachable
                if exact:
                    assert result.coverage.fitness <= exact.coverage.fitness
                runs.append({"run": number, "changed": changed, "config": config.model_dump(),
                             **summarize(result)})
            rows.append({
                "k": k, "radius_km": radius, "reachable_target_upper_bound": reachable,
                "greedy": summarize(greedy), "random_50": summarize(random),
                "exact": summarize(exact) if exact else None, "runs": runs,
            })
            print(f"K={k} r={radius}: techo={reachable} voraz={greedy.coverage.fitness} "
                  f"aleatorio={random.coverage.fitness} AG={[run['fitness'] for run in runs]}", flush=True)
    output = {
        "analysis_version": "sensitivity_v1", "purpose": "exploratory_not_final_course_runs",
        "scenario_id": base.scenario_id,
        "scenario_sha256": hashlib.sha256(scenario_path.read_bytes()).hexdigest(),
        "target_count": len(targets), "candidate_count": len(sites),
        "fitness_unit": "distinct_target_cells",
        "note": "evaluations_first_best_upper_bound is end-of-generation count, not exact within-generation evaluation; greedy evaluation counts marginal gains",
        "rows": rows,
    }
    destination = Path(__file__).with_name("sensitivity_v1.json")
    destination.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Guardado: {destination}")


if __name__ == "__main__":
    main()
