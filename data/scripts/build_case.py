"""Audita una instantánea MINAM y construye el caso precargado v1 sin tocar raw.

Uso: python -X utf8 data/scripts/build_case.py
La salida es determinista; una segunda ejecución comprueba igualdad byte a byte.
"""

import collections
import hashlib
import itertools
import json
import math
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "minam_amazonas_2024_v1"
OUT = ROOT / "data" / "processed" / "amazonas_2024_cells10km_candidates60_v1"
CELL_KM = 10.0
REFERENCE_LAT = -6.0
CANDIDATE_COUNT = 60
DEFAULT_K = 8
DEFAULT_RADIUS_KM = 35.0


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def haversine_km(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    a1, a2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((a2 - a1) / 2) ** 2 + math.cos(a1) * math.cos(a2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(min(1, math.sqrt(h)))


def load_snapshot() -> tuple[dict, list[dict]]:
    manifest = json.loads((RAW / "manifest.json").read_text(encoding="utf-8"))
    for info in manifest["files"]:
        actual = sha256((RAW / info["name"]).read_bytes())
        if actual != info["sha256"]:
            raise ValueError(f"Hash incorrecto de archivo original: {info['name']}")
    rows = []
    for info in manifest["files"]:
        if info["name"].startswith("page_"):
            page = json.loads((RAW / info["name"]).read_bytes())
            rows.extend(page["features"])
    if len(rows) != manifest["downloaded_count"]:
        raise ValueError("El número de filas no coincide con el manifiesto")
    return manifest, rows


def audit(rows: list[dict]) -> dict:
    attributes = [feature["attributes"] for feature in rows]
    ids = [row.get("OBJECTID") for row in attributes]
    exact_coords = [(row.get("COOR_X"), row.get("COOR_Y")) for row in attributes]
    missing = {field: sum(row.get(field) is None or row.get(field) == "" for row in attributes)
               for field in ("OBJECTID", "FEC_EMERGE", "NOMBDEP", "NOMBPROV", "NOMBDIST", "COOR_X", "COOR_Y", "COB_AFECTA")}
    dates = []
    invalid_dates = []
    invalid_coords = []
    geometry_mismatch = []
    for feature in rows:
        row = feature["attributes"]
        try:
            date = datetime.strptime(row["FEC_EMERGE"], "%d/%m/%Y")
            if date.year != 2024:
                invalid_dates.append(row.get("OBJECTID"))
            else:
                dates.append(date)
        except (TypeError, ValueError):
            invalid_dates.append(row.get("OBJECTID"))
        lon, lat = row.get("COOR_X"), row.get("COOR_Y")
        if not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)) or not (-82 < lon < -68 and -19 < lat < 1):
            invalid_coords.append(row.get("OBJECTID"))
            continue
        geometry = feature.get("geometry")
        if not geometry or not isinstance(geometry.get("x"), (int, float)) or not isinstance(geometry.get("y"), (int, float)):
            geometry_mismatch.append(row.get("OBJECTID"))
        elif haversine_km(lon, lat, geometry["x"], geometry["y"]) > 0.01:
            geometry_mismatch.append(row.get("OBJECTID"))
    close = {"same_day_within_1km": 0, "different_day_within_1km": 0,
             "same_day_within_5km": 0, "different_day_within_5km": 0}
    for i, j in itertools.combinations(range(len(rows)), 2):
        lon1, lat1 = exact_coords[i]
        lon2, lat2 = exact_coords[j]
        if any(v is None for v in (lon1, lat1, lon2, lat2)):
            continue
        distance = haversine_km(lon1, lat1, lon2, lat2)
        same_day = attributes[i]["FEC_EMERGE"] == attributes[j]["FEC_EMERGE"]
        key = "same_day" if same_day else "different_day"
        if distance <= 1:
            close[f"{key}_within_1km"] += 1
        if distance <= 5:
            close[f"{key}_within_5km"] += 1
    affected = [row["COB_AFECTA"] for row in attributes if isinstance(row.get("COB_AFECTA"), (int, float))]
    return {
        "row_count": len(rows),
        "unique_objectid": len(set(ids)),
        "duplicate_objectid_count": len(ids) - len(set(ids)),
        "unique_exact_coordinate_pairs": len(set(exact_coords)),
        "duplicate_exact_coordinate_count": len(exact_coords) - len(set(exact_coords)),
        "missing_by_field": missing,
        "invalid_date_objectids": invalid_dates,
        "invalid_coordinate_objectids": invalid_coords,
        "geometry_mismatch_over_10m_objectids": geometry_mismatch,
        "date_min": min(dates).date().isoformat() if dates else None,
        "date_max": max(dates).date().isoformat() if dates else None,
        "records_by_month": dict(sorted(collections.Counter(date.strftime("%Y-%m") for date in dates).items())),
        "records_by_province": dict(sorted(collections.Counter(row.get("NOMBPROV") for row in attributes).items())),
        "close_pairs": close,
        "longitude_range": [min(lon for lon, _ in exact_coords if isinstance(lon, (int, float))),
                            max(lon for lon, _ in exact_coords if isinstance(lon, (int, float)))],
        "latitude_range": [min(lat for _, lat in exact_coords if isinstance(lat, (int, float))),
                           max(lat for _, lat in exact_coords if isinstance(lat, (int, float)))],
        "cob_afecta": {
            "numeric_count": len(affected), "zero_count": sum(v == 0 for v in affected),
            "positive_count": sum(v > 0 for v in affected), "negative_count": sum(v < 0 for v in affected),
            "min": min(affected) if affected else None, "max": max(affected) if affected else None,
            "unit": "no confirmada; campo excluido del fitness",
            "zero_meaning": "ambiguo; no se interpreta como ausencia de daño",
        },
        "interpretation_limits": [
            "IDs y coordenadas exactas únicos no demuestran incendios independientes.",
            "Pares próximos pueden corresponder al mismo episodio; no se colapsan como si fueran duplicados confirmados.",
            "El filtro por NOMBDEP no verifica límites administrativos con polígonos.",
        ],
    }


def build_scenario(manifest: dict, rows: list[dict], report: dict) -> dict:
    if report["duplicate_objectid_count"] or report["invalid_date_objectids"] or report["invalid_coordinate_objectids"] or report["geometry_mismatch_over_10m_objectids"]:
        raise ValueError("Hay problemas críticos; revisar audit.json antes de generar escenario")
    if any(feature["attributes"].get("NOMBDEP") != "AMAZONAS" for feature in rows):
        raise ValueError("El conjunto contiene filas de otro departamento")
    grouped: dict[tuple[int, int], list[dict]] = collections.defaultdict(list)
    for feature in rows:
        row = feature["attributes"]
        lon, lat = row["COOR_X"], row["COOR_Y"]
        x_km = 111.32 * lon * math.cos(math.radians(REFERENCE_LAT))
        y_km = 111.32 * lat
        grouped[(math.floor(x_km / CELL_KM), math.floor(y_km / CELL_KM))].append(row)
    targets = []
    for number, (key, group) in enumerate(sorted(grouped.items()), 1):
        targets.append({
            "id": f"T{number:03d}",
            "latitude": round(sum(row["COOR_Y"] for row in group) / len(group), 8),
            "longitude": round(sum(row["COOR_X"] for row in group) / len(group), 8),
            "weight": 1,
            "data_kind": "derived_from_observed_records",
            "grid_index": list(key),
            "source_objectids": sorted(row["OBJECTID"] for row in group),
        })
    if len(targets) < CANDIDATE_COUNT:
        raise ValueError("No hay suficientes celdas para las candidatas requeridas")
    # Farthest-first estable: dispersa los candidatos; no valida aptitud de terreno.
    selected = [min(range(len(targets)), key=lambda i: (targets[i]["longitude"], targets[i]["latitude"], targets[i]["id"]))]
    while len(selected) < CANDIDATE_COUNT:
        remaining = (i for i in range(len(targets)) if i not in selected)
        next_index = max(remaining, key=lambda i: (
            min(haversine_km(targets[i]["longitude"], targets[i]["latitude"],
                             targets[j]["longitude"], targets[j]["latitude"]) for j in selected),
            -i,
        ))
        selected.append(next_index)
    candidates = [{
        "id": f"S{number:03d}",
        "latitude": targets[index]["latitude"],
        "longitude": targets[index]["longitude"],
        "data_kind": "experimental_candidate",
        "derived_from_target_id": targets[index]["id"],
        "site_feasibility": "not_validated",
    } for number, index in enumerate(selected, 1)]
    return {
        "schema_version": "1.0.0",
        "scenario_id": "amazonas_minam_2024_cells10km_candidates60_v1",
        "mode": "preloaded",
        "region": "Amazonas, Perú",
        "targets": targets,
        "candidate_sites": candidates,
        "parameters": {"cell_size_km": CELL_KM, "k": DEFAULT_K, "radius_km": DEFAULT_RADIUS_KM},
        "derivation": {
            "grid": "x=111.32*lon*cos(-6°), y=111.32*lat; floor(x/10), floor(y/10)",
            "target_point": "media de coordenadas de registros dentro de cada celda",
            "candidate_rule": "farthest-first determinista entre centroides de celdas; primer sitio=min(longitud,latitud,id)",
            "coverage_semantics": "geométrica experimental; no visibilidad ni detección",
        },
        "source_snapshot_id": manifest["snapshot_id"],
        "source_query": manifest["where"],
        "observed_record_count": report["row_count"],
    }


def write_or_verify(path: Path, content: bytes) -> None:
    if path.exists():
        if path.read_bytes() != content:
            raise RuntimeError(f"La salida existente difiere; crear una nueva versión: {path}")
    else:
        path.write_bytes(content)


def main() -> None:
    manifest, rows = load_snapshot()
    report = audit(rows)
    scenario = build_scenario(manifest, rows, report)
    report["derived_target_count"] = len(scenario["targets"])
    report["derived_candidate_count"] = len(scenario["candidate_sites"])
    if len(scenario["targets"]) != 129:
        report["prior_exploratory_count_note"] = "El recuento difiere de las 129 celdas exploratorias; revisar instantánea y método."
    OUT.mkdir(parents=True, exist_ok=True)
    artifacts = {
        "audit.json": json.dumps(report, ensure_ascii=False, indent=2).encode("utf-8") + b"\n",
        "scenario.json": json.dumps(scenario, ensure_ascii=False, indent=2).encode("utf-8") + b"\n",
    }
    for name, content in artifacts.items():
        write_or_verify(OUT / name, content)
    processed_manifest = {
        "scenario_id": scenario["scenario_id"],
        "raw_manifest_sha256": sha256((RAW / "manifest.json").read_bytes()),
        "artifacts": [{"name": name, "bytes": len(content), "sha256": sha256(content)}
                      for name, content in artifacts.items()],
        "software": "Python standard library; data/scripts/build_case.py",
    }
    write_or_verify(OUT / "manifest.json", json.dumps(processed_manifest, ensure_ascii=False, indent=2).encode("utf-8") + b"\n")
    print(json.dumps({"raw_rows": report["row_count"], "targets": len(scenario["targets"]),
                      "candidates": len(scenario["candidate_sites"]), "audit": report,
                      "processed": str(OUT)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
