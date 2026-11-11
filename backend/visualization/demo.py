"""Genera una figura didáctica con datos sintéticos, sin consultar MINAM."""

from __future__ import annotations

import argparse
from pathlib import Path

from ..core.coverage import build_coverage_matrix
from ..core.domain import manual_scenario
from .coverage_graph import save_coverage_graph


def main() -> None:
    parser = argparse.ArgumentParser(description="Grafo bipartito de un escenario sintético pequeño")
    parser.add_argument("--output", type=Path, default=Path("docs/figuras/grafo_bipartito_demo.png"))
    args = parser.parse_args()
    scenario = manual_scenario(
        targets=[
            {"id": "T1", "latitude": 0.0, "longitude": 0.0},
            {"id": "T2", "latitude": 0.0, "longitude": 0.06},
            {"id": "T3", "latitude": 0.0, "longitude": 1.0},
            {"id": "T4", "latitude": 2.0, "longitude": 2.0},
        ],
        candidate_sites=[
            {"id": "S1", "latitude": 0.0, "longitude": 0.02},
            {"id": "S2", "latitude": 0.0, "longitude": 1.02},
            {"id": "S3", "latitude": 0.0, "longitude": 0.07},
        ],
        k=2,
        radius_km=7.0,
        scenario_id="demo_sintetica_grafo",
    )
    path = save_coverage_graph(scenario, build_coverage_matrix(scenario),
                               (1, 1, 0), args.output)
    print(f"Ejemplo sintético guardado en {path}")


if __name__ == "__main__":
    main()
