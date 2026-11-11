"""Sensibilidad aislada al tamaño de celda, con K y radio constantes."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from backend.core.coverage import build_coverage_matrix, haversine_km  # noqa: E402
from backend.core.domain import GAConfig, Scenario, load_preloaded_scenario  # noqa: E402
from backend.core.optimization import genetic_optimize, greedy_baseline, random_baseline  # noqa: E402
from data.scripts import build_case  # noqa: E402

HERE = Path(__file__).resolve().parent
SIZES = (5.0, 7.5, 10.0, 12.5, 15.0)
K, RADIUS_KM, SITE_COUNT, SEED = 8, 20.0, 60, 42
CONFIG = GAConfig(population_size=50, generations=100, mutation_probability=.02, seed=SEED)
RAW_MANIFEST = ROOT / "data/raw/minam_amazonas_2024_v1/manifest.json"
ORIGINAL = ROOT / "data/processed/amazonas_2024_cells10km_candidates60_v1/scenario.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, content: object):
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def name(size: float) -> str:
    return f"{size:g}".replace(".", "p")


def record_count(rows, sites, selected_ids):
    selected = [site for site in sites if site.id in selected_ids]
    return sum(any(haversine_km(row["COOR_Y"], row["COOR_X"], site.latitude, site.longitude) <= RADIUS_KM
                   for site in selected) for row in rows)


def calculate():
    raw_manifest, features = build_case.load_snapshot()
    report = build_case.audit(features)
    rows = [feature["attributes"] for feature in features]
    assert len(rows) == 559 and raw_manifest["snapshot_id"] == "minam_amazonas_2024_v1"
    assert not report["invalid_date_objectids"] and not report["invalid_coordinate_objectids"]
    original = load_preloaded_scenario()
    results, scenarios = [], {}
    for size in SIZES:
        build_case.CELL_KM = size  # solo este proceso; no escribe data/processed ni raw
        build_case.DEFAULT_RADIUS_KM = RADIUS_KM
        data = build_case.build_scenario(raw_manifest, features, report)
        data["scenario_id"] = f"amazonas_2024_cells{name(size)}km_candidates60_sensitivity_v1"
        data["derivation"]["grid"] = f"x=111.32*lon*cos(-6°), y=111.32*lat; floor(x/{size:g}), floor(y/{size:g})"
        scenario = Scenario.model_validate_json(json.dumps(data, ensure_ascii=False))
        assert len(scenario.candidate_sites) == SITE_COUNT
        assert len({target.grid_index for target in scenario.targets}) == len(scenario.targets)
        assert sorted(oid for target in scenario.targets for oid in target.source_objectids) == sorted(row["OBJECTID"] for row in rows)
        if size == 10.0:
            assert [target.model_dump(exclude={"grid_index"}) for target in scenario.targets] == [target.model_dump(exclude={"grid_index"}) for target in original.targets]
            assert scenario.candidate_sites == original.candidate_sites
        matrix = build_coverage_matrix(scenario)
        greedy = greedy_baseline(scenario, matrix)
        random = random_baseline(scenario, matrix, samples=50, seed=SEED)
        genetic = genetic_optimize(scenario, matrix, CONFIG)
        row = {"cell_size_km": size, "scenario_id": scenario.scenario_id,
               "target_count": len(scenario.targets), "candidate_count": SITE_COUNT,
               "k": K, "radius_km": RADIUS_KM,
               "individually_reachable_targets": sum(any(line) for line in matrix.covered),
               "matrix_edges": sum(sum(line) for line in matrix.covered),
               "methods": {}}
        for label, solution in (("genetic_base", genetic), ("greedy", greedy), ("random_50", random)):
            covered_records = record_count(rows, scenario.candidate_sites, solution.coverage.selected_site_ids)
            row["methods"][label] = {"fitness_cells": solution.coverage.fitness,
                                      "cell_coverage_pct": solution.coverage.coverage_percentage,
                                      "record_points_within_radius": covered_records,
                                      "record_point_coverage_pct": 100 * covered_records / len(rows),
                                      "selected_site_ids": list(solution.coverage.selected_site_ids),
                                      "evaluations": solution.evaluations}
        assert all(item["fitness_cells"] <= len(scenario.targets) for item in row["methods"].values())
        results.append(row)
        scenarios[name(size)] = data
        print(f"celda={size:g} km: {len(scenario.targets)} objetivos, AG={genetic.coverage.fitness}, voraz={greedy.coverage.fitness}", flush=True)
    output = {"analysis_version": "cell_size_v1", "status": "separate_sensitivity_not_final_four_runs",
              "raw_manifest_sha256": sha(RAW_MANIFEST), "frozen_scenario_sha256": sha(ORIGINAL),
              "cell_sizes_km": list(SIZES), "fixed": {"k": K, "radius_km": RADIUS_KM,
                                                   "candidate_count": SITE_COUNT, "ga": CONFIG.model_dump()},
              "record_count": len(rows), "rows": results,
              "interpretation": "Cada escala regenera celdas y candidatos; el fitness absoluto cambia de unidad discretizada. La cobertura de puntos históricos es un diagnóstico geométrico, no detección."}
    return output, scenarios


def figure(data, destination: Path):
    rows = data["rows"]
    x = [row["cell_size_km"] for row in rows]
    plt.rcParams.update({"font.size": 9, "axes.facecolor": "#1C2723", "figure.facecolor": "#111816",
                         "axes.edgecolor": "#34453D", "axes.labelcolor": "#F0F4F0",
                         "xtick.color": "#A4B5AB", "ytick.color": "#A4B5AB", "text.color": "#F0F4F0",
                         "grid.color": "#34453D", "savefig.facecolor": "#111816"})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    axes[0].plot(x, [row["target_count"] for row in rows], color="#90A8B4", marker="o")
    axes[0].set(xlabel="Tamaño de celda (km)", ylabel="Celdas objetivo", title="Discretización")
    for label, title, color in (("genetic_base", "AG base", "#85B89A"),
                                ("greedy", "Voraz", "#E7A766"),
                                ("random_50", "Aleatorio (50)", "#90A8B4")):
        axes[1].plot(x, [row["methods"][label]["record_point_coverage_pct"] for row in rows],
                     marker="o", color=color, label=title)
    axes[1].set(xlabel="Tamaño de celda (km)", ylabel="Registros históricos dentro del radio (%)",
                title="Diagnóstico geométrico sobre 559 puntos", ylim=(0, 100))
    axes[1].legend(frameon=False)
    for ax in axes:
        ax.grid(alpha=.7)
    fig.savefig(destination, dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("write", "verify"))
    args = parser.parse_args()
    if args.mode == "write" and (HERE / "manifest.json").exists():
        raise SystemExit("Ya existe el análisis v1; no se sobrescribe. Use verify.")
    data, scenarios = calculate()
    if args.mode == "write":
        scenario_dir = HERE / "scenarios"
        scenario_dir.mkdir(parents=True, exist_ok=True)
        for key, value in scenarios.items():
            write_json(scenario_dir / f"cells{key}km.json", value)
        write_json(HERE / "results.json", data)
        figure(data, HERE / "sensitivity.png")
        files = [HERE / "reproduce.py", HERE / "results.json", HERE / "sensitivity.png", *scenario_dir.glob("*.json")]
        write_json(HERE / "manifest.json", {"analysis_version": "cell_size_v1",
                  "files_sha256": {str(path.relative_to(HERE)).replace("\\", "/"): sha(path) for path in files}})
    else:
        manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
        assert all(sha(HERE / path) == expected for path, expected in manifest["files_sha256"].items())
        assert data == json.loads((HERE / "results.json").read_text(encoding="utf-8"))
        for key, value in scenarios.items():
            assert value == json.loads((HERE / "scenarios" / f"cells{key}km.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temp:
            temporary_figure = Path(temp) / "sensitivity.png"
            figure(data, temporary_figure)
            assert sha(temporary_figure) == sha(HERE / "sensitivity.png")
    print(f"{args.mode}: 5 escalas verificadas; caso original intacto")


if __name__ == "__main__":
    main()
