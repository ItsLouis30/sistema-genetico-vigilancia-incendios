"""Contrato HTTP de ambos modos, trazabilidad y errores de validación."""

from fastapi.testclient import TestClient

from backend.api import app


client = TestClient(app)


def manual_input():
    return {
        "mode": "manual",
        "scenario_id": "demo_manual",
        "targets": [
            {"id": "T1", "latitude": 0.0, "longitude": 0.0},
            {"id": "T2", "latitude": 0.0, "longitude": 0.08},
            {"id": "T3", "latitude": 0.0, "longitude": 1.0},
            {"id": "T4", "latitude": 4.0, "longitude": 4.0},
        ],
        "candidate_sites": [
            {"id": "S1", "latitude": 0.0, "longitude": 0.01},
            {"id": "S2", "latitude": 0.0, "longitude": 0.09},
            {"id": "S3", "latitude": 0.0, "longitude": 1.01},
        ],
        "k": 2,
        "radius_km": 12.0,
    }


def test_health_and_preloaded_dataset_manifest():
    assert client.get("/health").json() == {"status": "ok"}
    response = client.get("/api/v1/datasets")
    assert response.status_code == 200
    item = response.json()["datasets"][0]
    assert item["observed_record_count"] == 559
    assert item["target_count"] == 129 and item["candidate_count"] == 60
    assert item["default_parameters"]["k"] == 8
    assert item["trace"]["data_origin"] == "minam_2024_derived"
    assert len(item["trace"]["processed_scenario_sha256"]) == 64
    assert item["trace"]["source_snapshot_manifest_sha256"] == item["processed_manifest_raw_hash"]
    assert "confirmar" in item["license_note"]


def test_manual_preview_is_summarized_without_double_counting():
    response = client.post("/api/v1/scenarios/preview", json=manual_input())
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["scenario"]["mode"] == "manual"
    assert body["trace"]["data_origin"] == "user_input"
    assert body["trace"]["source_snapshot_id"] is None
    summary = body["coverage_summary"]
    assert summary["matrix_rows"] == 4 and summary["matrix_columns"] == 3
    assert summary["individually_coverable_target_count"] == 3
    assert summary["unreachable_target_ids"] == ["T4"]
    assert summary["targets_within_radius_by_site"]["S1"] == 2
    assert "no demuestra visibilidad" in body["interpretation"]


def test_preloaded_preview_overrides_only_experimental_parameters():
    default = client.post("/api/v1/scenarios/preview", json={}).json()
    changed_response = client.post("/api/v1/scenarios/preview", json={
        "mode": "preloaded", "k": 3, "radius_km": 20.0,
    })
    assert changed_response.status_code == 200, changed_response.text
    changed = changed_response.json()
    assert changed["coverage_summary"]["k"] == 3
    assert changed["coverage_summary"]["radius_km"] == 20.0
    assert changed["trace"]["processed_scenario_sha256"] == default["trace"]["processed_scenario_sha256"]
    assert changed["trace"]["scenario_sha256"] != default["trace"]["scenario_sha256"]
    assert changed["scenario"]["observed_record_count"] == 559


def test_optimize_returns_reproducible_results_and_exact_reference():
    request = {
        "scenario": manual_input(),
        "ga": {"population_size": 10, "generations": 4, "seed": 7},
        "random_samples": 10,
    }
    response = client.post("/api/v1/optimize", json=request)
    assert response.status_code == 200, response.text
    body = response.json()
    again = client.post("/api/v1/optimize", json=request).json()
    assert body["trace"] == again["trace"]
    assert body["genetic"]["chromosome"] == again["genetic"]["chromosome"]
    assert body["genetic"]["history"] == again["genetic"]["history"]
    assert body["genetic"]["evaluations"] == 50
    assert body["genetic"]["repair_method"] == "uniform_random_cardinality"
    assert body["exact"]["coverage"]["fitness"] == 3
    assert body["exact"]["coverage"]["fitness"] >= body["greedy"]["coverage"]["fitness"]
    assert body["exact"]["coverage"]["fitness"] >= body["genetic"]["coverage"]["fitness"]
    assert sum(body["genetic"]["chromosome"]) == 2
    assert len(body["genetic"]["coverage"]["selected_site_ids"]) == 2


def test_four_runs_use_fixed_controlled_configs_on_manual_case():
    response = client.post("/api/v1/experiments/four-runs", json={"scenario": manual_input()})
    assert response.status_code == 200, response.text
    body = response.json()
    runs = body["runs"]
    assert [run["changed_parameter"] for run in runs] == [
        "base", "population_size", "mutation_probability", "generations",
    ]
    assert [run["result"]["evaluations"] for run in runs] == [5050, 10100, 5050, 15050]
    assert [run["result"]["config"]["seed"] for run in runs] == [42] * 4
    assert [run["result"]["config"]["mutation_probability"] for run in runs] == [0.02, 0.02, 0.05, 0.02]
    assert all(sum(run["result"]["chromosome"]) == 2 for run in runs)
    assert body["exact"]["coverage"]["fitness"] == 3


def test_invalid_requests_return_422_not_server_error():
    invalid = [
        {"mode": "manual"},
        {**manual_input(), "k": 4},
        {**manual_input(), "radius_km": 0},
        {**manual_input(), "targets": [manual_input()["targets"][0]] * 2},
        {"mode": "preloaded", "targets": manual_input()["targets"]},
        {"mode": "preloaded", "k": 61},
    ]
    for case in invalid:
        response = client.post("/api/v1/scenarios/preview", json=case)
        assert response.status_code == 422, (case, response.text)
    bad_ga = client.post("/api/v1/optimize", json={
        "scenario": manual_input(), "ga": {"mutation_probability": 2.0},
    })
    assert bad_ga.status_code == 422


def test_historical_records_and_graph_preview():
    records = client.get("/api/v1/datasets/records")
    assert records.status_code == 200
    assert len(records.json()["records"]) == 559
    assert records.json()["source_snapshot_id"] == "minam_amazonas_2024_v1"

    graph = client.post("/api/v1/scenarios/graph", json=manual_input())
    assert graph.status_code == 200
    body = graph.json()
    assert body["available"] is True
    assert body["node_count"] == 7
    assert body["edge_count"] == len(body["edges"])
    assert {node["kind"] for node in body["nodes"]} == {"site", "target"}
    assert all(edge["site_id"].startswith("S") for edge in body["edges"])

    full = client.post("/api/v1/scenarios/graph", json={"mode": "preloaded"})
    assert full.status_code == 200
    assert full.json()["available"] is False
    assert full.json()["node_count"] == 189
    assert full.json()["edges"] == []
