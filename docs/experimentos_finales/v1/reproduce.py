"""Archiva o verifica las cuatro corridas finales sin modificar el motor ni datos."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import random
import statistics
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import scipy  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from scipy.optimize import Bounds, LinearConstraint, milp  # noqa: E402

from backend.api.app import app  # noqa: E402
from backend.api.scenarios import load_scenario  # noqa: E402
from backend.api.schemas import ScenarioInput  # noqa: E402
from backend.core.coverage import build_coverage_matrix, evaluate_chromosome  # noqa: E402
from backend.core.domain import GAConfig  # noqa: E402
from backend.core.optimization import (  # noqa: E402
    _fitness, _next_generation, _site_masks, genetic_optimize, random_chromosome,
)

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
SCENARIO_FILE = ROOT / "data/processed/amazonas_2024_cells10km_candidates60_v1/scenario.json"
PROCESSED_MANIFEST = SCENARIO_FILE.parent / "manifest.json"
RAW_MANIFEST = ROOT / "data/raw/minam_amazonas_2024_v1/manifest.json"
COLORS = ("#85B89A", "#E7A766", "#90A8B4", "#E2C380")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def frozen_scenario():
    assert digest(SCENARIO_FILE) == CONFIG["processed_scenario_sha256"]
    assert digest(RAW_MANIFEST) == CONFIG["source_snapshot_manifest_sha256"]
    manifest = json.loads(PROCESSED_MANIFEST.read_text(encoding="utf-8"))
    assert manifest["raw_manifest_sha256"] == digest(RAW_MANIFEST)
    scenario, trace = load_scenario(ScenarioInput.model_validate(CONFIG["scenario_input"]))
    assert scenario.scenario_id == CONFIG["scenario_id"]
    assert len(scenario.targets) == CONFIG["target_count"]
    assert len(scenario.candidate_sites) == CONFIG["candidate_count"]
    assert len({target.id for target in scenario.targets}) == len(scenario.targets)
    assert len({target.grid_index for target in scenario.targets}) == len(scenario.targets)
    assert len({site.id for site in scenario.candidate_sites}) == len(scenario.candidate_sites)
    assert trace.processed_scenario_sha256 == CONFIG["processed_scenario_sha256"]
    matrix = build_coverage_matrix(scenario)
    assert len(matrix.covered) == 129 and all(len(row) == 60 for row in matrix.covered)
    return scenario, matrix, trace


def first_fitness_evaluation(scenario, matrix, result, target_fitness: int):
    """Reproduce la misma secuencia sin tocar el AG y localiza la primera evaluación exacta."""
    config = result.config
    assert config is not None
    masks = _site_masks(scenario, matrix)
    rng = random.Random(config.seed)
    population = [random_chromosome(len(masks), scenario.parameters.k, rng)
                  for _ in range(config.population_size)]
    best_score = -1
    best_chromosome = None
    first = None
    evaluated = 0
    for record in result.history:
        if record.generation:
            population = _next_generation(population, scores, config, scenario.parameters.k, rng)
        scores = []
        for chromosome in population:
            score = _fitness(chromosome, masks)
            scores.append(score)
            evaluated += 1
            if score > best_score:
                best_score, best_chromosome = score, chromosome
            if score == target_fitness and first is None:
                first = {"generation": record.generation, "evaluation_exact": evaluated,
                         "evaluation_by_end_of_generation": record.evaluations}
        assert evaluated == record.evaluations
        assert best_score == record.best_fitness
        assert math.isclose(statistics.mean(scores), record.mean_fitness, abs_tol=1e-12)
    assert evaluated == result.evaluations
    assert best_chromosome == result.chromosome
    assert result.coverage == evaluate_chromosome(scenario, matrix, result.chromosome)
    return first


def exact_certificate(scenario, matrix):
    targets, sites = len(matrix.target_ids), len(matrix.site_ids)
    incidence = np.asarray(matrix.covered, dtype=float)
    objective = np.r_[np.zeros(sites), -np.ones(targets)]
    coverage = np.hstack((-incidence, np.eye(targets)))
    cardinality = np.r_[np.ones(sites), np.zeros(targets)]
    constraint = LinearConstraint(np.vstack((coverage, cardinality)),
                                  np.r_[np.full(targets, -np.inf), scenario.parameters.k],
                                  np.r_[np.zeros(targets), scenario.parameters.k])
    solved = milp(objective, integrality=np.ones(sites + targets), bounds=Bounds(0, 1),
                  constraints=constraint, options={"mip_rel_gap": 0, "time_limit": 120})
    if solved.status != 0 or solved.x is None or solved.mip_gap is None or solved.mip_gap > 1e-9:
        return {"certified": False, "status": int(solved.status), "message": solved.message,
                "mip_gap": solved.mip_gap}
    chromosome = tuple(int(round(value)) for value in solved.x[:sites])
    coverage_result = evaluate_chromosome(scenario, matrix, chromosome)
    assert math.isclose(-solved.fun, coverage_result.fitness, abs_tol=1e-7)
    assert math.isclose(solved.mip_dual_bound, solved.fun, abs_tol=1e-7)
    return {"certified": True, "method": "binary_MILP_scipy_HiGHS",
            "formulation": "max sum(y_i); y_i <= sum_j(a_ij*x_j); sum_j x_j = 8; x,y binary",
            "solver_status": int(solved.status), "mip_gap": float(solved.mip_gap),
            "objective_minimization": float(solved.fun), "dual_bound_minimization": float(solved.mip_dual_bound),
            "fitness": coverage_result.fitness,
            "selected_site_ids": list(coverage_result.selected_site_ids),
            "chromosome": list(chromosome)}


def api_response():
    with TestClient(app) as client:
        response = client.post("/api/v1/experiments/four-runs", json={"scenario": CONFIG["scenario_input"]})
    assert response.status_code == 200, response.text
    return response.json()


def main_results(scenario, matrix, response, optimal):
    assert response["scenario"]["scenario_id"] == CONFIG["scenario_id"]
    assert response["trace"]["processed_scenario_sha256"] == CONFIG["processed_scenario_sha256"]
    assert response["trace"]["fitness_unit"] == CONFIG["fitness_unit"]
    assert len(response["runs"]) == 4
    records = []
    for frozen, item in zip(CONFIG["four_runs"], response["runs"]):
        assert item["run_number"] == frozen["run_number"]
        assert item["changed_parameter"] == frozen["changed_parameter"]
        result = item["result"]
        config = GAConfig.model_validate(result["config"])
        for key in ("population_size", "generations", "mutation_probability"):
            assert getattr(config, key) == frozen[key]
        for key, value in CONFIG["fixed_genetic_parameters"].items():
            if key != "repair_method":
                assert getattr(config, key) == value
        assert result["repair_method"] == CONFIG["fixed_genetic_parameters"]["repair_method"]
        assert config.seed == CONFIG["main_seed"]
        parsed = genetic_optimize(scenario, matrix, config)
        assert parsed.chromosome == tuple(result["chromosome"])
        assert parsed.coverage.model_dump(mode="json") == result["coverage"]
        assert [h.model_dump(mode="json") for h in parsed.history] == result["history"]
        first = first_fitness_evaluation(scenario, matrix, parsed, parsed.coverage.fitness)
        assert first and first["generation"] == next(
            h["generation"] for h in result["history"] if h["best_fitness"] == parsed.coverage.fitness)
        assert sum(result["chromosome"]) == scenario.parameters.k
        if optimal["certified"]:
            assert result["coverage"]["fitness"] <= optimal["fitness"]
        records.append({"run_number": item["run_number"], "changed_parameter": item["changed_parameter"],
                        "config": result["config"], "fitness": result["coverage"]["fitness"],
                        "coverage_percentage": result["coverage"]["coverage_percentage"],
                        "selected_site_ids": result["coverage"]["selected_site_ids"],
                        "chromosome": result["chromosome"], "first_best": first,
                        "evaluations_total": result["evaluations"],
                        "elapsed_seconds": result["elapsed_seconds"],
                        "history": result["history"]})
    assert response["random"]["coverage"]["fitness"] <= optimal["fitness"] if optimal["certified"] else True
    assert response["greedy"]["coverage"]["fitness"] <= optimal["fitness"] if optimal["certified"] else True
    return {"experiment_id": CONFIG["experiment_id"], "scenario_trace": response["trace"],
            "runs": records, "note": "La evaluación exacta se obtuvo reproduciendo la secuencia y cotejando todos los historiales con la API."}


def repetitions(scenario, matrix, optimal):
    output = []
    for frozen in CONFIG["four_runs"]:
        records = []
        for seed in CONFIG["repetition_seeds"]:
            config = GAConfig(population_size=frozen["population_size"], generations=frozen["generations"],
                              mutation_probability=frozen["mutation_probability"], seed=seed,
                              crossover_probability=CONFIG["fixed_genetic_parameters"]["crossover_probability"],
                              tournament_size=CONFIG["fixed_genetic_parameters"]["tournament_size"],
                              elite_count=CONFIG["fixed_genetic_parameters"]["elite_count"])
            result = genetic_optimize(scenario, matrix, config)
            assert result.coverage.fitness <= optimal["fitness"] if optimal["certified"] else True
            first_optimal = first_fitness_evaluation(scenario, matrix, result, optimal["fitness"]) if optimal["certified"] else None
            records.append({"seed": seed, "fitness": result.coverage.fitness,
                            "coverage_percentage": result.coverage.coverage_percentage,
                            "selected_site_ids": list(result.coverage.selected_site_ids),
                            "first_optimum": first_optimal,
                            "evaluations_total": result.evaluations,
                            "elapsed_seconds": result.elapsed_seconds})
        values = [record["fitness"] for record in records]
        successful = [record["first_optimum"]["evaluation_exact"] for record in records
                      if record["first_optimum"] is not None]
        output.append({"run_number": frozen["run_number"], "config_without_seed": frozen,
                       "n": len(records), "mean_fitness": statistics.mean(values),
                       "std_fitness_sample": statistics.stdev(values),
                       "min_fitness": min(values), "max_fitness": max(values),
                       "optimal_hits": len(successful) if optimal["certified"] else None,
                       "optimal_frequency": len(successful) / len(records) if optimal["certified"] else None,
                       "evaluations_to_optimum_successes": successful,
                       "mean_evaluations_to_optimum_among_successes": statistics.mean(successful) if successful else None,
                       "records": records})
        print(f"Multisemilla corrida {frozen['run_number']}: media={statistics.mean(values):.2f}, óptimos={len(successful)}/{len(records)}", flush=True)
    return {"experiment_id": CONFIG["experiment_id"], "scope": "complementary_separate_from_four_main_runs",
            "seeds": CONFIG["repetition_seeds"], "std_definition": "sample_standard_deviation_ddof_1",
            "optimum_evaluation_note": "null si no alcanzó el óptimo; media condicional solo sobre éxitos",
            "configurations": output}


def figures(main, multi, destination):
    plt.rcParams.update({"font.size": 9, "axes.facecolor": "#1C2723", "figure.facecolor": "#111816",
                         "axes.edgecolor": "#34453D", "axes.labelcolor": "#F0F4F0",
                         "xtick.color": "#A4B5AB", "ytick.color": "#A4B5AB", "text.color": "#F0F4F0",
                         "grid.color": "#34453D", "savefig.facecolor": "#111816"})
    destination.mkdir(parents=True, exist_ok=True)
    for x_key, x_label, filename in (("generation", "Generación", "convergencia_generaciones.png"),
                                     ("evaluations", "Evaluaciones completas", "convergencia_evaluaciones.png")):
        fig, ax = plt.subplots(figsize=(10, 4.1), layout="constrained")
        for index, run in enumerate(main["runs"]):
            history = run["history"]
            ax.plot([h[x_key] for h in history], [h["best_fitness"] for h in history],
                    label=f"Corrida {run['run_number']} · mejor", color=COLORS[index], linewidth=2)
            ax.plot([h[x_key] for h in history], [h["mean_fitness"] for h in history],
                    color=COLORS[index], linewidth=.8, alpha=.62, linestyle="--")
        ax.set(xlabel=x_label, ylabel="Celdas distintas cubiertas", title="Convergencia del AG · K=8 · radio=20 km")
        ax.grid(alpha=.7)
        ax.legend(ncol=4, fontsize=8, frameon=False, loc="lower right")
        fig.savefig(destination / filename, dpi=170)
        plt.close(fig)
    fig, ax = plt.subplots(figsize=(9, 4), layout="constrained")
    values = [[record["fitness"] for record in config["records"]] for config in multi["configurations"]]
    for index, group in enumerate(values):
        ax.scatter([index + 1 + (j - 9.5) * .012 for j in range(len(group))], group,
                   color=COLORS[index], s=19, alpha=.65)
        ax.hlines(statistics.mean(group), index + .75, index + 1.25,
                  color=COLORS[index], linewidth=2.5)
    ax.axhline(97, color="#F0F4F0", linestyle=":", linewidth=1, label="Óptimo certificado: 97")
    ax.set(xlabel="Configuración", ylabel="Fitness final (celdas)", title="20 semillas independientes por configuración",
           xticks=[1, 2, 3, 4], ylim=(85, 99))
    ax.grid(axis="y", alpha=.7)
    ax.legend(frameon=False)
    fig.savefig(destination / "multisemilla_fitness.png", dpi=170)
    plt.close(fig)


def deterministic(value):
    if isinstance(value, dict):
        return {key: deterministic(item) for key, item in value.items() if key != "elapsed_seconds"}
    if isinstance(value, list):
        return [deterministic(item) for item in value]
    return value


def seal():
    names = ("config.json", "reproduce.py", "informe.md", "api_response.json", "four_runs.json",
             "baselines_exact.json", "multiseed.json", "figures/convergencia_generaciones.png",
             "figures/convergencia_evaluaciones.png", "figures/multisemilla_fitness.png")
    write_json(HERE / "manifest.json", {"experiment_id": CONFIG["experiment_id"],
               "created_utc": datetime.now(timezone.utc).isoformat(),
               "files_sha256": {name: digest(HERE / name) for name in names}})


def verify_manifest():
    manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["experiment_id"] == CONFIG["experiment_id"]
    for name, expected in manifest["files_sha256"].items():
        assert digest(HERE / name) == expected, name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("write", "verify"))
    args = parser.parse_args()
    if args.mode == "write" and (HERE / "manifest.json").exists():
        raise SystemExit("Archivo final existente: no se sobrescribe. Use 'verify'.")
    if args.mode == "verify":
        verify_manifest()
    scenario, matrix, trace = frozen_scenario()
    response = api_response()
    assert response["trace"] == trace.model_dump(mode="json")
    certificate = exact_certificate(scenario, matrix)
    baselines = {"experiment_id": CONFIG["experiment_id"], "random_50": response["random"],
                 "greedy": response["greedy"], "api_exact": response["exact"],
                 "milp_certificate": certificate,
                 "software": {"python": platform.python_version(), "scipy": scipy.__version__,
                              "numpy": np.__version__, "matplotlib": matplotlib.__version__}}
    main_runs = main_results(scenario, matrix, response, certificate)
    multi = repetitions(scenario, matrix, certificate)
    if args.mode == "write":
        write_json(HERE / "api_response.json", response)
        write_json(HERE / "four_runs.json", main_runs)
        write_json(HERE / "baselines_exact.json", baselines)
        write_json(HERE / "multiseed.json", multi)
        figures(main_runs, multi, HERE / "figures")
        seal()
    else:
        assert deterministic(response) == deterministic(json.loads((HERE / "api_response.json").read_text(encoding="utf-8")))
        assert deterministic(main_runs) == deterministic(json.loads((HERE / "four_runs.json").read_text(encoding="utf-8")))
        archived_baselines = json.loads((HERE / "baselines_exact.json").read_text(encoding="utf-8"))
        assert certificate == archived_baselines["milp_certificate"]
        assert deterministic(multi) == deterministic(json.loads((HERE / "multiseed.json").read_text(encoding="utf-8")))
        with tempfile.TemporaryDirectory() as temporary:
            regenerated = Path(temporary)
            figures(main_runs, multi, regenerated)
            for name in ("convergencia_generaciones.png", "convergencia_evaluaciones.png", "multisemilla_fitness.png"):
                assert digest(regenerated / name) == digest(HERE / "figures" / name), name
    print(f"{args.mode}: 4 corridas, 20 semillas por configuración, exacto={certificate.get('fitness')}, hashes y respuestas verificados")


if __name__ == "__main__":
    main()
