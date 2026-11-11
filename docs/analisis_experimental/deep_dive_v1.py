"""Referencia exacta MILP y repeticiones exploratorias de un caso configurable."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
K = int(sys.argv[1]) if len(sys.argv) > 1 else 8
RADIUS_KM = int(sys.argv[2]) if len(sys.argv) > 2 else 20

import numpy as np  # noqa: E402
from scipy.optimize import Bounds, LinearConstraint, milp  # noqa: E402

from backend.core.coverage import build_coverage_matrix, evaluate_chromosome  # noqa: E402
from backend.core.domain import GAConfig, Scenario, load_preloaded_scenario  # noqa: E402
from backend.core.optimization import genetic_optimize, greedy_baseline  # noqa: E402


def exact_milp(scenario, matrix):
    target_count, site_count = len(matrix.target_ids), len(matrix.site_ids)
    incidence = np.asarray(matrix.covered, dtype=float)
    # x_j = sitio elegido; y_i = celda cubierta. Maximizar sum(y_i).
    objective = np.r_[np.zeros(site_count), -np.ones(target_count)]
    coverage = np.hstack((-incidence, np.eye(target_count)))
    cardinality = np.r_[np.ones(site_count), np.zeros(target_count)]
    constraints = LinearConstraint(np.vstack((coverage, cardinality)),
                                   np.r_[np.full(target_count, -np.inf), scenario.parameters.k],
                                   np.r_[np.zeros(target_count), scenario.parameters.k])
    solved = milp(objective, integrality=np.ones(site_count + target_count),
                  bounds=Bounds(0, 1), constraints=constraints,
                  options={"time_limit": 60, "mip_rel_gap": 0})
    if solved.status != 0 or solved.x is None or solved.mip_gap != 0:
        return {"proven_optimal": False, "solver_status": int(solved.status),
                "message": solved.message, "mip_gap": solved.mip_gap}
    chromosome = tuple(int(round(value)) for value in solved.x[:site_count])
    covered = evaluate_chromosome(scenario, matrix, chromosome)
    assert covered.fitness == round(-solved.fun)
    return {"proven_optimal": True, "fitness": covered.fitness,
            "selected_site_ids": list(covered.selected_site_ids),
            "solver_status": int(solved.status), "mip_gap": solved.mip_gap}


def main():
    base = load_preloaded_scenario()
    data = base.model_dump()
    data["parameters"].update({"k": K, "radius_km": float(RADIUS_KM)})
    scenario = Scenario.model_validate(data)
    matrix = build_coverage_matrix(scenario)
    exact = exact_milp(scenario, matrix)
    greedy = greedy_baseline(scenario, matrix)
    configs = json.loads(Path(__file__).with_name("sensitivity_v1.json").read_text(encoding="utf-8"))
    template = next(row for row in configs["rows"] if row["k"] == K and row["radius_km"] == RADIUS_KM)["runs"]
    repetitions = []
    for seed in range(10):
        line = {"seed": seed, "runs": []}
        for item in template:
            config = GAConfig.model_validate({**item["config"], "seed": seed})
            run = genetic_optimize(scenario, matrix, config)
            first = next(record for record in run.history
                         if record.best_fitness == run.coverage.fitness)
            line["runs"].append({"run": item["run"], "fitness": run.coverage.fitness,
                                 "generation_first_best": first.generation,
                                 "evaluations_first_best_upper_bound": first.evaluations,
                                 "selected_site_ids": list(run.coverage.selected_site_ids),
                                 "evaluations_total": run.evaluations})
        repetitions.append(line)
        print(f"semilla={seed}: {[item['fitness'] for item in line['runs']]}", flush=True)
    result = {
        "analysis_version": "deep_dive_v1", "purpose": "exploratory_not_final_course_runs",
        "scenario_sha256": configs["scenario_sha256"], "k": K, "radius_km": RADIUS_KM,
        "greedy_fitness": greedy.coverage.fitness,
        "exact_milp": exact, "seeds": list(range(10)), "repetitions": repetitions,
        "note": "MILP uses scipy.optimize.milp only for analysis; no backend algorithm or API change",
    }
    destination = Path(__file__).with_name(f"deep_dive_k{K}_r{RADIUS_KM}_v1.json")
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"exacto={exact}; guardado={destination}")


if __name__ == "__main__":
    main()
