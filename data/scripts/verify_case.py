"""Verifica sin red hashes e invariantes del caso precargado congelado."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "minam_amazonas_2024_v1"
PROCESSED = ROOT / "data" / "processed" / "amazonas_2024_cells10km_candidates60_v1"


def check_manifest(directory: Path, files_key: str) -> dict:
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    for info in manifest[files_key]:
        content = (directory / info["name"]).read_bytes()
        assert len(content) == info["bytes"], info["name"]
        assert hashlib.sha256(content).hexdigest() == info["sha256"], info["name"]
    return manifest


def main() -> None:
    raw_manifest = check_manifest(RAW, "files")
    processed_manifest = check_manifest(PROCESSED, "artifacts")
    assert processed_manifest["raw_manifest_sha256"] == hashlib.sha256((RAW / "manifest.json").read_bytes()).hexdigest()
    pages = [info["name"] for info in raw_manifest["files"] if info["name"].startswith("page_")]
    raw_rows = [feature["attributes"] for name in pages
                for feature in json.loads((RAW / name).read_bytes())["features"]]
    scenario = json.loads((PROCESSED / "scenario.json").read_text(encoding="utf-8"))
    audit = json.loads((PROCESSED / "audit.json").read_text(encoding="utf-8"))
    targets, sites = scenario["targets"], scenario["candidate_sites"]
    raw_ids = [row["OBJECTID"] for row in raw_rows]
    assigned_ids = [oid for target in targets for oid in target["source_objectids"]]
    assert len(raw_rows) == raw_manifest["reported_count"] == audit["row_count"] == 559
    assert len(raw_ids) == len(set(raw_ids))
    assert sorted(raw_ids) == sorted(assigned_ids)
    assert len(targets) == 129 and len(sites) == 60
    assert len({target["id"] for target in targets}) == len(targets)
    assert len({tuple(target["grid_index"]) for target in targets}) == len(targets)
    assert len({site["id"] for site in sites}) == len(sites)
    assert len({site["derived_from_target_id"] for site in sites}) == len(sites)
    by_target = {target["id"]: target for target in targets}
    for site in sites:
        target = by_target[site["derived_from_target_id"]]
        assert (site["latitude"], site["longitude"]) == (target["latitude"], target["longitude"])
        assert site["site_feasibility"] == "not_validated"
    assert all(target["weight"] == 1 for target in targets)
    assert scenario["mode"] == "preloaded" and scenario["parameters"]["k"] <= len(sites)
    print(f"OK: {len(raw_rows)} registros originales, {len(targets)} celdas, {len(sites)} candidatas; hashes e IDs coherentes")


if __name__ == "__main__":
    main()
